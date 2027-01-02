# Mock of the Software Factory: a Project, from the board to Done

This mock shows the whole Software Factory for one person. Open `index.html` in a browser. The page is one file, needs nothing else and loads nothing from the network. Its look comes from the [Design System](../../design-system/), of which it holds a copy.

The two Projects, their repos and all numbers are invented. The page keeps everything in memory, so a reload begins again, at the page that the address names. The dark bar at the top is no part of Loom: it says what to try next, "Let time pass" lets the agents work on until something changes, and "Bad moments" shows what happens when something goes wrong.

## The way of one bug

| Do this | What it shows |
| --- | --- |
| On the board, drag "Two tenants can book the same hour" to In progress | Loom asks first. A window takes a text, files, the workflow and the Claude account, and only "Start" starts the work. |
| Press the card | The card gives way, and its details open at the right: the status, the way of the thread, and the time of the agent and of the person apart from each other. |
| Press "Open the thread", then "Let time pass" | At the top stands the way of the thread: what is used, what is estimated, and when it needs the person. Below it the thread stands in chapters, one for each phase of the workflow. A finished chapter closes itself. |
| Press "Open the handoff" | A fresh agent takes over at each phase. The page shows what it was given, and what it asked the agent before it. |
| Open "Needs you" | All open questions in one place. The one that stops the work comes first. |
| Pick an answer and send it | The status changes from "Blocked by you" to "Waits for you", and then to "Working". |
| Press "Let time pass" and open the review | With no comment there is "Approve". With a comment there are "Give feedback", which sends the thread back to its phase Fix, and "Approve with feedback", which keeps the comment for later. |
| Press one of them, then "Send 1 answer" | A review is an answer like the others, and goes out with them. Until then it can be changed. |
| Press "Merge" | The person presses it, and the card moves to Done. The last handoff goes to the Project: what to remember, and the way back. |

With another workflow than "bugfix", the thread begins and shows the phases of that workflow, but the mock does not tell its story further.

## The other screens

| Screen | What to try |
| --- | --- |
| Home | What needs the person, with the first thing open to answer. Below it the cards at work and the cards that come next, which are those of the board, and what happened since the last visit. |
| Board, table and timeline | Three shapes of the same items. A saved view, such as "Bugs", holds for all three. Change the filter or the fields, and "Save as a view" appears. |
| A new item | "New item" at the foot of Backlog and Ready. It becomes a draft, and work can start on it. |
| Fields | In the menu "Fields": show other fields, add one of your own, and turn on the items of the type Debt. |
| Timeline | What the agents did and what they estimate, when the person is needed, and which thread waits for which. The signs are those of the way of a thread. A milestone has a range of two days, and none while one of its threads is paused. |
| Charts | Off at first. A switch in the settings adds them as a page, beside the others. |
| Editor | From the list: the default branch of each repo. From the head of a thread: the files of its agent, live. |
| A thread | At the right, in a window wider than 1240 px: its Claude account, which can be changed, and its documents, which open. Under the questions: what the agent decided itself, and "Change it". |
| Drop, in the menu of a thread | The card goes back to the backlog, and "Start again" begins with a fresh thread. When another thread waited for this one, it asks you what to do: try it with "Swap a booking with a neighbour". |
| Ask a question | The agent only reads and answers. One press makes a thread of it. |
| Settings | The five parts of a Project, which can also be filled later, and the limits of the agents. Five rules have no switch. |
| Name of the Project, at the upper left | The other Project, and "New Project" with its five steps. Only the name is needed. |
| Inbox | The threads of all Projects on the left, and the opened one on the right. One button below the list sends all answers. Threads that stand still with nothing to answer stand below the others, and the number does not count them. |
| "You", at the lower left | The four themes, each in light and dark. And a setting that holds in every Project: a review can go out at once, and not with the other answers. |

## Three bad moments

Under "Bad moments" in the dark bar. Each happens to the thread "Send a reminder one hour before".

| Moment | What Loom does |
| --- | --- |
| An account is nearly used up | It asks once at 90% of the limit, while the agents work on. The answer holds for every thread that uses the account, when its Project has the other account too. Without an answer, all of them stand still at the limit. |
| The sandbox of an agent stops | A fresh agent goes on after the last saved step. The handoff shows which fields were empty and where the fresh agent found the answers. |
| An agent goes silent | Loom asks it once. When it does not answer, the thread waits for the person, in the Inbox too. |

## The status of a thread

A strong fill means that the work stands still. An outline means that it goes on, but waits for something. A pale fill means that nothing is needed, also when the person paused the thread. Orange is always the person, red is an error, and everything else has the quiet colours of the page. A sign and words say the same. On a card the status is a strip along the lower edge, and everywhere else a badge with round ends. The two Projects together have a card for every status.

## Addresses

The part after `#` names the screen, so the back button works: `#home`, `#board`, `#table`, `#timeline`, `#charts`, `#editor`, `#settings`, `#inbox`, `#new/1`, and for a thread `#thread/web-42` with `/waits`, `/handoff/1` or `/review` after it.

The thread `web-42` is that of the bug, and at first it has not begun. When the mock is opened or loaded again at an address inside it, it begins at the moment when that page is there: with the two questions open, or with the change ready for the review. So the page of the mocks can lead to each area.

Every part of a screen that a description needs has a name in the attribute `data-ui`, such as `card`, `strip` or `waits-bar`. Entries of a list have a `data-id` as well.

## What the mock does not show

- The Inbox and the cards as they are designed since 2027-01-02, with the mode "For you", the field for a note, "Ask back" and "Skip". The [mock of the Inbox](../inbox/) shows them. The Inbox here is the one from before.
- Several people. The design is for one person.
- Large work in several parts. At first it is several threads with lines between them.
- A screen for artifacts. Documents show in their thread.
- The moment when the person approves a plan. The threads that are past it say so, and the plan opens from the thread.
- What the switches under "An agent asks before" change. They can be pressed, and the agents of the mock ask all the same.
- How a draft becomes an issue on GitHub.
- A phone in full. The Inbox, "Needs you", the review and the bar at the lower edge that leads to the pages are made for one. The other screens fit on it, but nobody has designed how they are used there. The documents of a thread cannot be opened on it.
