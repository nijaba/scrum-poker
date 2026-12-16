# Scrum poker user guide

Scrum poker walks your team through the Jira tickets that still need an estimate, one at a
time, in the order they sit in your backlog. Everyone picks a card in secret, the cards turn
over together, and the agreed points go straight back to Jira.

New to scrum poker? [Why scrum poker?](why-scrum-poker.md) explains what it gives a team.

This guide has three parts, one per role. Read the one that matches what you do:

- [Players](#players): you got a link and want to vote
- [Facilitators](#facilitators): you run the session
- [Room owners](#room-owners): you set the room up

Want to try it first? An online demo runs at <https://poker.nijalabs.com/>: choose
**Try a demo** for a practice room with bots, no sign-in needed. See [Practising in a demo
room](#practising-in-a-demo-room).

## Who does what

| Role | Signs in? | What they can do |
| --- | --- | --- |
| Player | No, just types a name | Vote on each ticket |
| Delegate | Yes, with Google or GitHub | Everything a player can, plus run the session |
| Co-owner | Yes, with Google or GitHub | Everything a delegate can, plus change the room's settings and connect it to Jira |
| Owner | Yes, with Google or GitHub | Everything a co-owner can, plus delete the room and hand it to someone else |

Owners, co-owners and delegates are all *facilitators* while a session runs: they see the facilitator
panel on the right of the room (under the cards on a phone). A room can have several
facilitators at once.

## Players

### Joining

1. Open the room link your facilitator shared, such as `https://poker.example.com/r/team-a`.
2. Type your name (up to 40 characters) and choose **Join room**.

![The join page: a Your name field and a Join room button](images/join.png)

Each name can be used once per table. If someone there already has your name, in any mix of
capitals, the room says so: add an initial or pick another name.

There is no account and no password. Your browser remembers your name for a year, so next
time you go straight in. If you close the tab or lose your connection, you get your seat back
when you return, with your card still chosen.

To change the name you show at the table, click your name at the top right and choose
**Change name**: you keep your seat and your vote, and your browser remembers the new name. If
someone at the table already has that name, the form says so.

To leave for good, click your name at the top right and choose **Log out**. You leave the table and the browser forgets your name; the room then asks for a
name again. On a shared computer, log out when you're done.

### The tour

The first time you're in a room, a note under the header offers a short tour. Choose **Take
the tour** and it outlines each part of the room in turn, with a sentence or two on what it's
for: the ticket, the table, your cards, the reveal and your menu. Facilitators also see their
controls. **Next** and **Back** move through it, and **Done**, **×** or Escape ends it.

![The tour offer under the room header, with Take the tour and No thanks](images/tour-offer.png)

![A tour step outlining the player's cards, with its caption: Step 3 of 5, Your cards](images/tour.png)

At the last step, **Show me more** carries on with the rest of the room: the counters, Copy
link, Mini mode, what the table shows about each player, and how to read the reveal.
Facilitators also hear about Restart, Skip and Rewind, Reset room, removing a player,
auto-reveal and sound, and the session summary.

Choose **No thanks** if you'd rather explore alone; your browser remembers either answer, so
the note doesn't come back. Left unanswered, it goes away by itself a week after it first
showed. You can take the tour any time from **Tour** in the menu behind
your name or at the foot of the page.

### Voting

The top of the room shows the ticket being estimated: its key (a link to Jira), type,
priority, epic, reporter, labels and description. Choose **Show more** to read a long description.
Web addresses in the title and description are links that open in a new tab.

1. Pick a card under **Your card**. You can change your mind until the cards are revealed.
2. Choose **?** when you can't estimate the ticket. It doesn't count towards the average.

Until the reveal, everyone sees only *that* you voted, never what. The table shows each person
as **Thinking**, **Voted** or **Away**, and how many have voted, such as "3 of 5 voted".

![A player's view while voting: the ticket, the table with three cards face down, and the player's hand of cards](images/room-player.png)

Need a pause? Choose **☕ Coffee break** next to your cards. Everyone sees a cup by your name
(and hears a short gurgle if the room's sound is on). It isn't a vote, so the round still
waits for you. Voting, or choosing **☕ Coffee break** again, ends the break.

### The reveal

When the facilitator reveals, every card turns face up on every screen, with three figures:

- **Average**, to one decimal
- **Median**, the middle value
- **Consensus**, when everyone picked the same card; otherwise the most-chosen card and how
  many picked it, such as "Most chosen: 5 (3 of 5)"

Cards without a number, such as **?**, are left out of all three. T-shirt sizes count by the
points they stand for.

Under the figures, bars show how many people chose each card. When the numbers differ, the
players who chose the highest and lowest cards are marked **Highest** and **Lowest**: hearing
from them first is usually the quickest way to agree.

A few things to look out for on the reveal:

- If anyone chose the scale's highest card, such as 55, the results ask "Have you considered
  splitting this?"
- If every card is a **?**, the consensus reads "Nobody knows. Ship it?"
- If five or more players all chose the same number, it's a perfect consensus: the cards take
  a bow, and a short chord plays when the room's sound is on.

Voting stays closed until the facilitator restarts the vote or moves to the next ticket.

![The room after the reveal: every card face up, the average, median and most-chosen card, and the spread of votes](images/room-revealed.png)

Bored of the classic deck? Try typing ↑ ↑ ↓ ↓ ← → ← → B A. Only your screen changes, and
typing it again changes it back.

### The countdown

A facilitator can start a countdown. It shows next to the voted count, and is the same on
every screen. When it reaches zero it shows **Time's up**: that's a nudge, not a reveal, so you
can still vote until the facilitator reveals.

If the room has sound on, you hear soft ticks for the last five seconds and a chime at zero.
Choose **Mute** in the header to silence it on your screen only.

### Sitting out

If you're there to listen rather than estimate, choose **Sit out** under your cards. You leave
the table, your card is dropped, and the voted count stops waiting for you, but you still see
everything. The table lists you under "Watching". Choose **Join the table** to vote again.

### Sharing your screen

Sharing your screen while the team votes? Your hand would show everyone which card you picked.
Choose **Hide my card** at the top of your cards first: your chosen card then looks like all the
others, here and in mini mode, and the hand just says a card is chosen. Tap any card to change
your vote as usual. Your card turns over with everyone else's at the reveal. Your browser
remembers the setting; choose **Hide my card** again to turn it off.

### Mini mode

**Mini mode** in the header opens a small window with the ticket key, the countdown, your cards
and the voted count, so you can vote while you share your screen or read the ticket in Jira.

- In Chrome, Edge and Firefox it floats above your other windows.
- In Safari it opens as an ordinary small window that doesn't stay on top.

Keep the main room tab open: the mini window works through it, and closes when you close
the room tab. Sound plays from the room tab.

### On a phone

On a phone the room fits on one screen. Your cards stay at the bottom of the screen; the
ticket and the table sit above them, with each player shown as a small chip that fills in when
they vote. The counters and **Mute** are in the menu behind your name. Mini mode isn't
offered on phones.

![A player's phone while voting: the ticket, the table as small chips and the cards docked at the bottom](images/phone-player.png)

If the session is on a shared screen, choose **Remote view** in that menu. Your phone then
shows only the ticket title, how many have voted, and large cards to tap. After the reveal it
shows your card beside the most-chosen one, with the average and median. **Full room** switches
back. Your phone remembers the choice.

![Remote view while voting: large cards in three rows, with the voted count above](images/phone-remote.png)
![Remote view after the reveal: the player's card beside the most-chosen card, with the average and median](images/phone-remote-revealed.png)

### Light or dark

The app follows your device's light or dark setting. To pick one yourself, choose **Theme**
(System, Light or Dark) in the menu behind your name or at the foot of any page. Your browser
remembers the choice.

![The menu behind a player's name: Theme with System, Light and Dark, then Tour and Log out](images/menu.png)

![The room in the dark theme: dark page and panels around the same green table and light cards](images/dark-mode.png)

### Messages you might see

| Message | What it means |
| --- | --- |
| Connecting… / Connection lost. Reconnecting… | Your connection dropped. The page reconnects by itself and you keep your seat. |
| The room was reset. Checking in… | A facilitator cleared out people who left. Wait a few seconds and you're seated again. |
| You are not seated in this round. | You didn't check in after a reset in time. Choose **Join again**. |
| Someone at the table is already called … | Another person has that name. Type a different one, such as with your last initial. This can also happen when you come back, if someone took your name meanwhile. |
| A facilitator removed you from the table. | A facilitator tidied the table. If that was a mistake, choose **Join again**. |
| The owner deleted this room. | The room no longer exists. Ask your facilitator for a new link. |
| There is no room called … | The link is wrong, or the room was renamed or deleted. |

## Facilitators

You're a facilitator if you own the room, or you were added to it as a delegate or co-owner. Sign in first:
open the app's home page (from a room, click the room name at the top left), choose
**Sign in with Google** or **Sign in with GitHub**, then open the room. The header shows
your role, **Owner**, **Co-owner** or **Delegate**, under your name.

Click your name for a menu: **Your rooms** goes back to the list of rooms you own or help run,
**Room settings** (owners and co-owners) opens this room's settings, and **Log out** leaves the table,
signs you out and returns you to the home page. The room name at the top left also goes back to the home page.

![A facilitator's view while voting: the ticket and table on the left, the countdown and facilitator controls on the right](images/room-facilitator.png)

### Running a session from a phone

On a phone, the next step sits under your cards at the bottom of the screen: **Reveal cards**
with the voted count while voting, then the final points and **Confirm** after the reveal. The
**⋯** button beside it opens the other controls (countdown, Restart vote, Skip, Rewind, Reset
room, auto-reveal, Up next and the session summary); close them with **Close**. Touch the **×** on a player's chip to remove them.

![A facilitator's phone while voting, with Reveal cards and the voted count in the dock](images/phone-facilitator.png)
![A facilitator's phone after the reveal, with the final points and Confirm in the dock](images/phone-revealed.png)

### Starting a session

1. Open the room. The first ticket without an estimate is already loaded, in backlog order.
   By default the room lists only tickets that are not started (in a To Do status, with no
   resolution), are in no sprint, and are not epics or sub-tasks. The tickets inside an epic
   still come up like any other. The owner can change which tickets come up: see
   [Queue filter](#queue-filter).
2. Choose **Copy link** in the header and share it with the team.
3. Wait for everyone to appear on the table.

The header shows two counters: **Session**, the tickets and points estimated since this
session began, and **Backlog**, the same for the whole backlog.

### Running a round

| Control | What it does |
| --- | --- |
| **Start** / **Stop** | Starts or stops the countdown. **Seconds** sets its length for this session. |
| **Sound on** / **Sound off** | Turns the room's sounds (the countdown, a coffee break, a perfect consensus) on or off for everyone, for this session. |
| **Reveal cards** | Turns all cards face up and shows the average, median and consensus. |
| **Restart vote** | Clears everyone's cards and reopens voting on the same ticket. |
| **Final story points** | After the reveal, pick the points to record. It starts on the most-chosen card. |
| **Confirm** | Writes the chosen points to the ticket in Jira, then loads the next ticket. |
| **Skip** | Moves to the next ticket without writing anything. |
| **Rewind** | Goes back to the previous ticket, to look at it again or re-estimate it. |
| **Reset room** | Clears out people who left. See below. |
| **Auto-reveal when everyone has voted** | Turns the cards over by themselves once everyone at the table who is connected has voted. For this session; the owner sets the default. |
| **×** on a player's card | Removes that player from the table, for a duplicate or someone who left. They can join again. |
| **Up next** | The next five tickets. Choose one to go straight to it. |
| **Sort by priority** | Reorders the room's tickets in Jira by priority, highest first. See [Sorting by priority](#sorting-by-priority). |
| **Edit in Jira**, under the ticket's description | Changes the current ticket's description or priority in Jira. Only when the owner has turned it on. See [Editing a ticket](#editing-a-ticket). |
| **Comment in Jira**, next to it | Adds a comment to the current ticket in Jira, leaving everything else as it is. Shown with Edit in Jira. |
| **Copy summary** / **Download CSV** | This session's tickets, points and vote counts. See below. |

A typical round: start the countdown, wait for the votes, choose **Reveal cards**, talk about
the highest and lowest cards, then **Confirm** the agreed points, or **Restart vote** for
another go.

Facilitators can **Sit out** too: you keep the facilitator panel but the round stops waiting
for your card.

### Confirming points

**Confirm** writes to Jira first, and the room moves on only once Jira has accepted the points.
If Jira refuses or can't be reached, the room stays on the ticket and shows why, so nothing is
lost. Try again, or skip the ticket.

Points are written through the room's Jira connection, so Jira's history shows the account
that connected it as the one who set them, whoever pressed **Confirm**.

### Skipping and rewinding

**Skip** leaves a ticket unestimated and moves on. **Rewind** goes back one ticket at a time:
the ticket shows "Skipped earlier." or "Estimated earlier at 5 points." Estimating it again
replaces the earlier points, and the session counter counts it only once.

When every ticket is done, the room says "All tickets in the queue are done." You can still
rewind.

Choosing a ticket in **Up next** goes straight to it. The ticket you leave keeps its result and
isn't marked skipped, and **Rewind** still steps back one ticket in queue order.

### Auto-reveal

With auto-reveal on, the cards turn over by themselves once everyone at the table who is
connected has voted. Players shown as **Away**, and anyone sitting out, don't hold it up. The
countdown still never reveals: it only says **Time's up**.

### Session summary

**Session summary** in the facilitator panel lists every ticket estimated or skipped this
session, with its points, the average and how many chose each card. It never lists who chose
what.

- **Copy summary** copies it as text, ready to paste into your sprint notes or chat.
- **Download CSV** saves it as a spreadsheet file.

The summary is never stored: it's gone when the session ends, so copy it before you leave.

### Resetting the room

Use **Reset room** when the table lists people who have left. Everyone still in the room
checks in automatically within a few seconds and keeps their seat; anyone who doesn't drops
off the table. The current ticket, the session counters and your place in the queue don't
change, and voting on the current ticket starts again.

### Reloading the backlog

**Reload backlog** loads the backlog from Jira again, with the room's saved queue filter. Use
it after the owner changes the filter, or after reordering the backlog in Jira. It works
between tickets, before anyone has voted on the current one. Tickets you already confirmed or
skipped this session keep counting and stay in the session summary, and the room moves to the
first ticket it hasn't handled yet.

### Sorting by priority

**Sort by priority** reorders the room's tickets in Jira itself, highest priority first, in
the order your Jira lists its priorities. Tickets of the same priority keep their order. Only the
tickets the room's queue filter takes move, among the places they already hold; everything else
in the backlog stays put, and sub-tasks follow their parent. It works between tickets, like
**Reload backlog**, and the room reloads in the new order afterwards.

It changes the board's backlog for everyone who uses it, and **Jira keeps no record of the old
order, so it cannot be undone**. The app asks you to confirm before anything moves. A room
connected to Jira before version 2.0.0 must be connected again by its owner or a co-owner
before it can sort.

### Editing a ticket

**Edit in Jira**, under the ticket's description, changes the current ticket in Jira itself: its
description and its priority. **Comment in Jira**, next to it, adds a comment and changes nothing
else. Both are off until the room's owner turns on
**Edit tickets in Jira** in Room settings; only the owner can change that switch. It works at any point of a round, and the round
carries on. Players see the new description and priority as soon as Jira accepts them; the
queue keeps its order, even when the priority changes.

The description is edited as Markdown: `**bold**`, `*italic*`, `~~struck~~`, `` `code` ``,
`[a link](https://example.com)`, `# Headings`, `- lists` and `1. numbered lists`, `> quotes`,
code blocks between ```` ``` ```` lines, and `---` for a rule. A new line is a line break, as on
GitHub. Markdown cannot hold everything Jira can: tables, images, text colours, underline,
superscript, subscript, panels and mentions. When the description has any of these, the dialog
says so, and saving a changed description asks first, naming what would be lost. Jira keeps the
old description in the ticket's history. Changing only the priority, or adding a comment,
leaves the description alone.

A room connected to Jira before version 2.0.0 must be connected again by its owner or a
co-owner before it can edit tickets.

### When the session ends

A session ends once nobody has been in the room for 15 minutes. The next time someone opens
it, the backlog loads fresh from Jira and the session counters start at zero. Points you
confirmed are already in Jira, so the queue picks up after them.

A short drop-out or a page reload doesn't end the session.

### When the backlog doesn't load

The room says "The backlog did not load" and why. Most causes are fixed by the owner or a
co-owner in the room's settings:

| Message | Fix |
| --- | --- |
| The room's owner needs to connect Jira in the room settings. | The owner or a co-owner connects Jira. |
| The room's owner needs to choose a Jira board in the room settings. | The owner or a co-owner picks a board. |
| Jira no longer accepts this room's connection. … | The owner or a co-owner chooses **Reconnect**. This happens after 90 days without use, or if access was revoked in Atlassian. |
| Jira cannot find the room's board. … | The board was deleted, or the account that connected Jira lost access. The owner or a co-owner picks another board. |
| Could not reach Jira. Try again. | A network or Jira problem. Choose **Try again**. |
| Jira did not accept the queue filter's JQL … | The owner or a co-owner fixes the **Extra JQL** in the queue filter. **Preview queue** shows whether Jira accepts it. |

Once it's fixed, choose **Try again** in the room.

## Room owners

### Creating a room

1. Open the app's home page and choose **Sign in with Google** or **Sign in with GitHub**.
2. Under **Create a room**, type a **Short name**: lowercase letters, digits and hyphens, such
   as `team-a`. It becomes the room's link, `/r/team-a`.
3. Choose **Create room**. The room's settings open, with a **Get this room ready** checklist at
   the top: connect Jira, choose the board, preview the queue, add delegates if you want them,
   and share the link. Each step ticks itself off as you do it; once Jira and the board are
   saved, the room is ready to run a session.

![The Get this room ready checklist, with Connect Jira done and Choose the board next](images/settings-checklist.png)

If the page says your account "cannot create rooms", ask your administrator to add you. You
can still run sessions in rooms where you are a delegate.

**Your rooms** on the home page shows every room you own or help run as a card, with your role.
Click a card to open the room, or **Settings** on it to change the room. **Create a room** is the
last card.

![The home page signed in: Welcome back, the team-a room card with Open room and Settings, and the Create a room card with a short name field](images/home-rooms.png)

### Connecting Jira

Each room has one Jira connection, set up by its owner or a co-owner. The room reads its backlog and writes
every confirmed estimate through it.

1. In the room's settings, under **Jira Cloud**, choose **Connect Jira**.
2. Atlassian asks you to allow access. Choose your Jira site and accept.
3. Back in the settings, pick the **Site** and the **Board**, then **Save changes**.

The settings show "Connected as" with the Atlassian email, and who connected it. Use **Reconnect** if the room
loses access, and **Disconnect** to remove the connection; sessions can't load a backlog until
you connect again.

![The Jira Cloud section of the settings, connected, with the site and board chosen](images/settings-jira.png)

The queue is the board's backlog: by default tickets with no estimate yet, in the backlog's
order, which you can rearrange in Jira as usual. Changing the board during a session reloads
the queue.

If several rooms should use Jira, connect each of them. They can use different sites or
Atlassian accounts.

### Settings

The settings page is for the owner and co-owners: click your name in the room header and
choose **Room settings**, or **Settings** on the room's card on the home page. Choose
**Save changes** after changing anything.

The first time you open the settings, a note offers a short tour of the page, a few sentences on
each section; **Tour** at the foot of the page starts it again.

| Section | Settings |
| --- | --- |
| **Room link** | The room's **Short name**. Renaming keeps the old link working: it redirects to the new one, and no other room can take the old name. |
| **Jira Cloud** | The connection, site and board. See above. Also **Edit tickets in Jira**, off by default: whether facilitators can edit tickets from the room. Only the owner can change it. |
| **Queue filter** | Which backlog tickets sessions walk through. See [Queue filter](#queue-filter). |
| **Scale** | The cards players vote with: **Fibonacci** (1, 2, 3, 5, 8, 13, 21, 34, 55, ?), **T-shirt** (XS to XXL, with the points each size confirms as, XS=1 to XXL=13) or a **Custom list** of your own cards, separated by commas. |
| **Countdown, sound and reveal** | **Default seconds** for the countdown, whether the room's sounds play, and whether cards reveal by themselves once everyone has voted. Facilitators can change these for a running session; these are the defaults. |
| **Delegates** | People who can run sessions in this room. |
| **Delete room** | Owner only. Removes the room for good. Everyone in it sees that it was deleted. |

About scales:

- A **?** card is always added to T-shirt sizes. Custom cards that are numbers count by that
  number; other custom cards, such as `?` or `coffee`, are left out of the figures and can't
  be confirmed.
- A scale has at most 30 cards, each up to 10 characters.
- A new scale applies at once if nobody has voted yet, otherwise from the next round.

### Queue filter

By default a session walks through the board's backlog tickets that are stories, tasks or bugs,
in a To Do status, unresolved, and with no estimate. In the settings' **Queue filter** you can
also include:

- **Sub-tasks**, in place of their parent. A ticket with sub-tasks to estimate gives way to
  them: they come up where the ticket stands in the backlog, in the order Jira lists them on it,
  and the ticket itself doesn't come up or count. Each sub-task's card says which ticket it is
  part of. Epics never come up: they group tickets and aren't estimated.
- **Tickets in progress**: those in any In Progress status. Done ones never come up.
- **Resolved tickets**, such as Won't Do, still in a To Do or included status.
- **Tickets that already have an estimate**, to re-estimate them. They come up in backlog order
  with the rest. Once the cards are revealed, the ticket shows the estimate Jira already has, so
  it can't sway the vote. Confirming replaces it in Jira; skipping leaves it.

**Extra JQL** narrows the backlog further, for example `labels = frontend`,
`component = Checkout` or `fixVersion = "2.4"`. For several labels, list them with commas
inside brackets: `labels in (frontend, mobile)` takes tickets with any of them, and
`labels = frontend AND labels = mobile` only those with both. Tickets in a sprint never come
up: Jira's backlog leaves them out. Atlassian's
[JQL guide](https://support.atlassian.com/jira-software-cloud/docs/use-advanced-search-with-jira-query-language-jql/)
covers every field and operator.

**Preview queue** shows how many tickets the filter, as set in the form, would put in the
queue, and lists the first 50. It doesn't save anything, so try settings freely, then choose
**Save changes**. A saved filter applies when a session next loads the backlog, or when a
facilitator chooses **Reload backlog**.

![The Queue filter section with Also include options, Extra JQL, and a preview listing the 8 tickets the queue would hold](images/settings-queue-filter.png)

The backlog counter in the room counts the same tickets as the queue filter.

### Delegates

Delegates run sessions with you. Each has a role:

- **Facilitator** gets the facilitator panel but can't change settings, connect Jira or delete
  the room.
- **Co-owner** can also open Room settings, change everything on this page, add and remove
  delegates, and connect Jira. Only the owner can delete the room or hand it over.

1. Under **Delegates**, type their **Google email or GitHub username**.
2. Under **Signs in with**, choose **Google** or **GitHub**.
3. Choose **Add delegate**, pick their role, then **Save changes**.

They are recognised by their verified Google email or their GitHub username, never by display
name. A Google entry only matches a Google sign-in, and a GitHub entry only a GitHub sign-in.

If Jira was connected by someone else, the Jira section says so: estimates are recorded under
their Atlassian account until you choose **Reconnect** with your own.

### Handing the room over

The owner can give the room to one of its delegates:

1. Next to a saved delegate, choose **Make owner…** and confirm.
2. They see the offer on their home page and in the room, with **Accept** and **Decline**. They
   have 7 days to answer; you can **Cancel offer** until then.
3. Once they accept, they own the room and you stay on as a co-owner. They can remove you.

The Jira connection stays as it was, so sessions carry on. The new owner can reconnect it with
their own Atlassian account.

![The Delegates section listing one Google delegate with its role, Make owner… and Remove, and the field and Add delegate button below](images/settings-delegates.png)

### What is kept

The room, its settings, delegates and Jira connection are saved. Votes, results and session
counters are not: they exist only while the session runs. The points you confirm are in Jira.

## Practising in a demo room

Some servers offer **Try a demo** on the home page, including the online demo at
<https://poker.nijalabs.com/>, with **Watch the video** beside it for a 30-second tour first.
**Try a demo** opens a private room just for you, with no sign-in:

- The other players are bots: Ada, Bo, Cleo and Dev. A few seconds after each round opens they
  vote, mostly close to each other but not always, so reveals give you something to discuss.
  Now and then one plays **?** or takes a coffee break.
- The backlog is made up. Confirming points moves the counters but never reaches Jira.
- You get the facilitator panel, and so does anyone you share the link with: bring colleagues
  in to practise together.
- **Add a bot** in the banner seats another bot, up to eight. Remove one like any player.
- **Take the tour** in the banner walks you through the room, as often as you like.
- **Set up this room** in the banner opens the room's settings, for anyone with the link. Try
  them as an owner would: change the scale, the countdown, sound and auto-reveal, Edit tickets
  in Jira, and the queue filter, with **Preview queue** showing which of the made-up tickets it would take. Save, then
  choose **Reload backlog** in the room to apply a new filter. Jira there is a pretend site, the
  room keeps its name, and the one delegate is a read-only sample: real delegates need a real
  room.
- **Sort by priority** and **Edit in Jira** work on the made-up backlog, so you can try them
  without touching a real board.
- A demo room starts with Fibonacci cards, a 30-second countdown, sound on, and editing on.
- The room ends after a while with nobody in it (30 minutes by default; the banner at the top says how long). Start another one any time. If every demo room is taken, the home page asks you to come back in a few minutes.

