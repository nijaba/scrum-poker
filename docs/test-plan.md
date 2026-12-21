# Scrum poker test plan

Every requirement in the [Scrum poker design](design.md) has at least one test case here, grouped by area and run at the cheapest level that proves it.

## Approach

Tests run at five levels, and each case below names its level. A build step ships when the cases for its area pass.

| Level | Covers | Tool |
| --- | --- | --- |
| Unit | Room engine rules with no network: rounds, queue, results, scales | pytest |
| Integration | HTTP and WebSocket endpoints, the SQLite store, Jira calls against a fake Jira | pytest with the FastAPI test client |
| E2E | Whole flows in real browsers, one facilitator and several players at once | Playwright |
| Sandbox | Jira calls against a real Jira Cloud test site | pytest, run before each release |
| Manual | What automation cannot judge: always-on-top behaviour and sound | Checklist, run before each release |

CI on GitHub Actions runs the Unit, Integration and E2E levels on every pull request and every push to `main`: E2E in Chromium, Firefox and WebKit (standing in for Safari; Edge shares Chromium's engine), plus the image cases PK-01 to PK-03, since the runner has Docker. Sandbox and Manual stay outside CI.

## Test data and environments

The cases below assume these fixtures. The fake backlog gives known counters: 4 of 12 tickets estimated, 16 points.

| Item | What it is | Used by |
| --- | --- | --- |
| Fake backlog | 12 tickets in a fixed rank order: 8 without an estimate, 4 with estimates totalling 16 points | Unit, Integration, E2E |
| Fake Jira | A local stand-in for Atlassian sign-in and the board, backlog and estimation endpoints, that can be told to fail | Integration, E2E |
| Fake SSO provider | A local OAuth stand-in that signs in an owner, a delegate and an outsider | Integration, E2E |
| Jira sandbox | A Jira Cloud test site with one company-managed and one team-managed board | Sandbox |
| Real SSO accounts | One Google and one GitHub test account | Manual |
| Browsers | Desktop Chrome, Edge, Firefox and Safari | E2E, Manual |

## Room engine

### Rounds and reveal

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RE-01 | Three players vote | Everyone sees three face-down cards; no client receives a value | Integration |
| RE-02 | Facilitator reveals | All cards turn face up on every screen | E2E |
| RE-03 | Player changes a vote before reveal | The latest card counts and stays hidden | Unit |
| RE-04 | Player votes after reveal | The vote is rejected | Unit |
| RE-05 | Facilitator restarts the vote | Cards clear and voting reopens | Unit |
| RE-06 | Player sends a facilitator command | The command is rejected | Integration |

### Results on reveal

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RR-01 | Votes 3, 5, 5 | Average 4.3, median 5, most chosen 5 (2 of 3) | Unit |
| RR-02 | Votes 5, 5, 5 | Average 5.0, median 5, consensus on 5 | Unit |
| RR-03 | Votes 3, 5 and "?" | "?" is left out: average 4.0, median 4 | Unit |
| RR-04 | T-shirt votes S, M, M with S=2 and M=3 | Average 2.7, median 3, most chosen M (2 of 3) | Unit |
| RR-05 | Every player votes "?" | No average or median is shown | Unit |
| RR-06 | Reveal with three players | All three figures show on every screen | E2E |
| RR-07 | Votes 3, 5, 5, 8 and "?" | The spread lists 3 (1), 5 (2), 8 (1), ? (1) in scale order; highest card 8, lowest 3 | Unit |
| RR-08 | Votes 5, 5, 5 | No highest or lowest card is marked | Unit |
| RR-09 | Reveal 3, 5 and 8 in the browser | Every screen shows the spread bars and marks the players who chose 8 and 3 as highest and lowest | E2E |
| RR-10 | Four players joined Fay, Ana, Ben, Cid; Fay votes 8, Ana 3, Ben "?", Cid does not vote; reveal, then restart | After reveal every screen seats Ana, Fay, Ben, Cid; after the restart, Fay, Ana, Ben, Cid again | E2E |
| RR-11 | As RR-10, with reduced motion on in every browser | The cards turn with no transition and the seats are in order at once | E2E |

### Queue and counters

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RQ-01 | Session starts on the fake backlog | Queue holds the 8 unestimated tickets in rank order; backlog counter shows 4 of 12, 16 points | Unit |
| RQ-02 | Facilitator confirms 5 points | Session counter shows 1 ticket, 5 points; backlog shows 5 of 12, 21 points; the next ticket loads | Unit |
| RQ-03 | Facilitator skips | The next ticket loads; counters stay the same | Unit |
| RQ-04 | Facilitator rewinds | The previous ticket loads with its result | Unit |
| RQ-05 | Rewind, then confirm 8 instead of 5 | Session counter shows 1 ticket, 8 points; backlog shows 5 of 12, 24 points | Unit |
| RQ-06 | Rewind on the first ticket | Nothing changes | Unit |
| RQ-07 | Full session in the browser: vote, reveal, confirm, skip, rewind | Every screen follows the facilitator and shows the same counters | E2E |
| RQ-08 | Facilitator jumps to the third ticket after the current one | It loads; the tickets passed over stay pending; the counters do not change | Unit |
| RQ-09 | Rewind after a jump | The ticket just before it in the queue loads | Unit |
| RQ-10 | Jump to a key that is not in the queue | Rejected; nothing changes | Unit |
| RQ-11 | Facilitator chooses a ticket in Up next, in the browser | Every screen moves to that ticket | E2E |
| RQ-12 | A facilitator looks at the session controls | Rewind and Skip sit side by side on one line, Rewind first, with « and » icons; their names stay Rewind and Skip | E2E |

### Countdown and sound

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RC-01 | Start the countdown with no setting | It runs 30 s on every screen | Integration |
| RC-02 | Start the countdown set to 45 s | It runs 45 s | Integration |
| RC-03 | Countdown expires | "Time's up" shows; cards stay hidden | Integration |
| RC-04 | Player joins mid-countdown | Sees the same remaining time, within 1 s | E2E |
| RC-05 | Sound left at its default | No sound plays | Manual |
| RC-06 | Sound switched on | Ticks in the last five seconds and a chime at zero | Manual |
| RC-07 | One player mutes locally | That player hears nothing; the others still do | Manual |

### Scales

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RS-01 | Owner picks Fibonacci | Players see the Fibonacci cards | Integration |
| RS-02 | Owner picks T-shirt | Players see sizes; confirmed points use the mapped value | Integration |
| RS-03 | Owner enters a custom list | Players see exactly those cards, in order | Integration |
| RS-04 | Owner changes the scale between rounds | The next round uses the new cards | Unit |
| RS-05 | A room was saved with an older Fibonacci list (1 to 21) | It loads with the current cards, 1 to 55 and ? | Integration |

### Room reset

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RX-01 | Reset with 3 connected players and 2 who left | The player list shows only the 3 connected players | Integration |
| RX-02 | A departed player returns after the reset | Seated as a new player, with the name from the cookie | E2E |
| RX-03 | Reset after two confirmed tickets | Queue position and session counters stay the same | Unit |
| RX-04 | Reset during a vote | Cards clear and voting reopens | Unit |
| RX-05 | A snapshot sent to one player | Other seats carry an opaque handle, never the real player id | Unit |
| RX-06 | A connection sends a join naming another player's id | It keeps its own cookie seat; the named seat is untouched | Integration |

### Auto-reveal

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RV-01 | Auto-reveal on; the last of three connected players votes | The cards reveal on every screen | Integration |
| RV-02 | Auto-reveal on; one seated player is away | The cards reveal once the connected players have voted | Unit |
| RV-03 | Auto-reveal off; everyone votes | The cards stay face down | Unit |
| RV-04 | Owner saves auto-reveal on in the room settings | A live session switches on; new sessions start with it on | Integration |
| RV-05 | Facilitator switches auto-reveal for the session | The session follows; the saved setting does not change | Integration |
| RV-06 | Auto-reveal switched on after everyone has voted | The cards reveal at once | Unit |
| RV-07 | Auto-reveal on; a player sends auto-reveal commands | Rejected | Integration |

### Sitting out and removing players

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| SO-01 | A player sits out | They leave the table, their vote is dropped and the voted count stops counting them; they still see the room | Unit |
| SO-02 | A player who sits out votes | Rejected | Unit |
| SO-03 | A player sits out, then joins the table | Seated again and can vote | Unit |
| SO-04 | Reset while a player sits out | They still sit out after checking in | Unit |
| SO-05 | The facilitator sits out in the browser | The table lists them as watching; the facilitator panel still works | E2E |
| RP-01 | Facilitator removes a player | The seat and its vote disappear on every screen | Integration |
| RP-02 | The removed player, in the browser | Sees that a facilitator removed them, and can join again | E2E |
| RP-03 | A player sends a remove command | Rejected | Integration |

### Little extras

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| EE-01 | A player at the table takes a coffee break | Every snapshot marks them on a break; they do not count as voted and auto-reveal waits for them | Unit |
| EE-02 | A player on a break votes, or presses ☕ again | The break ends | Unit |
| EE-03 | A player sitting out, or not seated, takes a break | Rejected | Unit |
| EE-04 | A player takes a break over the socket | Every screen sees the break; no vote value is sent | Integration |
| EE-05 | Votes include the scale's highest numeric card (55; XXL on T-shirt; the top of a custom list) | The results carry the splitting hint; votes without it do not | Unit |
| EE-06 | Every vote is "?" | The results say nobody knows; one numeric vote, or no votes, does not | Unit |
| EE-07 | Five players vote 8 | The results mark a perfect consensus; four players, or five who all vote "?", do not | Unit |
| EE-08 | A player takes a break in the browser, then votes | The other screens show a cup by their name, then the cup goes | E2E |
| EE-09 | Reveal with a 55, then with every vote "?" | Every screen shows "Have you considered splitting this?", then "Nobody knows. Ship it?" | E2E |
| EE-10 | Five players vote 5 and reveal | Every screen marks the perfect consensus | E2E |
| EE-11 | A player types the Konami code in the room | Their cards switch to the arcade deck and the page says so; it stays after a reload; other players' screens are unchanged; typing it again brings the classic deck back | E2E |
| EE-12 | The Konami code typed into the name field | Nothing changes | E2E |

### Sharing your screen

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| SS-01 | A facilitator turns on Hide my card and votes | The chosen card looks exactly like the others and the hand says a card is chosen; it is still pressed for screen readers; the table shows them as voted, and the reveal shows their card | E2E |
| SS-02 | The same person reloads, then turns Hide my card off | The switch stays on after the reload; turning it off marks the chosen card again | E2E |
| SS-03 | They vote from mini mode with Hide my card on | The mini view marks no card and does not name the vote; it says a card is chosen | E2E |

### Session summary

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| SM-01 | Confirm two tickets and skip one | Facilitators' snapshots list the three in queue order, with status, points, average and vote counts per card, and no names | Integration |
| SM-02 | A player's snapshot | Holds no summary | Integration |
| SM-03 | Rewind and re-estimate a ticket | The summary lists it once, with the new points and votes | Unit |
| SM-04 | Facilitator copies the summary and downloads the CSV, in the browser | The text and the CSV list the same tickets and points | E2E |

## Jira Cloud

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| JC-01 | Owner connects the room to Jira | Consent asks for the sixteen scopes; the room can list boards | Sandbox |
| JC-02 | Load the backlog | Tickets arrive in Jira's rank order | Sandbox |
| JC-03 | Backlog mixes estimated and unestimated tickets | Only unestimated tickets enter the queue | Integration |
| JC-04 | Backlog of 120 tickets | All 120 load, in rank order | Integration |
| JC-05 | Confirm 5 points on a company-managed board | The ticket's estimate reads 5 in Jira | Sandbox |
| JC-06 | Confirm 5 points on a team-managed board | The ticket's estimate reads 5 in Jira | Sandbox |
| JC-07 | Jira rejects the write | The facilitator sees the error; the room stays on the ticket | Integration |
| JC-08 | Jira is unreachable on confirm | The room stays on the ticket; a retry succeeds once Jira is back | Integration |
| JC-09 | Access token expires mid-session | The app refreshes it, stores the new refresh token, and the write succeeds | Integration |
| JC-10 | Refresh token is no longer valid | Facilitators see that the owner must reconnect Jira | Integration |
| JC-11 | Delegate confirms points | The write uses the room's connection; Jira's history names the owner | Sandbox |
| JC-12 | The room's Jira connection is missing or lapsed when a facilitator confirms | Facilitators see that the owner must connect Jira; the room stays on the ticket | Integration |
| JC-13 | Inspect the SQLite file | Refresh tokens are stored encrypted | Integration |
| JC-14 | Ticket card | Shows key and link, type, priority, epic, reporter, labels and description; a long description is collapsed; a ticket with no reporter shows no reporter chip | E2E |
| JC-20 | A player expands a long description, then others vote and the cards are revealed | It stays expanded until that player collapses it or the room moves to another ticket, which starts collapsed (issue #43) | E2E |
| JC-21 | A ticket's summary and description hold http and https addresses, a link Jira made, `javascript:`, `data:` and `ftp:` text, and an address in a code block | The http and https addresses are links opening in a new tab, without a sentence's full stop; Jira's link is unchanged; the rest stays plain text; a long address wraps on a phone (issue #56) | E2E |
| JC-22 | The same summary in Remote view | Its address is a link opening in a new tab | E2E |
| JC-23 | Load the backlog; the first ticket has a reporter, the next none | The backlog request asks for the reporter; only its display name reaches the room, and the ticket with none has no reporter | Integration |
| JC-24 | Load a real board's backlog with the room's usual scopes | Tickets name their reporter; if Jira leaves it out, the card shows no reporter chip and nothing else changes | Sandbox |
| JC-15 | Backlog holds epics, with and without an estimate | Epics are left out of the queue and the backlog counters; a type at Jira's epic level counts as an epic whatever its name | Integration |
| JC-16 | Backlog holds sub-tasks, with and without an estimate | Sub-tasks are left out of the queue and the backlog counters; a type at Jira's sub-task level, or flagged as a sub-task, counts as one whatever its name | Integration |
| JC-17 | Backlog holds tickets in progress, in review and done, and To Do tickets whose status has another name | Only tickets in Jira's To Do status category enter the queue and the backlog counters | Integration |
| JC-18 | Backlog response holds tickets in the active sprint, a future sprint and a closed sprint | The active- and future-sprint tickets are left out; the closed-sprint ticket enters the queue | Integration |
| JC-19 | Backlog holds resolved tickets, one in a To Do status | Resolved tickets are left out of the queue and the backlog counters, whatever their status | Integration |

### Queue filter

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| QF-01 | A room with no saved filter | The queue and counters are exactly as in JI cases: standard types, To Do category, no resolution, no estimate, no sprint | Unit |
| QF-02 | Include sub-tasks | Sub-tasks join the queue; epics still stay out | Unit |
| QF-03 | Include tickets in progress | In Progress category tickets join; Done stays out | Unit |
| QF-04 | Include resolved tickets | Resolved tickets in a taken status category join | Unit |
| QF-05 | Include tickets with an estimate | They join the queue in rank order; the card shows the Jira estimate only after reveal; confirming replaces it; the backlog counter counts each ticket once with its latest points | Unit |
| QF-06 | Extra JQL | Sent to Jira as `jql`; the fake narrows by it; a refused JQL shows Jira's message with `jira_bad_filter` | Integration |
| QF-07 | Save the filter | Only the owner can; it survives a restart; a bad value is refused (422); the database upgrades with no filter set | Integration |
| QF-08 | Preview the queue | Uses the unsaved filter; lists the count and the first 50 tickets as a session would load them; refused to delegates and visitors; a JQL error is shown | Integration |
| QF-09 | Reload backlog between tickets | Applies the saved filter; refused once someone has voted; confirmed and skipped tickets keep counting and stay in the summary | Integration |
| QF-10 | Owner edits and previews the filter in the browser | The preview lists the tickets; after saving, a session loads the same queue | E2E |
| QF-11 | Extra JQL against real Jira Cloud | Jira narrows the backlog; a typo shows Jira's message | Sandbox |
| QF-12 | The owner saves a different filter during a session | Facilitators' snapshots say the filter changed, players' don't; a reload clears it; saving the same filter back clears it too | Integration |
| QF-13 | Sub-tasks included; a parent in the backlog has two sub-tasks the filter takes, listed on the parent in the other order than their backlog rank | The parent leaves the queue and the backlog counters; its sub-tasks stand where it stood, in the parent's order; the ranks run on without a gap; each sub-task names its parent and links to it (issue #64) | Integration |
| QF-14 | Sub-tasks included; a parent none of whose sub-tasks the filter takes, a sub-task whose parent is not in the backlog, and a parent the filter leaves out | The first parent stays as an ordinary ticket; the orphan sub-task comes up at its own rank; the left-out parent's sub-tasks still stand where it stood | Integration |
| QF-15 | Sub-tasks left out (the default) | Parents stay in the queue and nothing moves | Integration |
| QF-16 | A sub-task comes up in the room | Its card shows "Part of" its parent, linking to it in Jira | E2E |

### Sorting by priority

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| SP-01 | Sort the room's tickets among other backlog issues, with equal, missing and unknown priorities | Highest priority first in Jira's order; rank order kept among equals; no or unknown priority last; other issues and sub-tasks keep their places; runs already in order are not sent; a sorted backlog sends nothing | Unit |
| SP-02 | A facilitator sorts a room's backlog | Jira's backlog ends up in that order, in calls of at most 50 issues; the room reloads in the new order; the facilitator learns how many tickets moved | Integration |
| SP-03 | Sorting once someone has voted, or from a player's connection | Refused, and nothing moves in Jira | Integration |
| SP-04 | The connection lacks the priority permission, or Jira refuses a rank | The facilitator is told the owner must connect Jira again, or sees Jira's message; the room reloads after a partial sort | Integration |
| SP-05 | A facilitator sorts in the browser | The dialog warns that Jira is changed with no undo; Cancel changes nothing; Sort in Jira reorders the queue | E2E |
| SP-06 | A demo room sorts | Its sample backlog is sorted by the standard priorities; nothing is sent anywhere | Unit |
| SP-07 | Sort a real board | Get priorities returns the configured order; the backlog in Jira shows the new order | Sandbox |
| TE-01 | Turn Jira's rendered descriptions into Markdown | Paragraphs, breaks, headings, bold, italic, strikethrough, code, code blocks with language, links, nested lists, quotes and rules come through; tables, images, colours, underline, superscript, subscript, panels and mentions are named as lost; scripts and unknown tags leave no markup | Unit |
| TE-02 | Turn Markdown into Atlassian Document Format and into the room's HTML | Every construct TE-01 keeps maps to its ADF node or mark; links other than http, https and mailto become plain text; raw HTML stays text; the HTML is sanitized like Jira's | Unit |
| TE-03 | Markdown out of a description and back | A description with only what Markdown holds comes back to the same Markdown | Unit |
| TE-04 | A facilitator saves a new description and priority and adds a comment | One edit call carries only what changed, as ADF and a priority id; the comment goes to the comment call; everyone sees the new description and priority; the queue does not move | Integration |
| TE-05 | Saving a description that would lose formatting | Refused unless the loss is accepted; accepted, it saves; a priority change or a comment alone needs no acceptance | Integration |
| TE-06 | Editing from a player's connection, a ticket that is no longer current, too long a text, or an empty comment | Refused, and nothing is sent to Jira | Integration |
| TE-07 | The connection lacks the new scopes, or Jira refuses the edit | The facilitator is told the owner must connect Jira again, or sees Jira's message; the room's ticket is unchanged | Integration |
| TE-08 | A facilitator edits in the browser | The dialog offers Jira's priorities and the Markdown; a lossy description asks before saving; the card shows the new text and priority | E2E |
| TE-09 | A demo room edits a ticket | Its sample ticket changes; the comment stays in memory; nothing is sent anywhere | Unit |
| TE-11 | The Edit tickets in Jira setting | Off for a new room and for a room stored before it existed; the owner turns it on and off; a co-owner's save that changes it is refused, one that leaves it as it is goes through; a demo room starts with it on | Integration |
| TE-12 | Editing while the setting is off | Edit commands are refused and nothing is sent to Jira; facilitator snapshots carry no edit; turning it on reaches the live room at once | Integration |
| TE-13 | The setting in the browser | The owner turns it on in Room settings and Edit in Jira and Comment in Jira appear under the ticket's description; a co-owner sees the switch disabled; with it off neither shows | E2E |
| TE-14 | A facilitator comments from Comment in Jira | The dialog has only a comment box and refuses an empty one; saving adds the comment and leaves the description, even one Markdown cannot hold, and the priority as they were; Edit in Jira has no comment box; players see neither button | E2E |
| TE-10 | Edit a real ticket | Jira shows the new description, priority and comment, by the connected account; a description with a table warns before saving | Sandbox |

## Auth, rooms and delegates

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| AR-01 | Owner signs in with Google | A signed session cookie is set; the owner can create rooms | Integration |
| AR-02 | Owner signs in with GitHub | A signed session cookie is set; the owner can create rooms | Integration |
| AR-03 | Sign in with the real Google and GitHub accounts | Both complete end to end | Manual |
| AR-04 | Account not on the allowlist signs in | It cannot create rooms | Integration |
| AR-05 | Request with a tampered session cookie | Treated as signed out | Integration |
| AR-06 | Owner creates the room "team-a" | The room opens at `/r/team-a` | Integration |
| AR-07 | A second room is named "team-a" | Rejected as taken | Integration |
| AR-08 | Owner creates a second room under another name | Both rooms run independently | Integration |
| AR-09 | Owner lists a delegate by Google email | That account gets the session controls, in that room only | Integration |
| AR-10 | Owner lists a delegate by GitHub username | That account gets the session controls, in that room only | Integration |
| AR-11 | Delegate tries to change the scale, edit delegates or delete the room | Rejected | Integration |
| AR-12 | Outsider sets a display name equal to a delegate's | Gets no controls | Integration |
| AR-13 | Owner removes a delegate | That account loses the controls | Integration |
| AR-20 | Owner adds a delegate entry longer than an email address (254 characters) or a GitHub login can be, including one crafted to be slow to check | Refused (422) at once | Integration |
| AR-14 | Player opens the room link | Joins after typing a name, with no sign-in | E2E |
| AR-15 | Player returns later in the same browser | Joins without the name prompt | E2E |
| AR-16 | Player's connection drops and comes back | The player gets the same seat back | E2E |
| AR-17 | A second player takes a name already at the table, in any case or spacing | Refused with `name_taken`, whether the holder is seated, watching or away; the same player reconnecting or changing case keeps their seat; the name is free once its seat goes; check-in after a reset refuses it too | Unit |
| AR-18 | A taken name arrives over the socket, as a join or from a returning browser's cookie | The browser gets a `name_taken` error and stays unseated; the table is unchanged | Integration |
| AR-19 | A player types a name already at the table | The name form says who holds it and keeps the name; another name joins, and is remembered | E2E |

### Home page

| ID | Scenario | Expected | Level |
| --- | --- | --- | --- |
| HP-01 | Open the home page signed out | A green hero with the headline, Try a demo and Watch the video; Run a session with the sign-in buttons; the four steps of a session | E2E |
| HP-02 | Open the home page signed in, with a room | "Welcome back" with the first name; each room is a card with its role; Settings opens the settings, the rest of the card opens the room; Create a room is a card in the same grid | E2E |
| HP-03 | Open the home page at phone width, signed out and signed in | No sideways scrolling | E2E |

### Co-owners and handing a room over

| ID | Scenario | Expected | Level |
| --- | --- | --- | --- |
| CO-01 | Owner makes a delegate a co-owner | That account reads and changes the settings, delegates and their roles, and renames the room; a facilitator delegate still cannot | Integration |
| CO-02 | Co-owner connects Jira, chooses a board and previews the queue | Allowed; the settings say who connected Jira, with the reconnect note for anyone else | Integration |
| CO-03 | Co-owner tries to delete the room or offer it to someone | Rejected; the room is unchanged | Integration |
| CO-04 | Owner changes a delegate's role while they are in the room | Their access in the room changes at once; they keep the session controls either way | Integration |
| CO-05 | A delegate role that is not Facilitator or Co-owner | Rejected; an entry without a role is a facilitator | Integration |
| CO-06 | A file from before co-owners is opened | Its delegates are facilitators, and a connected room shows the owner as who connected Jira | Unit |
| CO-07 | Owner makes a delegate a co-owner on the settings page | The co-owner gets Room settings in the room menu and the settings page without Delete room; the home page says Co-owner | E2E |
| OT-01 | Owner offers the room to a delegate | The offer shows on the settings page, beside the room on the delegate's home page and in their room; a new offer replaces it | Integration |
| OT-02 | The delegate accepts | They are the owner by account ID; the old owner is a co-owner; the offer is gone; a live room updates both at once; the Jira connection stays | Integration |
| OT-03 | The delegate declines, or the owner cancels | Nothing else changes; the offer is gone | Integration |
| OT-04 | The delegate accepts more than 7 days later | Refused; the offer no longer shows | Integration |
| OT-05 | Someone else tries to make, cancel, accept or decline an offer, an offer names a non-delegate, or the offered delegate is removed | Refused, or the offer is cancelled | Integration |
| OT-06 | Owner offers on the settings page; the delegate accepts on the home page | The new owner sees Delete room; the old owner sees the room as Co-owner | E2E |

### The menu behind your name

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| UM-01 | A player leaves the table, voted or sitting out | The seat and vote are gone, with no "removed" notice; joining again sits them at the table | Unit |
| UM-02 | A player sends `leave` over the socket | Every screen drops the seat | Integration |
| UM-03 | Forget the player (`DELETE /api/player`) | The cookie is cleared; the next name is a new player; other sites are refused | Integration |
| UM-04 | Owner opens the menu | Your rooms, Room settings, Log out; each link goes where it says; Escape closes it | E2E |
| UM-05 | Someone signed in who is not the owner logs out from the menu | The menu offers Your rooms and Log out; they leave the table, are signed out and land on the home page | E2E |
| UM-06 | Player logs out from the menu | The menu offers Log out alone; they leave the table and the name form shows, empty, even after a reload | E2E |
| UM-07 | A player who is not signed in clicks the room name in the header | The home page opens, with the sign-in buttons | E2E |
| UM-09 | A seated player renames themselves by `POST /api/rooms/<slug>/rename`, before and after voting, as a player and as a facilitator | Every screen shows the new name on the same seat, with the vote, role and place kept; the player cookie carries the new name and the same ID; a name another seat holds, in any case or spacing, is refused (409) and nothing changes; a bad name is refused (422); no cookie (401) or no such room (404); other sites are refused | Integration |
| UM-10 | Rename a seat in the room engine | Only the seat's name changes; a taken name raises `name_taken`; a player with no seat is not an error | Unit |
| UM-11 | A facilitator chooses Change name in the menu | The form shows the current name; saving a new one shows it on the table and keeps their vote; a taken name shows why and keeps the form open | E2E |
| UM-08 | A player logs out while the room's connection is down, then `POST /api/rooms/<slug>/leave` with no cookie, for a room with no live session, and from another site | The seat leaves every screen anyway; the others do nothing (204), an unknown room is 404, another site is refused (403) | Integration, E2E |

## Demo rooms

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| DR-01 | Ask for a demo room with demo rooms off | Refused (404); the home page offers no demo | Integration |
| DR-02 | Ask for a demo room with them on | A new `demo-` room, not in SQLite; a visitor with no sign-in gets the session controls; four bots are seated | Integration |
| DR-03 | A round opens in a demo room | Each bot votes; before reveal the visitor learns only who voted | Integration |
| DR-04 | Confirm points in a demo room | The demo backlog takes the points and the counters move; the room's Jira is never called | Integration |
| DR-05 | Ask for one demo room more than `DEMO_MAX_ROOMS` (default 20) | Refused (503) with a message saying to come back later | Integration |
| DR-06 | A demo room has had no person connected for `DEMO_IDLE_SECONDS` (default 30 minutes) | It ends, its bots stop and its name is gone; bots alone never keep it alive | Unit |
| DR-07 | A facilitator removes a bot, then adds bots | The removed bot stays out; Add a bot seats a new one, up to eight in all | Integration |
| DR-08 | Reset a demo room | The bots check in and are seated again | Integration |
| DR-09 | Bot votes on many tickets | Every vote is a card on the scale, near the ticket's size: within two cards of it, or "?" | Unit |
| DR-10 | A stored room named `demo-…` | Refused when creating or renaming | Integration |
| DR-11 | Try a demo in the browser | The home page's Try a demo opens a demo room that says it is a demo; the bots vote and the visitor can reveal and confirm | E2E |
| DR-12 | `DEMO_MAX_ROOMS` and `DEMO_IDLE_SECONDS` set, unset, or not a whole number of at least 1 | Read as given; 20 and 1800 when unset; refused at start-up, naming the variable, otherwise | Unit |
| DR-13 | Try a demo when every demo room is taken | The home page shows the server's come-back-later message beside a coffee cup, as a status note, not an error; the page stays put and Try a demo can be pressed again | E2E |
| DR-14 | A visitor is in a demo room, with `DEMO_IDLE_SECONDS` at its default or set | The room's state carries the idle time, and the demo banner gives it ("ends after 45 minutes with nobody here" for 2700) | Integration, E2E |
| DR-15 | A visitor joins a demo room for the first time, and again later | No once-only tour offer; the demo banner's Take the tour starts the facilitator's tour each time | E2E |
| DR-16 | Choose Watch the video on the home page | A player opens over the page with `/tour.mp4` and its controls; Close and Escape close it and stop the video | E2E |
| DR-18 | Anyone opens a demo room's settings and saves the scale, countdown, sound, auto-reveal and queue filter | No sign-in needed; the settings show the pretend Jira site and board and one read-only sample delegate; the changes reach the live room; the short name and delegates cannot be changed, and other sites' requests are refused | Integration |
| DR-19 | The demo backlog with each queue filter choice | The default gives the same queue and counters as before; sub-tasks, tickets in progress and resolved tickets each add theirs; the epic never enters; simple JQL narrows it, and JQL the demo cannot read is refused with a message | Unit |
| DR-20 | Preview the queue in a demo room's settings | The count and tickets the filter in the form would give, without saving it | Integration |
| DR-21 | Set up a demo room in the browser | Set up this room opens its settings; a T-shirt scale saved there shows in the room's hand; the preview reflects the filter; Reload backlog applies a saved filter | E2E |
| DR-22 | A demo room includes sub-tasks | SHOP-136 gives way to its two sample sub-tasks, in its place and in its order; each names SHOP-136 as its parent | Unit |
| DR-17 | `TOUR_VIDEO` unset, on, off or not a switch; the home page with demo rooms off, and with the video off | On unless 0, false or no; anything else refused at start-up, naming it; `/api/me` says which; with demo rooms off the button has its own section; with the video off there is no button | Unit, Integration, E2E |

## Mini mode

The always-on-top window is checked by hand. Its content is automated through the popup fallback, which renders the same view.

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| MM-01 | Open mini mode in Chrome, Edge and Firefox | A small window opens and stays above other windows | Manual |
| MM-02 | Look at the mini view | Shows the ticket key, countdown, card row and voted count | E2E |
| MM-03 | Vote from the mini view | The vote registers and the main tab shows the same card | E2E |
| MM-04 | Facilitator moves to the next ticket | The mini view updates | E2E |
| MM-05 | Open mini mode in Safari | A normal small popup opens with the same view | Manual |
| MM-06 | Countdown ends with sound on and the mini window open | The chime plays | Manual |
| MM-07 | Close the main tab | The mini window closes | Manual |

## Phones

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| PH-01 | A player opens a room in a 440 × 956 window | The header is one row; the ticket title, the table and every card of the hand are in view without scrolling, and the hand stays put when the page scrolls | E2E |
| PH-02 | A facilitator on a phone votes, reveals and confirms | Reveal cards and, after reveal, the final points and Confirm are in the dock, in view without scrolling; Jira gets the points | E2E |
| PH-03 | A facilitator on a phone opens the more-controls sheet | It holds the countdown, Skip and the other controls, and Session summary; Close and Escape close it | E2E |
| PH-04 | Open the menu on a phone | It shows the session and backlog counters, Mute when the room has sound, and Theme | E2E |
| PH-05 | The same room in a 1280 px window | No dock and no sheet: the counters and Mini mode are in the header and the facilitator panel sits beside the table, as before | E2E |
| PH-07 | Every screen at common phone sizes, from 360 × 800 to 430 × 932: home signed out and in, the join form, settings, the room voting and revealed for a player and a facilitator, the more-controls sheet, Remote view | Nothing scrolls sideways and no control runs off the side (a row meant to scroll sideways may); the hand, the ticket title, Reveal cards, every final points card, Confirm and Remote view's cards are fully in view | E2E |
| PH-06 | Use the phone layout on a real iPhone and Android phone | Taps land, the dock clears the home bar, nothing scrolls sideways | Manual |

## Remote view

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| RV-01 | A player on a phone turns on Remote view and votes | Large cards; the vote counts at the table; after a reload Remote view is still on; Full room switches back | E2E |
| RV-02 | The facilitator reveals while a player is in Remote view | The player sees their card, the most-chosen card, the average and the median | E2E |
| RV-03 | A facilitator opens the menu on a phone | No Remote view item | E2E |

## Dark mode

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| TH-01 | Open the home page and a room with the device in dark mode, and again in light mode, with no theme chosen | The page follows the device: dark tokens in dark mode, light ones in light mode | E2E |
| TH-02 | Choose Dark, then Light, then System from the room menu and from the footer | The page changes at once; the choice survives a reload; System follows the device again | E2E |
| TH-03 | Every text token on every background token it is used on, in both palettes | Contrast is at least 4.5:1 | Unit |
| TH-04 | Look over every screen in dark mode | Nothing is left light, unreadable or invisible | Manual |

## Tour

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| TR-01 | Someone opens a room for the first time and answers No thanks | The offer shows once under the header; after No thanks and a reload it does not come back | E2E |
| TR-02 | A player takes the tour from the offer | Steps for the ticket, the table, their cards, the reveal and the menu, each outlining its part; Back and Next move between them; Done ends it and the offer is gone for good | E2E |
| TR-03 | A facilitator starts the tour from the menu | Their tour adds Reveal cards, the final points and Confirm, the countdown, and Up next with the session summary | E2E |
| TR-04 | A facilitator on a phone takes the tour | The steps outline the dock and the **⋯** button, and each outlined part is on screen | E2E |
| TR-05 | Press Escape during the tour, then choose Tour in the footer | Escape ends the tour and focus goes back; Tour starts it again at step 1 | E2E |
| TR-06 | The owner opens the settings page for the first time and takes its tour | The offer shows; the steps cover the room link, Jira, the queue filter, the scale, countdown and sound, and delegates | E2E |
| TR-08 | A player finishes the room tour and chooses Show me more | The tour carries on, numbered on: the counters, Copy link, Mini mode, who has voted, and reading the reveal, each outlining its part; Done ends it | E2E |
| TR-09 | The owner, as facilitator, chooses Show me more | Their second part adds Restart, Skip and Rewind; Reset room and Reload backlog; removing a player; Auto-reveal and Sound; the session summary; and Room settings, each outlining its part | E2E |
| TR-10 | The owner opens a new room's settings page and takes its tour | It starts with the setup checklist, then the six sections; the Delegates step covers Make owner… | E2E |
| GS-01 | The owner sets up a new room from its settings page | The checklist shows Connect Jira, Choose the board, Preview the queue, Add a delegate (optional) and Share the room link; each ticks as it is done, and once Jira and the board are saved it says the room is ready | E2E |
| GS-02 | Open the settings of a room that already has Jira and a board | No checklist | E2E |
| TR-11 | The tour offer is left unanswered | Still offered six days after it was first shown; past a week it is gone for good and Tour still starts the tour; the settings page's offer does the same; a demo room, which hides the note, starts no week | E2E |
| TR-07 | Take each tour with a screen reader, in dark mode and with reduced motion | Captions are read, nothing animates, the outline and caption are clear in both themes | Manual |

## Guide pictures

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| GP-01 | Every picture the user and admin guides show | Exists in `docs/images/` and has alt text | Unit |
| GP-02 | Every picture in `docs/images/` | Is shown by a guide and made by `scripts/guide_pictures.py` | Unit |
| GP-03 | Request `/tour.mp4`, whole and as a byte range | `video/mp4` with a cache time; a range gets 206 with only those bytes; 404 when the build has no video | Integration |

## Documentation and CI

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| DC-01 | Every link in a Markdown file in git | Leads to a file in the repository, and to a heading there when it names one; web links are not followed | Unit |
| DC-02 | Build the project page with `scripts/build_site.sh` | It builds, and every local file and section the page refers to is in the build | Unit |
| DC-03 | `scripts/ci_changes.sh` on a pull request or push | Documentation only (`docs/`, Markdown, the project page, `.claude/`, `LICENSE`) gives `code=false`; anything else, a manual run, no earlier commit or a failed comparison gives `code=true` | Unit |

## Privacy link

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| PV-01 | `PRIVACY_URL` unset, blank, an `https://` or `http://` address, or not a full web address | No link when unset or blank; the address as typed; anything else (`javascript:`, no scheme, a path, another scheme, no host, spaces) refused at start-up, naming it | Unit |
| PV-02 | Ask `/api/me` with and without `PRIVACY_URL` | It reports the address as `privacy_url`, or `null` | Integration |
| PV-03 | Open the home page, a room and its settings, with and without `PRIVACY_URL` | With it, the footer of each links Privacy to that address in a new tab; without it, no Privacy link | E2E |

## HTTPS

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| HS-01 | Open the app over plain HTTP | Redirected to HTTPS | Integration |
| HS-02 | Load a page over HTTPS | The response carries an HSTS header | Integration |
| HS-03 | Join a room over HTTPS | The room connects over a secure WebSocket | E2E |
| HS-04 | Inspect the session cookie and the player cookie | Both are marked Secure | Integration |
| HS-05 | Sign in with Google, GitHub and Atlassian | Each returns to an `https://` callback address | Integration |

## Packaging

| ID | Case | Expected | Level |
| --- | --- | --- | --- |
| PK-01 | Build the image from a clean checkout | The build succeeds and the container starts from environment variables alone | Integration |
| PK-02 | Open the app from the running container | The page loads and a WebSocket connects | E2E |
| PK-03 | Restart the container with the volume attached | Rooms, delegates and settings are still there; `/r/team-a` still opens | Integration |
| PK-04 | Restart during a live session | Votes and session counters are gone; points confirmed earlier are still in Jira | Integration |
| PK-05 | Inspect the SQLite file after a session | It holds no votes, results or session counters | Integration |
| PK-06 | Two rooms run sessions at once | Neither room sees the other's players or votes | Integration |
| VR-01 | Ask `/healthz` | It reports the version in `pyproject.toml` | Integration |
| VR-02 | Open any page | The footer shows that version, linking to its release notes | E2E |
| VR-03 | `scripts/release.sh` with a version that is not in `pyproject.toml`, off `main`, or with uncommitted changes | It refuses before tagging anything | Unit |
