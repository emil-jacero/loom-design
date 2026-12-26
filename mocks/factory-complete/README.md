# Mock of the Software Factory: a Project, from the board to Done

This mock shows how one person works in a Project of the Software Factory. Open `index.html` in a browser. The page is one file, needs nothing else and loads nothing from the network.

The Project, its repos and all numbers are invented. The page keeps everything in memory, so a reload begins again. The dark bar at the top is no part of Loom: it says what to try next, and "Let time pass" lets the agents work on until something changes.

## The way of one bug

| Do this | What it shows |
| --- | --- |
| Drag "Two tenants can book the same hour" to In progress | Loom asks first. A box takes a text, files and the workflow, and only "Start" starts the work. |
| Press the card | A panel shows the phase, the status, and the hours of the agent and of the person apart from each other. |
| Press "Open the thread", then "Let time pass" | The thread stands in chapters, one for each phase of the workflow. A finished chapter closes itself. |
| Press "Open the handoff" | A fresh agent takes over at each phase. The page shows what it was given, and what it asked the agent before it. |
| Open "Waits for you" | All open questions in one place. The one that stops the work comes first. |
| Pick an answer and send it | The status changes from blocked to soft-blocked, and then to working. |
| Press "Let time pass" and open the review | With no comment there is "Approve". With a comment there is "Send feedback", and the thread goes back to its phase Fix. |
| Press "Merge" | The person presses it, never an agent. The card moves to Done. |

## Addresses

The part after `#` names the screen, so the back button works: `#board`, `#thread/web-42`, `#thread/web-42/waits`, `#thread/web-42/handoff/1` and `#thread/web-42/review`.

Every part of a screen that a description needs has a name in the attribute `data-ui`, such as `card`, `strip` or `waits-bar`. Entries of a list have a `data-id` as well.

## On a phone

"Waits for you" and the review are made to work on a phone. The board is not.
