# Mock of the Software Factory: the Inbox, a thread and a review

This mock is older. The design is shown by [the complete mock](../factory-complete/README.md).

A first screen for the ideas in [the Software Factory document](../../docs/software-factory.md). It follows the earlier design of the Loom Inbox, and it uses Idea to Code as its workflow. Open `index.html` in a browser. The page is one file and needs nothing else.

All data and numbers are invented, and nothing in the mock is decided. The page keeps everything in memory, so a reload brings back the first state.

## What to try

| Try | What it shows |
| --- | --- |
| Look at the two groups of "Needs you" | One row is one thread. The first group is blocked because of you. The second is not blocked yet, but will be. |
| Press "Checklist" in the strip of a thread | Phase, then stage, then step. The harness ticks the list, and the rows that the agent wrote carry a mark. |
| Pick "Virus scan of every upload" and open its checklist | One thread follows four changes in four repos. One of them stands still. |
| Pick an answer, then press "Send answer" | A person picks first and then sends. The answers of one thread go to the agent together. |
| Answer everything | A finished item moves to "Done". With nothing left, the list is empty and calm. |
| Open "Done" and press a row | A finished item can be seen again. |
| Open "For you" and press a row, then "Mark as unread" | Notices and reports are unread or read. They block nothing. |
| Press "Open the guided review", select some text and comment | The review is built for one profile. With no comment there is only "Approve". A comment brings "Send feedback" and "Approve with feedback". |
| Press "Open the whole thread", then "Show what the model wrote" | Every message and artifact of a thread, and how few words the model writes for each. |
| Use "Mock only, see it as" at the top | The Inbox and the review of another person, with another profile. |

Words in the address set a view: `?pick=t3`, `?tab=foryou`, `?checklist`, `?done`, `?clean`, `?as=idris`, `?wrote`, `?commented`, and `#thread` or `#review` at the end.

## What the mock does not show

- The kinds of gates, and who sets them. This is open.
- Whether a change is a branch of its thread. This is open.
- How each person of a project chooses what to take part in.
- Sign-in, the Board, and the other parts of the screen.
