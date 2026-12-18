# Slowly Working on Building Mode

Greetings, fellow traveler. Wondering why you could not find anything to read ? Perhaps worried a certain project might have been shelved ?

![cover image](Devlog_24/Devlog24_cover.png)

Worry not! In this out-of-time blog post, I give you a quick rundown about the few recent developments, as well as a quick explanation as to why the recent dev blog's dry out.

## This week's highlights

On the last update, I spoke about-

> Wait a minute! Talk about project updates later, why no blog posts ?

I guess that's a fair request. Without going into *too* much detail, let's just say that the last few weeks have been... chaos incarnate. Some personal issues here and a good dose of work problems and nonsense there have been the main contributors to me having either no time or no energy (sometimes both) to work on the project as much as I like. 

During all that, I have still worked on the project. But, since it has been mainly small contributions here and there, I felt there was not that "much" to show. Add to that the time it takes to write one of this and this is where we end up.

> Well... good to see you keeping up with the project

Think so too! And it hasn't been *all* bad. Some good things have been happening too! For one, I got myself a new ergonomic keyboard to help with prolonged sessions (which, in the meantime, also means I am writing things slower as I adapt to it). 

Enough about "me". Time for some highlights!

On the last update, I spoke about thinking and planning ways for the player to interact with the new (and only, for now) resource - Scrap!

After a few UI design experiments and a healthy dose of code cleanup and proper wiring, I ended up with this new OverWorld HUD :

![OverWold HUD](Devlog_24/overworld_new_hud.png)

> Oooh, it looks clean!

It does! Main idea is to keep all base consumable resources (like Scrap) on the left side of the screen, while having the main actions and details (like the Swarm count / status) on the right side of the screen.

I also included the first action that the player will be able to do while in the OverWorld : the ability to regenerate lost units by spending Scrap, at a ratio of 5 Scrap for 1 Unit (these values can, and will, change). With an extra option to regenerate all missing units, if enough Scrap is available.

![OverWold HUD](Devlog_24/overworld_new_hud_zoomed.png)

Design choices aside, there is no "trick" in any of this. Just basic buttons, one comparison or two for validations and plain old math to subtract the needed cost from one side, while adding the regained units on the other. 

> Yeah, yeah. That's all fine and great, but what is that big blue orb in the center ? Is that Mana ? *Is* there Mana in this ?

Ah ah, good guess... But no. Right now, that blue orb is just for looks (No, really. It's a `TextureRect` with a `GradientTexture2D` with some random blue shades I picked plus adjusting the gradient start/end points to make it look like a circle.). Later down the line, I'd like for this orb placeholder to arbor some "entity" to represent the Swarm's Persona (I would have written "AI" there, but in these days everyone calls everything "AI"). It could have a few expressions, maybe react when the player pokes it, the usual fun idle things.

> Not a bad idea! Is that all that there is to it ?

Maybe...

After I was done with this OverWorld element, I have shifted my focus unto the City's Manage mode. Or, in other words, I started to *slowly* work on the main things the player will be able to do in conquered Cities. 

First thing on the list - and the one I am actively working on - is the ability to build your own turrets in the City. It makes the most sense to me. "Since I have destroyed this City's defenses, might as well rebuild them".

To achieve that, I am trying to clean up and improve the City "state" object to more easily store and identify a city's turret "foundation" and whether it has a turret built there or not. As well as an UI element to allow the player to browse and choose which turret to build.

And guess what ? For that UI element, I am repurposing the Trigger/Action card components to allow other kinds of data in there, so I don't have to create a second one! 

> Isn't that cheating ?

I call it "clever use of resources when under reduced time allocation". 

> So ... cheating 'cause you have had less hours to work in this.

Yes, that's what I said :)

Previously, I had this element supporting receiving either one or two types of data classes - one for the Trigger card, one for the Action card. The code for both looked very similar, so I spent a few minutes clearing it up and making sure they both use the same interface. Which means ... I can then use three, four, any number of types. Which made me think "Well, if I change the color and icons, make it show up at a different time..." and that's how the idea came to me.

It is still under construction, but don't worry. Once I have it working properly, I will be writing about it.

## Plans for next week

As I am still in the middle on working on one of the conquered City's feature, the plan is simple : keep working on it until it works. It will require a good amount of small changes, so I will be doing those carefully.

Now, what I *don't* promise is a new blog post on the next week (since it will be Christmas), but there will be a new one soon after. Maybe on the last day of the year, so I reach an even 25 blogs.

Hope this blog post was helpful in any way.  
Got a question or just wanna discuss something? Feel free to reach out!  
And thank you for reading!