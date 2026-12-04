#!/usr/bin/env python3
"""
sync_content.py
───────────────
Scans the repo root for content folders, infers Hugo front-matter
(title, date, series) for every markdown file found, rewrites relative
image references to absolute static paths, copies images to
site/static/images/, and writes the processed markdown to site/content/.

A "content folder" is any root-level directory that is NOT in EXCLUDED_DIRS.
To add a new section (e.g. "writing/"), just create the folder and start
writing — nothing else needs updating.

Usage (always run from the repo root):
    python .github/scripts/sync_content.py          # sync all
    python .github/scripts/sync_content.py --list   # print discovered folders, space-separated
"""

import os
import re
import sys
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml


# ── Configuration ─────────────────────────────────────────────────────────────

EXCLUDED_DIRS = {
    "site",
    ".github",
    ".git",
    ".vscode",
    "node_modules",
}

SITE_CONTENT       = Path("site") / "content"
SITE_STATIC_IMAGES = Path("site") / "static" / "images"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp4"}

# Matches standard markdown image syntax: ![alt text](path/to/image.png)
# Also captures optional title:           ![alt](path "title")
MD_IMAGE_RE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(\s+"[^"]*")?\)')
MD_LINK_RE = re.compile(r'(?<!!)\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
DEVLOG_FILENAME_RE = re.compile(r"^Devlog#(\d+) - .+\.md$")
GIST_ID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
GITHUB_USERNAME_RE = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")
YOUTUBE_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")

# ──────────────────────────────────────────────────────────────────────────────


def discover_content_folders(root: Path) -> list[Path]:
    folders = []
    for item in sorted(root.iterdir()):
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue
        if item.name in EXCLUDED_DIRS:
            continue
        folders.append(item)
    return folders


def get_first_commit_date(filepath: Path) -> str:
    result = subprocess.run(
        ["git", "log", "--follow", "--diff-filter=A", "--format=%aI", "--", str(filepath)],
        capture_output=True,
        text=True,
    )
    lines = result.stdout.strip().splitlines()
    if lines:
        return lines[0]
    return datetime.now(timezone.utc).isoformat()

def get_last_modified_date(filepath: Path) -> str:
    result = subprocess.run(
        ["git", "log", "-1", "--format=%aI", "--", str(filepath)],
        capture_output=True,
        text=True,
    )
    date = result.stdout.strip()
    if date:
        return date
    return datetime.now(timezone.utc).isoformat()

def stem_to_title(stem: str) -> str:
    return re.sub(r"[-_]+", " ", stem).strip().title()


def build_frontmatter(title: str, date: str, lastmod: str, series: str | None, draft: str | None) -> str:
    lines = ["+++"]
    lines.append(f'title = "{title}"')
    lines.append(f'date = "{date}"')
    lines.append(f'lastmod = "{lastmod}"')
    if series:
        lines.append(f'series = ["{series}"]')
    if draft:
        lines.append(f'draft = true')
    lines.append("+++")
    return "\n".join(lines) + "\n\n"


def copy_image(src: Path) -> None:
    """
    Copy an image to site/static/images/, mirroring the source path.

    gamedev/nanoswarm/cover.png
        → site/static/images/gamedev/nanoswarm/cover.png
        → served at /images/gamedev/nanoswarm/cover.png
    """
    dest = SITE_STATIC_IMAGES / Path(*src.parts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    print(f"  ✔  {src}  →  {dest}  [image]")


def rewrite_image_refs(content: str, src_file: Path) -> str:
    """
    Rewrite relative image references in markdown to absolute /images/... URLs
    and copy the image files to site/static/images/.

    Example (file is gamedev/nanoswarm/devlog0.md):
        ![cover](cover.png)
        → ![cover](/images/gamedev/nanoswarm/cover.png)

    References that are already absolute URLs or absolute paths are left alone.
    Missing files emit a warning and are left unchanged.
    """
    repo_root = Path(".").resolve()

    def replace(match: re.Match) -> str:
        alt   = match.group(1)
        ref   = match.group(2)
        title = match.group(3) or ""

        # Leave absolute URLs and already-absolute paths untouched
        if ref.startswith(("http://", "https://", "/")):
            return match.group(0)

        # Resolve relative to the markdown file's directory
        img_src = (src_file.parent / ref).resolve()

        try:
            repo_relative = img_src.relative_to(repo_root)
        except ValueError:
            print(f"  ⚠  image path escapes repo root, skipping: {ref}")
            return match.group(0)

        if not img_src.exists():
            print(f"  ⚠  image not found, reference left unchanged: {img_src}")
            return match.group(0)

        # Copy the image to site/static/images/
        copy_image(repo_relative)

        # Rewrite the reference to an absolute URL
        new_url = "/images/" + "/".join(repo_relative.parts)
        return f"![{alt}]({new_url}{title})"

    return MD_IMAGE_RE.sub(replace, content)


def rewrite_gist_refs(
    content: str,
    src_file: Path,
    root: Path | None = None,
) -> str:
    """Rewrite validated local GDScript links to Hugo Gist shortcodes."""
    repo_root = (root or Path(__file__).resolve().parents[2]).resolve()
    source = src_file.resolve()

    try:
        source.relative_to(repo_root)
    except ValueError:
        print(f"  ⚠  markdown path escapes repo root, skipping Gist refs: {src_file}")
        return content

    devlog_match = DEVLOG_FILENAME_RE.fullmatch(source.name)
    if not devlog_match:
        if any(match.group(2).lower().endswith(".gd") for match in MD_LINK_RE.finditer(content)):
            print(f"  ⚠  cannot identify dev-log asset folder for: {source}")
        return content

    devlog_dir = (source.parent / f"Devlog_{devlog_match.group(1)}").resolve()
    username = os.getenv("GIST_USERNAME", "ArchCodex29")
    if len(username) > 39 or not GITHUB_USERNAME_RE.fullmatch(username):
        print(f"  ⚠  invalid GIST_USERNAME, Gist references left unchanged: {username!r}")
        return content

    def replace(match: re.Match) -> str:
        reference = match.group(2)
        try:
            parsed = urlsplit(reference)
        except ValueError:
            return match.group(0)

        if parsed.scheme or parsed.netloc or reference.startswith("/"):
            return match.group(0)
        if Path(unquote(parsed.path)).suffix.lower() != ".gd":
            return match.group(0)

        local_file = (source.parent / unquote(parsed.path)).resolve()
        try:
            local_file.relative_to(repo_root)
        except ValueError:
            print(f"  ⚠  Gist reference escapes repo root, skipping: {reference}")
            return match.group(0)

        if local_file.parent != devlog_dir:
            print(
                f"  ⚠  Gist reference must target a top-level file in "
                f"{devlog_dir.name}: {reference}"
            )
            return match.group(0)
        if not local_file.is_file():
            print(f"  ⚠  GDScript file not found, reference left unchanged: {local_file}")
            return match.group(0)

        metadata_path = devlog_dir / "gist.yml"
        try:
            metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            print(f"  ⚠  Gist metadata not found, reference left unchanged: {metadata_path}")
            return match.group(0)
        except (OSError, yaml.YAMLError) as error:
            print(f"  ⚠  could not read Gist metadata {metadata_path}: {error}")
            return match.group(0)

        gist_id = metadata.get("id") if isinstance(metadata, dict) else None
        if not isinstance(gist_id, str) or not GIST_ID_RE.fullmatch(gist_id):
            print(f"  ⚠  invalid Gist ID in {metadata_path}, reference left unchanged")
            return match.group(0)

        return (
            f'{{{{< gist user="{username}" id="{gist_id}" '
            f'file="{local_file.name}" >}}}}'
        )

    return MD_LINK_RE.sub(replace, content)


def rewrite_youtube_links(content: str) -> str:
    """Rewrite paragraphs containing only a YouTube video URL to Hugo shortcodes."""
    def replace(match: re.Match) -> str:
        reference = match.group(1)
        try:
            parsed = urlsplit(reference)
        except ValueError:
            return match.group(0)

        hostname = (parsed.hostname or "").lower()
        video_id = None
        if hostname in {"youtu.be", "www.youtu.be"}:
            path_parts = parsed.path.strip("/").split("/")
            if len(path_parts) == 1:
                video_id = path_parts[0]
        elif hostname in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
            if parsed.path == "/watch":
                video_id = parse_qs(parsed.query).get("v", [None])[0]
            elif parsed.path.startswith(("/embed/", "/shorts/")):
                path_parts = parsed.path.strip("/").split("/")
                if len(path_parts) == 2:
                    video_id = path_parts[1]

        if not video_id or not YOUTUBE_VIDEO_ID_RE.fullmatch(video_id):
            return match.group(0)
        return f"{{{{< youtube {video_id} >}}}}"

    url_pattern = r"https?://[^\s<>]+"
    youtube_url_paragraph = re.compile(
        rf"(?m)^[ \t]*({url_pattern})[ \t]*$"
    )
    return youtube_url_paragraph.sub(replace, content)


def sync_markdown(src: Path) -> None:
    """
    Process one markdown file:
      1. Infer and prepend front-matter
      2. Rewrite relative image refs → absolute /images/... URLs
      3. Copy referenced images to site/static/images/
      4. Write the result to site/content/
    """
    parts  = src.parts
    series = parts[1] if len(parts) >= 3 else None
    
    is_draft = src.suffixes == ['.draft', '.md']

    stem = src.name.removesuffix('.draft.md') if is_draft else src.stem

    # For _index.md, use the containing folder name as the title
    if src.name == "_index.md" or src.name == "index.md":
        title = stem_to_title(src.parent.name)
    else:
        title = stem_to_title(stem)

    frontmatter = build_frontmatter(
        title=title,
        date=get_first_commit_date(src),
        lastmod=get_last_modified_date(src),
        series=series,
        draft=is_draft
    )

    body = src.read_text(encoding="utf-8")
    body = rewrite_image_refs(body, src)
    body = rewrite_gist_refs(body, src)
    body = rewrite_youtube_links(body)

    # dest = SITE_CONTENT / Path(*parts)
    dest_name = src.name.removesuffix('.draft.md') + '.md' if is_draft else src.name
    dest = SITE_CONTENT / Path(*parts[:-1]) / dest_name

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(frontmatter + body, encoding="utf-8")
    print(f"  ✔  {src}  →  {dest}")


def wipe_generated_folders(folders: list[Path]) -> None:
    """
    Remove previously generated output under both site/content/ and
    site/static/images/ so stale files don't survive renames or deletes.
    """
    for folder in folders:
        for target in [
            SITE_CONTENT       / folder.name,
            SITE_STATIC_IMAGES / folder.name,
        ]:
            if target.exists():
                shutil.rmtree(target)
                print(f"  🗑  cleared {target}/")


def sync_all() -> None:
    root    = Path(".")
    folders = discover_content_folders(root)

    if not folders:
        print("No content folders found — nothing to sync.")
        return

    print(f"→ Discovered: {[f.name for f in folders]}")

    print("── Clearing stale output ─────────────────────────────────────────")
    wipe_generated_folders(folders)

    print("── Syncing ───────────────────────────────────────────────────────")
    for folder in folders:
        items = list(folder.rglob("*"))
        if not items:
            print(f"  (skip) {folder.name}/ is empty")
            continue
        for item in items:
            if not item.is_file():
                continue
            if item.suffix == ".md":
                # Handles both content writing and referenced-image copying
                sync_markdown(item)
            elif item.suffix.lower() in IMAGE_EXTENSIONS:
                # Also copy images that aren't referenced in any markdown file
                # (e.g. assets used in front-matter, og:image, future use)
                copy_image(item)

    print("── Done ──────────────────────────────────────────────────────────")


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[2]
    os.chdir(repo_root)

    if "--list" in sys.argv:
        folders = discover_content_folders(Path("."))
        print(" ".join(f.name for f in folders))
    else:
        sync_all()
