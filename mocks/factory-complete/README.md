# Mock of the Software Factory: a Project, from the board to Done

This mock shows the whole Software Factory for one person. Open `index.html` in a browser. The page is one file, needs nothing else and loads nothing from the network.

The two Projects, their repos and all numbers are invented. The page keeps everything in memory, so a reload begins again. The dark bar at the top is no part of Loom: it says what to try next, "Let time pass" lets the agents work on until something changes, and "Bad moments" shows what happens when something goes wrong.

## The way of one bug

| Do this | What it shows |
| --- | --- |
| On the board, drag "Two tenants can book the same hour" to In progress | Loom asks first. A window takes a text, files, the workflow and the Claude account, and only "Start" starts the work. |
| Press the card | A panel shows the phase, the status, and the hours of the agent and of the person apart from each other. |
| Press "Open the thread", then "Let time pass" | The thread stands in chapters, one for each phase of the workflow. A finished chapter closes itself. |
| Press "Open the handoff" | A fresh agent takes over at each phase. The page shows what it was given, and what it asked the agent before it. |
| Open "Waits for you" | All open questions in one place. The one that stops the work comes first. |
| Pick an answer and send it | The status changes from "Blocked by you" to "Need you", and then to "Working". |
| Press "Let time pass" and open the review | With no comment there is "Approve". With a comment there are "Give feedback", which sends the thread back to its phase Fix, and "Approve with feedback", which keeps the comment for later. |
| Press one of them, then "Send 1 answer" | A review is an answer like the others, and goes out with them. Until then it can be changed. |
| Press "Merge" | The person presses it, and the card moves to Done. The last handoff goes to the Project: what to remember, and the way back. |

With another workflow than "bugfix", the thread begins and shows the phases of that workflow, but the mock does not tell its story further.

## The other screens

| Screen | What to try |
| --- | --- |
| Home | What changed, what waits, what stands still with nothing to answer, what runs and what comes next. Each line leads to its thread or its card. |
| Board, table and timeline | Three shapes of the same items. A saved view, such as "Bugs", holds for all three. Change the filter or the fields, and "Save as a view" appears. |
| A new item | "New item" at the foot of Backlog and Ready. It becomes a draft, and work can start on it. |
| Fields | In the menu "Fields": show other fields, add one of your own, and turn on the items of the type Debt. |
| Timeline | What the agents did and what they estimate, when the person is needed, and which thread waits for which. A milestone has a range of two days, and none while one of its threads is paused. |
| Charts | Off at first. A switch in the settings brings them into the list at the left. |
| Editor | From the list: the default branch of each repo. From the head of a thread: the files of its agent, live. |
| A thread | At the right: its Claude account, which can be changed, and its documents, which open. Under the questions: what the agent decided itself, and "Change it". |
| Drop, in the menu of a thread | The card goes back to the backlog, and "Start again" begins with a fresh thread. When another thread waited for this one, it asks you what to do: try it with "Swap a booking with a neighbour". |
| Ask a question | The agent only reads and answers. One press makes a thread of it. |
| Settings | The five parts of a Project, which can also be filled later, and the limits of the agents. Five rules have no switch. |
| Name of the Project, at the top | The other Project, and "New Project" with its five steps. Only the name is needed. |
| Inbox | Everything that waits, from all Projects, with one button that sends all answers. Below it: threads that stand still with nothing to answer. The number does not count them. |
| The round button at the top right | A setting of the person that holds in every Project: a review can go out at once, and not with the other answers. |

## Three bad moments

Under "Bad moments" in the dark bar. Each happens to the thread "Send a reminder one hour before".

| Moment | What Loom does |
| --- | --- |
| An account is nearly used up | It asks once at 90% of the limit, while the agents work on. The answer holds for every thread that uses the account, when its Project has the other account too. Without an answer, all of them stand still at the limit. |
| The sandbox of an agent stops | A fresh agent goes on after the last saved step. The handoff shows which fields were empty and where the fresh agent found the answers. |
| An agent goes silent | Loom asks it once. When it does not answer, the thread waits for the person, in the Inbox too. |

## The status of a thread

Light teal means that the agent works. An outline means that the work goes on, but waits for something. A filled strip means that it stands still. The colour says who must act: brown is the person, grey is another agent or something outside, red is an error. The two Projects together have a card for every status.

## Addresses

The part after `#` names the screen, so the back button works: `#home`, `#board`, `#table`, `#timeline`, `#charts`, `#editor`, `#settings`, `#inbox`, `#new/1`, and for a thread `#thread/web-42` with `/waits`, `/handoff/1` or `/review` after it.

Every part of a screen that a description needs has a name in the attribute `data-ui`, such as `card`, `strip` or `waits-bar`. Entries of a list have a `data-id` as well.

## What the mock does not show

- How it will look in the end. Colours, icons and more get a design of their own, and with it the Inbox gets two panes and Home a new form. What is decided about them stands in the [design](../../docs/software-factory.md#what-waits-for-the-person).
- Several people. The design is for one person.
- Large work in several parts. At first it is several threads with lines between them.
- A screen for artifacts. Documents show in their thread.
- The moment when the person approves a plan. The threads that are past it say so, and the plan opens from the thread.
- What the switches under "An agent asks before" change. They can be pressed, and the agents of the mock ask all the same.
- How a draft becomes an issue on GitHub.
- A phone, except for the Inbox and "Waits for you", with the review that opens from there. The documents of a thread cannot be opened on it.
