# Scrum poker design

Scrum poker runs as one Python container: it serves a small web app, keeps live rooms in memory, stores room definitions in a SQLite file, and reads the backlog from and writes story points to Jira Cloud.

## Architecture

```mermaid
flowchart LR
  F["Facilitators<br/>owner, co-owners and delegates, signed in with SSO"]
  P["Players<br/>join by room link, name kept in a cookie"]
  M["Mini window<br/>always on top: vote and countdown"]
  subgraph C["App container: Python, one process"]
    A["Auth<br/>OAuth sign-in, signed cookie, owner and delegate checks"]
    R["Room engine<br/>live rooms in memory, one WebSocket per browser"]
    S["Room store<br/>SQLite file on a volume: rooms, delegates, Jira tokens"]
    J["Jira adapter<br/>reads the ranked backlog, writes confirmed points"]
  end
  SSO["SSO providers<br/>Google, GitHub"]
  JC["Jira Cloud<br/>Agile REST API, Atlassian OAuth"]
  F --> A
  F --> R
  P <--> R
  P --> M
  A --> SSO
  J <--> JC
```

Facilitators sign in through Auth and drive the room engine; players only hold a WebSocket to it. Room definitions go to the SQLite file, and confirmed points go to Jira.

## Stack

The app is written in Python: FastAPI on uvicorn for HTTP and WebSockets, Authlib for the OAuth flows, httpx2 (httpx's successor) for Jira calls, nh3 to sanitize ticket descriptions, cryptography (Fernet) for stored tokens, and the standard library's SQLite driver. The front end is a small single-page app in Svelte with TypeScript, built with Vite and served as static files.

Run a single uvicorn worker. Live rooms sit in process memory, so several workers would split one room across processes.

## Room engine

Each live room is one asyncio task that owns its state and reads commands from a queue. After every change the server sends each client its own snapshot. Until reveal, a vote shows to everyone as a face-down card, and clients never receive the values.

A round moves through three states: voting, revealed, confirmed. The queue is a list of ticket keys, a cursor, and a result per ticket: estimated, skipped or pending.

Every screen shows two counters: tickets estimated and points assigned in this session, and the same pair for the whole backlog. Session totals are derived from the results, so re-estimating after a rewind never double counts.

### Facilitator controls

| Control | Effect |
| --- | --- |
| Start countdown | Starts a timer, 30 s by default, settable |
| Stop countdown | Stops a running timer without signalling time's up |
| Reveal | Turns all cards face up and shows the average, median and consensus |
| Restart vote | Clears the cards and reopens voting |
| Confirm points | Writes the chosen value to Jira, then moves to the next ticket |
| Skip | Moves to the next ticket without writing |
| Rewind | Returns to the previous ticket. Rewind and Skip sit side by side, « Rewind then Skip », as back and forward through the queue |
| Reset room | Clears the player list and the current cards, then seats only players who still respond |
| Auto-reveal | Reveals the cards by itself once every connected player at the table has voted. On or off for this session |
| Reload backlog | Loads the backlog again with the saved queue filter, between tickets; see "Queue filter" |
| Remove player | Takes one player off the table and drops their card. They can join again |
| Jump to a ticket | Moves straight to a ticket in Up next, which lists the next five. The ticket left behind keeps its result and is not marked skipped |
| Session summary | Copies or downloads this session's tickets with status, points, average and vote counts |

### Results on reveal

On reveal, every screen shows three figures next to the cards:

- Average: the mean of the numeric card values, to one decimal
- Median: the middle numeric card value, or the mean of the two middle values when the count is even
- Consensus: whether everyone chose the same card; if not, the most-chosen card and how many chose it

T-shirt cards count by their mapped values. Confirming a T-shirt card writes its mapped value.

The reveal also shows the spread: how many chose each card, in scale order, "?" included. When the numeric cards differ, the highest and lowest are marked, and so are the players who chose them, because the discussion usually starts with them.

Once the cards have turned over, the seats move into scale order: lowest card first, cards without a value such as "?" after the numbers, and players who did not vote last. Players who chose the same card keep their seating order. Restarting the vote puts the seats back in the order players joined. The turn and the move are animated; when the browser asks for reduced motion, the cards turn and sort at once, with no animation.

### Auto-reveal

Auto-reveal turns the cards over once every player at the table who is connected has voted. Away players and players sitting out do not hold it up, and it needs at least one vote. It is a room setting, off by default, saved by the owner or a co-owner; facilitators can switch it for the running session only, like the countdown sound. Switching it on when everyone has already voted reveals at once. It never fires on countdown expiry, which still only signals time's up.

### Sitting out and removing players

Anyone can sit out: they leave the table, their card is dropped, and the voted count stops waiting for them, but they still see the room and a facilitator keeps the facilitator panel. Choosing to join the table again seats them. Sitting out survives a room reset.

A facilitator can remove one player from the table, for a duplicate seat or someone who left. Their seat and card go. If their browser is still open it says a facilitator removed them and offers to join again; reloading the page joins again too.

### Session summary

Facilitators get a summary of the session: every ticket estimated or skipped so far, in queue order, with its points, the average on reveal, and how many chose each card. It lists no names. It is built from the session's memory and never stored, so it ends with the session. The browser turns it into text to copy or a CSV file to download.

### Little extras

A few small touches:

- Coffee break: a player at the table can press ☕ next to their cards to say they need a break. It is a signal, not a vote: it never touches the round's votes, it does not count as voted, and auto-reveal still waits for them. Every screen shows a cup by their name and plays a short gurgle when the break starts, and the break ends when they press ☕ again or vote. Players sitting out cannot take one. A reset clears it with the seats.
- Splitting hint: when anyone chose the scale's highest numeric card (55 on Fibonacci, XXL on the default T-shirt scale, the top of a custom list), the results add "Have you considered splitting this?". A scale needs at least two numeric values for the hint.
- Nobody knows: when every vote is a card without a value, such as "?", the consensus figure reads "Nobody knows. Ship it?" instead.
- Perfect consensus: when at least five players all chose the same numeric card, the results say so, the cards take a bow one after another and a short chord plays. With reduced motion the cards stay still.
- Arcade deck: typing the Konami code (↑ ↑ ↓ ↓ ← → ← → B A) anywhere outside a text field switches your own cards to a neon arcade deck; typing it again brings the classic deck back. It is a browser-only preference, kept in local storage, and also applies in mini mode. Nobody else's screen changes, and the server is not told.

The server works out the hint, "nobody knows" and the perfect consensus with the other results, so every screen agrees. The gurgle and the chord follow the room's sound setting and each player's mute, like the countdown sound.

### Sharing your screen

Someone who shares their screen while the team votes, often the facilitator, would show everyone the card they picked: their hand marks it, and mini mode names it. **Hide my card**, a switch at the top of the hand, keeps their own choice off their screen until the reveal. With it on, the chosen card looks like every other card in the hand and in mini mode, and both say only that a card is chosen; the cards still take a tap to change the vote. Screen readers still hear which card is pressed. The switch is kept in the browser (`localStorage`) and changes nothing the server sends; the reveal shows the card as usual. It is not offered in the phone dock or Remote view, whose screens are not the ones being shared.

### Room reset

A facilitator can reset the room to clear out players who have left. The server empties the player list and the current cards, then asks every connected browser to check in. Only players who answer within five seconds (a server setting) are seated again, and anyone who joins later is seated as a new player.

The reset keeps the room's settings, the queue position and the session counters. Voting on the current ticket reopens.

### Countdown and sound

The countdown is a server-side deadline that clients render locally. Expiry only signals "time's up"; the facilitator decides when to reveal. Reveal stops a running countdown, and "time's up" stays shown until the next round.

Sound is a room setting, off by default: soft ticks for the last five seconds and a chime at zero. It is synthesized in the browser, so there are no audio files, and each player can mute it locally.

### Scales

The owner or a co-owner picks Fibonacci (1, 2, 3, 5, 8, 13, 21, 34, 55, ?), T-shirt or a custom list per room and can change it between rounds. A change made before anyone has voted applies at once; otherwise it applies from the next round (a restart or the next ticket). Each card has a label and an optional numeric value, because Jira's story points field is a plain numeric field ([source](https://docs.atlassian.com/jira-software/REST/2017-03-08T23:31:28Z/)). Fibonacci is not editable, so a room saved with an older Fibonacci list loads with the current one.

T-shirt sizes ship with an editable mapping: XS=1, S=2, M=3, L=5, XL=8, XXL=13. Cards without a value, such as "?", are left out of the statistics.

## Jira Cloud

The app connects through Atlassian OAuth 2.0, and requests go to `api.atlassian.com/ex/jira/{cloudId}` ([source](https://mrrefactoring.github.io/jira.js/guide/oauth2-authentication)). Jira Software only supports granular scopes ([source](https://developer.atlassian.com/cloud/jira/software/scopes-for-oauth-2-3LO-and-forge-apps/)).

| Scope | Used for |
| --- | --- |
| `read:board-scope:jira-software` | Reading boards and the backlog |
| `read:board-scope.admin:jira-software` | Reading the board configuration, which names the estimate field |
| `read:project:jira` | Listing boards and reading the board configuration |
| `read:issue-details:jira` | Reading ticket fields |
| `write:issue:jira-software` | Writing the estimate, and ranking tickets when sorting by priority ([source](https://developer.atlassian.com/cloud/jira/software/oauth-2-authorization-code-grants-3lo-for-apps/)) |
| `read:priority:jira` | Reading Jira's priorities in their configured order, to sort by priority and to change a ticket's priority (from 2.0.0) |
| `write:issue:jira` | Changing a ticket's description and priority from the room (from 2.0.0) |
| `write:comment:jira` | Adding a comment from the room (from 2.0.0) |
| `read:comment:jira`, `read:comment.property:jira`, `read:group:jira`, `read:project-role:jira`, `read:user:jira`, `read:avatar:jira` | Required by Jira's Add comment call, which answers with the new comment, its author and its visibility (from 2.0.0). The room reads none of these itself. |
| `read:me` | Showing which Atlassian account the room is connected as |
| `offline_access` | Getting a refresh token |

The scopes per endpoint come from Atlassian's Jira Software OpenAPI spec.

Each room has one Jira connection, set up by its owner or a co-owner on the room's settings page. The backlog loads and every confirmed estimate is written through it, whoever confirms, so Jira's history names whoever connected it. Facilitator delegates never connect Jira. An owner with several rooms connects each one, possibly to different Atlassian accounts or sites.

Refresh tokens rotate and expire after 90 days without use, so each room's latest token is stored encrypted (Fernet, with `TOKEN_ENCRYPTION_KEY`) in the SQLite file, and replaced after every refresh ([source](https://mrrefactoring.github.io/jira.js/guide/oauth2-authentication)). Access tokens stay in memory, and refreshes for one room run one at a time. If the connection is missing or Jira refuses the refresh token, facilitators see that the owner or a co-owner must connect or reconnect Jira, and the room stays where it is.

### Loading the backlog

On session start the adapter reads the board configuration for the estimate field, then calls `GET /rest/agile/1.0/board/{boardId}/backlog` page by page, which returns issues ordered by rank ([source](https://developer.atlassian.com/cloud/jira/software/rest/api-group-board)). One pass yields the queue (tickets with no estimate, in rank order) and the backlog counters. Epics and sub-tasks are left out of both: epics group tickets and sub-tasks split one, so neither is estimated on its own. Jira gives every issue type a hierarchy level (-1 sub-task, 0 standard, 1 epic) and a sub-task flag, which hold when a type is renamed or translated. Only issues at level 0 and not flagged as sub-tasks enter the queue; without a level, the type names `Epic`, `Sub-task` and `Subtask` are left out. Tickets already started are left out too: an issue must sit in Jira's To Do status category (key `new`), so a status called Backlog, Open or To Do counts, in any language, and In Progress or Done does not. A ticket with a resolution (Done, Won't Do) is left out even in a To Do status, which some workflows allow. Tickets in the active sprint or a future sprint are left out; the backlog endpoint already omits them, and the adapter checks each issue's `sprint` field so the rule holds whatever the endpoint returns. A ticket whose only sprint has closed is back in the backlog and counts. A room with no board chosen, or whose backlog cannot load, says why, and facilitators can retry once the owner or a co-owner has fixed it.

A session ends when nobody has been connected to the room for 15 minutes. The next visit starts a new session: the backlog loads again and the session counters start at zero. A short drop-out or a page reload keeps the session.

### Queue filter

The rules above are a default that the room's owner or a co-owner can change, on the settings page. Each room stores its filter with its settings; a room that never changed it uses the default, which is the behaviour described in "Loading the backlog".

| Setting | Default | The other choice |
| --- | --- | --- |
| Sub-tasks | Left out | Included, in place of their parent (see "Sub-tasks in place of their parent"). Epics, and any type above them, always stay out: they group tickets and are never estimated. |
| Tickets in progress | Left out | Included: Jira's In Progress status category (key `indeterminate`) joins To Do. The Done category always stays out. |
| Resolved tickets | Left out | Included, when their status is in a category the filter takes. |
| Tickets with an estimate | Left out of the queue (they count in the backlog counters) | Included, for a re-estimation session. |
| Extra JQL | None | A JQL clause, at most 500 characters, sent as the backlog endpoint's `jql` parameter. It only narrows the backlog, for example `labels = frontend` or `component = Checkout`. |

- **Sub-tasks in place of their parent.** With sub-tasks included, the team votes on a ticket's sub-tasks rather than on the ticket (issue #64, owner's decisions of 2026-12-15). A parent with at least one sub-task the filter takes leaves the queue and the backlog counters, and its sub-tasks take its place: where the parent stands in the backlog's rank order, whether or not the filter takes the parent itself, in the order Jira lists them on the parent. Sub-tasks Jira does not list there follow, in backlog order. A parent none of whose sub-tasks the filter takes stays as an ordinary ticket. A sub-task whose parent is not in the backlog at all, for example because the parent is in a sprint, comes up at its own place in the backlog's rank order. A sub-task's card shows its parent, "Part of SHOP-134: Order confirmation page redesign", linking to the parent in Jira. The adapter asks Jira for each issue's `parent` and `subtasks` fields to do this; demo rooms follow the same rule on their sample backlog.
- **Sprints.** Tickets in an active or future sprint always stay out. The backlog endpoint never returns them, and fetching them separately would mix in a second rank order.
- **The counters** use the same filter as the queue, so "5 of 12 tickets estimated" counts the same tickets the session walks through.
- **Re-estimation.** With tickets that have an estimate included, the queue holds every ticket the filter takes, estimated or not, in rank order. The ticket card shows the estimate already in Jira once the cards are revealed, never before, so it cannot sway the vote. Confirming writes the new value through the estimation endpoint, replacing the old one; Jira keeps the old value in the ticket's history. Skipping leaves it alone. In the backlog counter a ticket counts once, estimated before or during the session, with its latest points. The session counters count every confirm.
- **A JQL error.** If Jira refuses the extra JQL, the room shows Jira's message where it shows any backlog error, with the code `jira_bad_filter`, and the owner or a co-owner fixes the filter in the settings.
- **Preview.** The settings page shows how many tickets the filter, as currently set in the form and not yet saved, would put in the queue, and lists the first 50 in rank order with their key, summary, type, status and estimate. It runs only when the owner or a co-owner presses **Preview queue**, through `POST /api/rooms/{slug}/queue-preview`, which only the owner and co-owners may call because it uses the room's Jira connection. It calls the same backlog code the room uses, so the preview and the session cannot disagree.
- **When a change applies.** A saved filter applies the next time the backlog loads: in a new session, or when a facilitator presses **Reload backlog**. Reload works between tickets, while nobody has voted on the current one, as well as after a failed load. When someone saves a filter that differs from the one the session loaded with, facilitators see "The queue filter changed. Reload the backlog to apply it." next to **Reload backlog**, until a reload applies it. A reload keeps the session's results: confirmed and skipped tickets keep counting and stay in the session summary, and the queue starts at the first ticket that has no result this session.

### Sorting by priority

Decided by the owner on 2026-12-15 (issue #63). A facilitator (the owner, a co-owner or a delegate) can sort the room's tickets by priority in Jira itself, from **Sort by priority** in the facilitator panel. It is allowed when Reload backlog is: between tickets, before anyone votes on the current one, or once the queue is done; demo rooms sort at any time.

- **Warning first.** A dialog says what will happen before anything moves: the board's backlog is reordered in Jira, for everyone who uses the board, and Jira keeps no record of the old order, so it cannot be undone. Only **Sort in Jira** goes ahead; Cancel changes nothing.
- **Which tickets.** The tickets the room's queue filter takes, its choices and extra JQL included, estimated or not. Sub-tasks never move: they follow their parent. Every other issue in the backlog keeps its place, and the room's tickets are sorted among the places they already hold.
- **What order.** Jira's own priority order, highest first, read through `GET /rest/api/3/priority` (Get priorities), in the order Jira returns it. Atlassian marks that call deprecated, but its replacement, Search priorities, needs `manage:jira-configuration`, a Jira-admin scope; Get priorities needs only `read:priority:jira`. Among tickets of the same priority, Jira's rank order stays. A ticket with no priority, or one Jira does not list, comes after the others, in rank order.
- **How.** `PUT /rest/agile/1.0/issue/rank` moves the tickets, at most 50 a call, after the issue just before each run of the room's places (or before the issue just after, at the top of the backlog). A run already in order is not sent, so sorting a sorted backlog changes nothing.
- **Afterwards.** The room reloads its backlog in the new order, and the facilitator sees how many tickets moved. If Jira refuses part way, the facilitator sees Jira's message, and the room still reloads, so it shows what moved.
- **Permission.** Reading priorities needs `read:priority:jira`, added in 2.0.0. A room connected before then keeps working for everything else; sorting says that its owner or a co-owner must connect Jira again. Self-hosters add the scope to their Atlassian app before upgrading, or connecting Jira fails.
- **Demo rooms** sort their own copy of the sample backlog, with Jira's standard order (Highest, High, Medium, Low, Lowest); nothing leaves the server.

### Editing a ticket from the room

Decided by the owner on 2026-12-15 (issue #62). When the room allows it, a facilitator (the owner, a co-owner or a delegate; anyone in a demo room) can change the current ticket's description and priority, from **Edit in Jira**, and add a comment to it, from **Comment in Jira**, in Jira. The two are small buttons under the ticket's description, on the line of Show more when there is one, seen only by facilitators (owner's decision, 2026-12-16). Players never can. It works at any point of a round and leaves the round as it is.

- **The room's owner decides.** A room setting, **Edit tickets in Jira**, off by default, also for rooms made before 2.0.0 (owner's decision, 2026-12-15). Only the room's owner can turn it on or off; co-owners see it in Room settings but cannot change it, and a save that tries is refused. While it is off, the ticket shows neither button and the room refuses edit commands, so nothing beyond estimates is written to Jira. Turning it off reaches a live room at once and closes the way to an edit in progress. Demo rooms have it on, and anyone setting up a demo room can turn it off.
- **Markdown.** The description is edited as Markdown. When the backlog loads, the server turns Jira's rendered description into Markdown and notes what Markdown cannot hold. It keeps paragraphs, line breaks, headings, bold, italic, strikethrough, inline code, code blocks with their language, links, bulleted and numbered lists (nested too), quotes and horizontal rules. It cannot hold tables, images and attachments, text colours, underline, superscript and subscript, panels, and mentions, which become plain links.
- **Warn and ask before losing anything.** When the description has something Markdown cannot hold and the facilitator changes it, saving first lists what would be lost, for example "a table, text colour", and goes ahead only on **Save and drop them**. Jira keeps the old description in the ticket's history. The server refuses such a save unless the room's command says the loss was accepted. Changing only the priority, or adding a comment, never touches the description.
- **Comments on their own.** Comment in Jira opens a dialog with only a comment box, so a facilitator can comment without opening the description and priority; Edit in Jira has no comment box (owner's decision, 2026-12-16). Both send the same edit command, and a comment alone sends no edit call.
- **Saving.** Only what changed is sent. The description and priority go in one `PUT /rest/api/3/issue/{key}`, the description as Atlassian Document Format converted from the Markdown; a comment goes through `POST /rest/api/3/issue/{key}/comment`, also as Atlassian Document Format. Links are kept only for http, https and mailto addresses. A description or comment holds at most 32,000 characters, and an empty comment is not sent. Writes go through the room's Jira connection, like estimates.
- **Priorities.** The dialog offers Jira's priorities in their configured order, read through Get priorities when a facilitator opens it. If the connection lacks the scope, the dialog says the owner or a co-owner must connect Jira again, and the description and comment still work if their scopes are there.
- **Afterwards.** Once Jira accepts, the room shows the new description and priority to everyone at once, without reloading the backlog, and the facilitator sees "Saved in Jira." The description shown is rendered from the Markdown on the server and sanitized like Jira's own. The queue does not move, even when the priority changes; Sort by priority applies priorities to the order. If Jira refuses, the facilitator sees Jira's message and the dialog keeps what they typed.
- **Permission.** A room connected before 2.0.0 lacks the scopes; saving says that its owner or a co-owner must connect Jira again.
- **Demo rooms** change their own copy of the sample backlog, and keep comments in memory without showing them; nothing leaves the server.

### Writing points

On confirm the adapter writes through the board's estimation endpoint. The estimation field is set per board configuration, and this endpoint works even when the field is not on an edit screen ([source](https://docs.atlassian.com/jira-software/REST/2017-09-06T07:06:51Z/)). The room advances only once Jira accepts the write.

### Ticket card

The card shows key and link, type, priority, epic, the reporter, labels, and the Jira-rendered description, collapsed after a few lines. The reporter is the person Jira shows on the ticket as having asked for it, not its creator, which is often an automation or an import (owner's decision, 2026-12-15, PR #57). Only the reporter's display name enters the room, and everyone with the room link sees it, like the rest of the ticket. A ticket Jira gives no reporter for, or hides the name of, shows no reporter chip. The room's usual scopes are enough: on a real board, the backlog returns the reporter's name (checked 2026-12-15, JC-24). Show more and Show less are each reader's own: the description stays as they left it while others vote and the round moves on, and only a new ticket starts collapsed again. The rendered HTML is sanitized on the server with nh3 to an allowlist of formatting tags and http, https and mailto links before any browser sees it. In the browser, plain-text web addresses in the summary and the description become links too (issue #56): only http and https ones, opening in a new tab with `rel="noopener noreferrer"`, without the punctuation that ends a sentence. Any other scheme, such as `javascript:` or `data:`, stays plain text; links Jira already made, code and preformatted blocks are left as they are. The links are built as page elements, never as HTML, and long addresses wrap, phones included. Remote view links the summary the same way; Mini mode keeps its one-line summary plain.

## Auth, rooms and delegates

Owners and delegates sign in; players only type a name.

Names at a table are unique, so everyone can tell who played what. The room refuses a name that another seat holds, whether that person is at the table, watching or away, ignoring case and extra spaces: "ana" is refused while "Ana" is seated. The same browser reconnecting keeps its own seat and name. A name is free again once its seat goes, by a removal, a log-out or a reset. A refused browser, including a returning one whose saved name is now taken, is sent back to the name form with the name it tried and the message "Someone at the table is already called Ana. Choose another name."

| Role | Signs in with | Can do |
| --- | --- | --- |
| Owner | Google or GitHub | Create, configure and delete rooms; name delegates; hand the room to someone else; run sessions |
| Co-owner | Google or GitHub | Everything the owner does except deleting the room and handing it over |
| Delegate | Google or GitHub | Run sessions in the rooms where they are listed |
| Player | Nothing | Vote |

Facilitator sessions live in a signed cookie, and an environment allowlist controls who may create rooms. The owner and co-owners list delegates per room by Google email or GitHub username. An entry is at most 254 characters, the longest an email address can be, and longer ones are refused before any other check. Matching uses the verified email or GitHub login, not the display name, which anyone can change.

### Co-owners and handing a room over

Each delegate entry has a role, set in the settings page's Delegates section: **Facilitator** (the default) runs sessions; **Co-owner** also manages the room. A co-owner can open Room settings and change every setting, including the queue filter and its preview; add and remove delegates and change their roles; rename the room; and connect, reconnect or disconnect Jira and choose the board. Only the owner can delete the room, offer it to someone else, and turn **Edit tickets in Jira** on or off (see "Editing a ticket from the room"); there is always exactly one person who can delete it. The owner is not in the delegates list, so nobody else can remove or demote them. Co-owners are matched like any delegate, by verified email or GitHub login, so the owner can name someone who has never signed in. A role change reaches a live room at once, like any delegate change: Room settings appears in, or leaves, that person's menu.

The room's Jira connection records who connected it (their email or GitHub login). Settings show it as "Connected by …", and when that is not the person looking, they add that Jira records estimates under that account and that Reconnect switches it to their own. Rooms connected before this was recorded count as connected by their owner.

The owner hands the room over in two steps, because a delegate is known only by email or login and the owner is matched on a stable account ID:

1. In Delegates, the owner presses **Make owner…** next to a delegate and confirms. That makes an offer. One offer is open at a time; a new one replaces it. The owner can cancel it, and removing that delegate cancels it too. It lapses after 7 days.
2. The delegate sees "<owner> offered you ownership of <room>" with **Accept** and **Decline**, on the home page beside the room and in the room under the header. Accepting while signed in records their account ID as the owner (`POST /api/rooms/<slug>/ownership/accept`). Their delegate entry goes, and the old owner stays on as a co-owner, by their email or GitHub login, so they do not lose access at once; the new owner can remove them. Declining clears the offer.

The new owner does not need to be on `ROOM_CREATOR_ALLOWLIST`, which only controls who may create rooms. The Jira connection stays as it is, so sessions carry on; the new owner reconnects with their own Atlassian account when it suits them.

| Request | Who | Does |
| --- | --- | --- |
| `POST /api/rooms/<slug>/ownership` `{provider, identifier}` | Owner | Offers the room to that delegate |
| `DELETE /api/rooms/<slug>/ownership` | Owner | Cancels the offer |
| `POST /api/rooms/<slug>/ownership/accept` | The offered account | Makes them the owner |
| `POST /api/rooms/<slug>/ownership/decline` | The offered account | Clears the offer |

### Sign-in

Sign-in is the OAuth 2.0 authorization-code flow with PKCE, through Authlib's client. The flow's state travels in a signed cookie that lasts ten minutes, so the server keeps no sign-in state. Google must report the email as verified. The session cookie is signed, HttpOnly and SameSite=Lax, lasts 30 days, and is Secure whenever the app is not on localhost. A tampered or expired cookie counts as signed out.

The owner is matched on the provider's stable account ID. A Google account matches only Google entries, and a GitHub account only GitHub entries.

### The menu behind your name

In the room header, your name and role are a button that opens a small menu:

| Who | Menu |
| --- | --- |
| Signed in, owner or co-owner of the room | Your rooms, Room settings, Log out |
| Signed in, anyone else (delegate or player) | Your rooms, Log out |
| Not signed in | Log out |

Every menu also has Theme (System, Light or Dark; see "Dark mode") and Tour, just before Log out (see "Tour"), and, for anyone seated in the room, Change name.

**Change name** (decided by the owner on 2026-11-25) changes the name shown at the table without leaving it. It opens a small form with the current name. Saving sends `POST /api/rooms/<slug>/rename` with the new name: like Log out, a web request that names the player by the player cookie and works whatever state the socket is in. The room's task renames the seat, which keeps its vote, its place, a coffee break or sitting out, and the person's role, which comes from their sign-in, not their name. The same rule as joining applies: a name another seat holds, ignoring case and extra spaces, is refused, and nothing changes. The server then sets the player cookie to the new name, with the same player ID, so the browser remembers it. The account name a signed-in person sees in headers comes from Google or GitHub and does not change here. On a phone it also holds what the wide header shows: the session and backlog counters and Mute; a player's menu adds Remote view (see "Phones").

The room name at the start of the header is a link to the home page, for everyone: a player who is not signed in finds the sign-in buttons there, and someone signed in finds their rooms. Room settings is the only way to the settings page from the room header. Your rooms goes to the home page, which lists the rooms you own or help run. Log out first takes the seat and any vote off the table, like a removal but without the "removed" notice. It does so with a web request, `POST /api/rooms/<slug>/leave`, which names the player by the player cookie and passes a `leave` command to the room's task; it works whatever state the room's socket is in, so a connection that dropped (a phone waking up, a network blip) cannot leave the seat behind with nobody able to take it back. Only if that request fails does the browser send `leave` on the socket instead. The request does nothing without a player cookie, and never starts a session just to leave it. Then someone signed in is signed out and taken to the home page; their player name stays in the browser, so opening a room again seats them as a player under that name. A player who is not signed in has their player cookie cleared (`DELETE /api/player`) and sees the name form again; the next name they type is a new player.

### Who may create rooms

`ROOM_CREATOR_ALLOWLIST` is a comma-separated list. Each entry is one of these:

| Entry | Who may create rooms |
| --- | --- |
| `*` | Anyone signed in with Google or GitHub |
| `ana@example.com` | That Google account, by verified email |
| `github:ana-dev` | That GitHub login |
| `google-domain:example.com` | Any account in that Google Workspace, by the `hd` claim, not the email's domain |
| `github-org:acme` | Any active member of that GitHub organisation |

A `github-org:` entry makes GitHub sign-in ask for the `read:org` scope. Membership is checked at sign-in and kept in the session, so someone who leaves the org keeps create rights until their session ends. An org that restricts third-party apps must approve this app first; until then the check fails closed.

### Rooms

The rooms page at `/` offers sign-in when signed out. Signed in, it lists the rooms the account owns or is a delegate of, with their role, and allowlisted owners can create one there. It opens with a hero in the green of the table. Signed out, the hero carries the headline, a fanned hand of cards (left out on phones), Try a demo and Watch the video; below it come Run a session with the sign-in buttons and the four steps of a session. Signed in, the hero says "Welcome back" with the first name, and the rooms are cards in a grid: the short name, its role, Open room and, for managers, Settings, with any ownership offer inside the card; the whole card opens the room. Create a room is the last card of the grid, and Practise first (Try a demo and Watch the video) follows the grid. Each room's settings page is at `/r/<slug>/settings` and only the owner and co-owners can use it; only the owner sees Delete room.

The owner or a co-owner can rename a room. The old short name keeps redirecting to the new one, also for room sockets, and no other room can take it. Deleting a room frees all its names and ends its live session on every screen.

Saved settings reach a live room through its command queue: a new scale from the next round, the timer default, sound, auto-reveal and Edit tickets in Jira at once, and a queue filter the next time the backlog loads. In the facilitator panel, the Seconds field and the Sound and Auto-reveal toggles change the running session only, and never the saved defaults.

Writes to the JSON API refuse a foreign `Origin` and any body that is not JSON.

A local fake provider stands in for Google and GitHub in tests and development. It runs only when `SCRUM_POKER_FAKE_SSO=1`, and the app refuses that setting outside localhost.

A year-long cookie keeps each player's name and a random player ID. The server sets it (HttpOnly) when the player types a name, and the room's WebSocket reads it to seat the player. Returning players skip the name prompt and get their seat back after a reconnect.

### What is stored where

Room definitions persist, so the link `/r/<slug>` survives restarts. Nothing about sessions is stored.

| Data | Lives in | Survives a restart |
| --- | --- | --- |
| Room slug, owner, delegates and their roles, an open ownership offer, Jira site and board, queue filter, scale, timer default, sound, auto-reveal and Edit tickets in Jira settings | SQLite file | Yes |
| Each room's Jira connection: refresh token (encrypted), account email, who connected it, site and board | SQLite file | Yes |
| Confirmed story points | Jira | Yes |
| Player name and ID | The player's cookie | Yes |
| Votes, results, session counters | Memory | No |

### Privacy link

Decided by the owner on 2026-12-20. `PRIVACY_URL`, an optional setting, is the address of the privacy policy that covers this copy of the app. When it is set, the footer of every page (the home page, which is also the sign-in page, a room and its settings) shows **Privacy**, linking to it in a new tab; when it is unset there is no link, so each self-hoster points to their own policy or to none. The app does not ship a policy of its own. The server checks at start-up that the setting is a full `http://` or `https://` address and refuses anything else, naming it; `/api/me` gives it to the page as `privacy_url` (`null` when unset).

The hosted service at `poker.nijalabs.com` sets it to nijalabs' policy, which states what the app stores, writes to Jira and shares. A change that stores something new, asks Jira for a new scope or write, adds a third party or analytics, or changes how long a cookie lasts needs that policy updated before it ships.

## Demo rooms

Demo rooms let anyone practise, as a player or a facilitator, with no sign-in and no Jira. Each visitor gets a private room of their own, with a team of bots and a made-up backlog. They are off unless `DEMO_ROOMS=1`.

- **Starting one.** With demo rooms on, the home page offers **Try a demo**. It asks the server for a new room, `demo-` and eight random letters and digits, and opens it. Short names starting with `demo-` are reserved, so a stored room can never take one.
- **Memory only.** A demo room never reaches SQLite. It lives as long as its live session: it ends, and its name stops working, after its idle time with no person connected, or on a restart. At most 20 run at once (`DEMO_MAX_ROOMS`), and the idle time is 30 minutes (`DEMO_IDLE_SECONDS`, in seconds). The room's state carries that idle time (`demo_idle_seconds`), and the demo banner gives it, so it always matches the setting. Past the limit, the server refuses a new one (503) with a light-hearted message: the bots are busy estimating someone else's backlog, so grab a coffee and come back in a few minutes. The home page shows it as a calm note with a steaming cup, not as an error, and **Try a demo** stays available to try again.
- **Everyone facilitates.** Anyone with the link gets the session controls, so the visitor can share it to bring colleagues in. A demo room starts with Fibonacci cards, a 30-second countdown and the sound on.
- **The backlog** is a copy of a sample backlog shipped with the app, made-up tickets in the same shape as Jira's, with some already estimated. Confirming points writes to that copy only, so the counters move; nothing reaches Jira, and no fake OAuth pages are exposed.
- **The bots** are four players, Ada, Bo, Cleo and Dev, who join with the room. They are ordinary connections inside the server: they see only their own snapshot and send the same commands a browser would, so the room task stays the only writer and votes stay hidden until reveal. A few seconds after each round opens, each bot votes near a size the ticket "really" is (the same for every bot), shifted by the bot's own habit of guessing high or low and a little chance; now and then one plays "?" or takes a short coffee break first. They answer a reset's check-in. A facilitator can remove a bot like any player, and **Add a bot** seats one more, up to eight. Bots do not keep a room alive: only people do.
- Every screen shows that it is a demo: the players are bots, the backlog is made up, and nothing reaches Jira.
- **Setting up.** Decided by the owner on 2026-11-19. The demo banner also offers **Set up this room**, which opens the room's settings page, for anyone with the link, like the session controls. It is the real settings page with what a demo room cannot do left out: the short name stays, nothing is deleted or handed over, Jira is a pretend site ("Demo Co") already connected to its SHOP board, and Delegates shows one sample entry, read-only, with a note that real delegates need a real room. The scale, the countdown, sound and auto-reveal defaults, Edit tickets in Jira, and the queue filter with its preview all work, on the demo's own copy of the record, in memory (`PATCH /api/demo/<slug>/settings`, `POST /api/demo/<slug>/queue-preview`), and reach the live room like any saved settings. A changed filter applies through **Reload backlog**, which demo rooms offer too, at any time rather than only before the first vote: the bots vote within seconds of each round, and simply vote again.
- **The sample backlog's other tickets.** So the queue filter has something to show, the sample backlog also holds an epic, two sub-tasks of SHOP-136 (which take its place when sub-tasks are included), a ticket in progress and one resolved as Won't Do; the default filter leaves them all out, so the queue and counters are as before. The demo understands the same small JQL subset as the development fake: `field = value` and `field in (a, b)`, joined by AND, on labels, type, priority, status and key; anything else gets a message saying so.
- **Tour.** The demo banner has a **Take the tour** button beside **Add a bot**, there every time, since practising is what demo rooms are for. It stands in for the once-only offer, which demo rooms do not show (see "Tour").
- **The video.** Beside **Try a demo**, **Watch the video** opens the 30-second narrated tour (`/tour.mp4`, see "Guide pictures") in a player over the home page. It starts playing at once; Close or Escape stops it and closes the player. With demo rooms off, the button has a small section of its own on the home page. `TOUR_VIDEO=0` hides it either way (it is on by default); `/tour.mp4` itself stays served, since the README links to it.

## Mini mode

Mini mode is a small always-on-top window with the ticket key, the countdown, the card row and the voted count. It uses the Document Picture-in-Picture API, which works on desktop Chrome and Edge 116+ and Firefox 151+, but not Safari ([source](https://developer.mozilla.org/docs/Web/API/Document_Picture-in-Picture_API#browser_compatibility)). Safari falls back to a normal small popup, which does not stay on top.

The main tab stays open and holds the connection. The countdown sound plays from it, so sound works in mini mode too. The mini view is drawn by the main tab into the mini window, so votes go through the main tab's connection. While the mini window is open, its timer also keeps the main tab's countdown and sound on time, because browsers slow the timers of hidden tabs. A popup closes when the main tab closes; a Picture-in-Picture window does so by itself.

## Phones

A window 640 px wide or narrower gets a phone layout of the room. Wider windows keep the layout above unchanged. The layout changes nothing the server sends or accepts. Every page fits common phones, 360 to 430 px wide and down to 667 px tall, with nothing scrolling sideways except rows meant to, such as the docked final points.

- **Header.** One row: the room name (still the link home), "Ticket 4 of 8", Copy link as an icon, and the menu. The counters and Mute move into the menu. Mini mode is left out: phones offer no Picture-in-Picture window.
- **Table.** Each seat is a small chip, three to a row: a card mark (filled when voted, dashed when not) and the name. After reveal the seats show small turned cards, four to a row, above the results and the vote spread.
- **Dock.** Your cards stay in a panel fixed to the bottom of the screen, in rows of five, with Coffee break and Sit out. A facilitator's dock adds the next step: Reveal cards with the voted count while voting; after reveal the cards make way for the final points and Confirm. The final points wrap onto at most two rows, which hold a whole Fibonacci or T-shirt scale on any common phone; a longer custom scale scrolls within those two rows. A **⋯** button beside it opens the rest of the facilitator panel (countdown, Restart vote, Skip, Rewind, Reload backlog, Reset room, auto-reveal, Up next, Session summary) in a sheet that rises from the bottom and closes with its Close button or Escape.
- **Remote view.** For a player who follows the session on a shared screen, Remote view in the menu turns the phone into a remote: the ticket key and title, a voted bar with the countdown, and the scale's cards large, three to a row, with Coffee break and Sit out among them. After reveal it shows the player's own card beside the most-chosen one, with the average and median. Full room switches back. The choice is kept in the browser (`localStorage`), only applies at phone width, and is not offered to facilitators, who need the dock.

## Dark mode

Every page has a light and a dark palette. By default the app follows the device's setting (`prefers-color-scheme`). The Theme choice (System, Light or Dark) is in the room menu and in the footer of every page; it is kept in the browser (`localStorage`) and applied before the page draws, so a dark page never flashes light. The palettes are the same tokens with other values: the green table and the card faces stay as they are, and every text colour keeps a contrast of at least 4.5:1 on its background in both.

## Tour

A short guided tour explains the room to whoever opens it, and the settings page to the owner and co-owners.

- **Offered once.** The first time someone is in a room, a note under the header offers **Take the tour** or **No thanks**. Either answer is kept in the browser (`localStorage`), so the note does not come back. A note left unanswered keeps coming back until a week after it was first shown, then counts as No thanks (owner's decision, 2026-12-16); the browser keeps the date of that first showing, and a demo room, which hides the note, starts no week. A first visit to the settings page offers that page's tour the same way, kept separately.
- **In demo rooms**, the demo banner offers **Take the tour** every time instead (see "Demo rooms").
- **On demand.** **Tour** in the room menu and in the footer of the room and settings pages starts the tour again at any time.
- **By role.** Everyone sees the ticket, the table, their cards, what the reveal shows, and the menu. A facilitator also sees Reveal cards with the other controls, the final points and Confirm, the countdown, and Up next with the session summary; on a phone the dock and the **⋯** sheet stand in for the panel. The owner and co-owners also hear where Room settings is.
- **Show me more.** The room tour's last step also offers **Show me more**, which carries on into a second part, numbered on from the first. Everyone learns the Session and Backlog counters (in the menu on a phone, so not there), Copy link, Mini mode (not on a phone), what Thinking, Voted, Away and the coffee cup mean on the table, and how to read the reveal: consensus or the most-chosen card, the Highest and Lowest marks, the splitting hint, and cards without a value. A facilitator also learns Restart vote, Skip and Rewind; Reset room and Reload backlog (no Reload in a demo room); removing a player; Auto-reveal and Sound for the session; and the session summary. On a phone these point at the **⋯** button. The owner and co-owners end on Room settings. Done ends the tour after either part.
- **The settings tour** walks through the room link, Jira, the queue filter and its preview, the scale, the countdown, sound and reveal settings, and delegates, a few sentences each: what each queue filter choice adds, when to use T-shirt or a custom scale, facilitator against co-owner, and that Jira records writes under whoever connected it. The owner's Delegates step also covers Make owner…; a co-owner's does not. When the setup checklist shows, the tour starts with it.
- **Setup checklist.** The settings page of a room that is not ready to run a session, with no Jira connection or no board, shows a **Get this room ready** checklist at the top, to the owner and co-owners. Its steps: Connect Jira, Choose the board and save, Preview the queue, Add a delegate (optional), and Share the room link, with **Copy link** and **Open the room**. Each step links to its section and ticks itself off: the first two and the delegate from the saved room, the preview and the copy once done on this page. When the room becomes ready while the page is open, the checklist says so and stays until the page is left; a room that is ready when the page opens shows none. It is hidden when Jira is not set up on the server.
- **How a step looks.** The part of the page it explains is outlined and the rest dimmed; a caption beside it gives a title, a sentence or two, "Step 2 of 6", and Back, Next and Done. The page stays usable underneath. Escape or Close ends the tour and returns focus where it was. A step whose part is not on the page (Up next with an empty queue, Remote view's table) shows its caption on its own. The tour follows the theme and respects reduced motion.
- The tour is drawn by the page alone: no library, nothing sent to the server.

## Guide pictures

The pictures in the user and admin guides (`docs/images/`) are screenshots taken by `scripts/guide_pictures.py`, which runs the app with the fake sign-in, the fake Jira and the fake backlog and drives it with Playwright. Run it again when a screen changes. The pictures show only the fakes' made-up people and tickets.

The 30-second tour video is recorded the same way (`scripts/tour_video.py`) and narrated from `docs/video/tour-voiceover.md` (`scripts/tour_voiceover.py`). GitHub does not play videos kept in a repository, so the MP4 sits in `frontend/public/` and the app serves it at `/tour.mp4`, with byte ranges for Safari; the README's poster links there.

## HTTPS

The app is served over HTTPS only, and room connections use secure WebSockets. Local development on `localhost` is the one exception.

- TLS ends at a reverse proxy or load balancer in front of the container, and the app reads the proxy's forwarded-protocol header. It believes the header only from the addresses in `FORWARDED_ALLOW_IPS` (default `127.0.0.1`)
- A plain-HTTP request is redirected (308) to the same path on `APP_BASE_URL`, never to the Host the request named. A plain WebSocket is refused. `/healthz` answers over plain HTTP, for health checks
- Responses carry `Strict-Transport-Security: max-age=31536000`
- The session cookie and the player cookie are marked Secure
- Google, GitHub and Atlassian sign-in return to `https://` callback addresses

Two setups ship with the app. `deploy/` puts [Caddy](https://caddyserver.com) in front of the container to end TLS and renew the certificate, for a host of its own. `deploy/nginx/` fits a host whose nginx already serves other sites: nginx ends TLS with a certbot certificate and reaches the app on `127.0.0.1:8100`.

Mini mode depends on this too: the Document Picture-in-Picture API is only available on pages served over HTTPS ([source](https://developer.mozilla.org/docs/Web/API/Document_Picture-in-Picture_API)).

## Packaging

A multi-stage Docker build compiles the single-page app in a Node stage, then copies it into a slim Python image that serves both the page and the API. Configuration comes from environment variables, the SQLite file sits on one mounted volume, and the app runs as a single replica. The image runs one uvicorn worker as a non-root user, keeps the SQLite file at `/data/scrum-poker.sqlite3`, listens on `PORT` (default 8000) and has a health check on `/healthz`. The app reads the proxy's headers itself, so uvicorn's own proxy-header handling is off.

## Versions and releases

Decided by the owner on 2026-11-19. The app follows semantic versioning, from 1.0.0:

- **Major** for anything a self-hoster must act on: a removed or renamed setting, a change to the deploy files, or a rooms-file migration that cannot be undone.
- **Minor** for new features.
- **Patch** for fixes, and for a change that only touches demo rooms (decided by the owner on 2026-11-20).

`version` in `pyproject.toml` is the one source. The server reads it from the installed package and reports it on `/healthz` (`{"status": "ok", "version": "1.0.0"}`). The front end gets it at build time, from the same file, and the footer of every page shows it as a link to that version's release notes on GitHub. `frontend/package.json` carries no version of its own.

A release is a git tag `vX.Y.Z` on `main` and a GitHub Release whose notes GitHub generates from the merged pull requests. `scripts/release.sh X.Y.Z` makes both, after checking that `main` is clean and current and that `pyproject.toml` already says that version; the version itself changes in an ordinary pull request first. Production is deployed from a release tag, not from `main`, so it always runs a release, and rolling back is deploying the previous tag.

## Related open-source projects

No existing project is a self-contained container with a Jira-driven queue, so the app is built rather than forked. These open-source projects gave ideas:

| Project | Stack | Idea taken |
| --- | --- | --- |
| [Thunderdome](https://github.com/StevenWeathers/thunderdome-planning-poker) | Go, Svelte, Postgres | Leader role, spectators, auto-finish voting |
| [planning-poker](https://github.com/hellomuthu23/planning-poker) | React, Firestore | Scale presets, voted/not-voted status |
| [AgileKit](https://github.com/spokvulcan/poker-planning) | Next.js, Convex | Two-way Jira Cloud sync over OAuth |

## Sources

- [Jira Software Cloud REST API, board group](https://developer.atlassian.com/cloud/jira/software/rest/api-group-board): backlog endpoint and rank order
- [Jira Software scopes for OAuth 2.0 (3LO)](https://developer.atlassian.com/cloud/jira/software/scopes-for-oauth-2-3LO-and-forge-apps/): granular scopes
- [OAuth 2.0 authorization code grants (3LO) for apps](https://developer.atlassian.com/cloud/jira/software/oauth-2-authorization-code-grants-3lo-for-apps/): the estimate scope
- [Jira Software REST API reference](https://docs.atlassian.com/jira-software/REST/2017-09-06T07:06:51Z/): estimation field and board configuration
- [jira.js OAuth 2.0 guide](https://mrrefactoring.github.io/jira.js/guide/oauth2-authentication): API routing and rotating refresh tokens
- [MDN, Document Picture-in-Picture API](https://developer.mozilla.org/docs/Web/API/Document_Picture-in-Picture_API): browser support and the HTTPS requirement for mini mode
