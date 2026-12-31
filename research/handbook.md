# Where the reasons of a world stand

This is a research note, not a design. The design that rests on it is [the Handbook](../docs/handbook.md).

Loom gets a system that tells agents and people how the world is that they work in. It has two parts. The **Map** holds what outside systems can be asked: what runs, how it is linked, how it is set. The **Handbook** holds what only a person can say: why it is so, what must never be done, how something is done safely. A **world** is everything that belongs together and is closed to others, such as the network of one home or the systems of one customer.

This note answers four questions about the Handbook:

1. Where do such sentences stand today, and what goes wrong there?
2. Which of them belong to the Handbook, and which to its neighbours in Loom?
3. Why text in git, and not a store of its own?
4. Can a program see that a text and the Map differ?

## The short answer

- **Today they stand in many places, and no agent reads all of them.** They are in README files, in comments beside a setting, in the plans of finished work and in the private notes of one agent.
- **The line is who knows it, and not how fast it changes.** What a system can be asked is in the Map. What only a person can say is in the Handbook, when it is about the world and not about the code of one repo.
- **Git, because the reason then changes together with the thing.** It also gives an approval, a history and a text that can be read when nothing of Loom runs.
- **A program can see a difference when the text carries a condition for it. A model is not steady enough.** The owner decided on 2026-12-31 that Loom does not compare at all. The Map and the texts stand beside each other, and the reader decides.
- **Age says little about whether a text is true.** Being used says more.

## Where such sentences stand today

Sentences about infrastructure can stand in five kinds of places. Each has a weakness of its own. This is my own observation, and no study:

| Place | What goes wrong there |
| --- | --- |
| README files and guides for agents | A sentence mixes what is there, why, and what to do. The first part grows old, and takes the other two with it. |
| Comments beside a setting | Who opens the file sees them. Who comes from elsewhere, or works by hand, does not. |
| Plans and records of finished work | A rule that was made there is forgotten when the work is closed. |
| The notes of one agent | Claude Code, for example, keeps [such notes](https://code.claude.com/docs/en/memory#storage-location) in a folder on one computer, for one project. Nobody approves them, and no other agent reads them. |
| Files outside of git | They have no history. |

Two more weaknesses belong to no single place:

- **A reason outlives its fact.** A sentence rests on how something was on the day it was written. That changes, and the sentence stays.
- **A hard rule has no home.** When a rule is about a whole group of things, no single repo is the right place for it.

## Five kinds of sentences

Rules, reasons and procedures were expected. A fourth kind came up when sentences were sorted: a **trap**, something that surprised somebody once and that no system tells. The fifth came from the Map: a **name**. When a thing is made anew in another place, every system gives it a new id. Only a person can say that it is still the same thing.

## The line to the neighbours

Loom has other places for knowledge already, some of them only proposed.

| Neighbour | What it is for | How a sentence of the Handbook differs |
| --- | --- | --- |
| Documents about code: standards, tests, how files are written | Whoever changes the repo | It is about what runs, and matters to people who never open the repo |
| Decision records | Why something was chosen on a day. Michael Nygard, who [proposed them](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions), writes: "If a decision is reversed, we will keep the old one around, but mark it as superseded." | It says what holds now. It can point to the record |
| Lessons | What feedback on the results of one workflow taught. Only that workflow reads them | It holds for everybody who works in the world |
| Library ([data design of the engine](https://github.com/emil-jacero/loom-engine/blob/HEAD/docs/data.md), proposed) | What others wrote: documentation of software, research | It is true only in this world |
| Hearsay (same document, not decided) | Decisions gathered from chats and meetings | It was written down on purpose and approved. Hearsay could propose texts, and is no second home |
| Notes of an agent, plans of finished work | One agent, one piece of work | Everybody reads it |
| Programs that carry out a procedure: a task, a script, a workflow | Doing it | It says when to do it, and what to look out for |

## Why text in git

- **Close to the thing.** Nygard's proposal keeps the records "in the project repository", in a light text format. The reason: "Large documents are never kept up to date. Small, modular documents have at least a chance at being updated." So a text of the Handbook is small, and stands in the repo that makes the thing.
- **An approval that exists already.** To write documentation "with the same tools as code" is [an old practice](https://www.writethedocs.org/guide/docs-as-code/): version control, plain text, reviews. GitHub can [ask a certain person](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) for the review of certain files, and hold back a merge until they approve.
- **It can be read without Loom.** A text about how to bring everything back must not stand only in a system that is down.
- **The engine came to the same answer.** Its data design proposes git as the source of truth for design.

What speaks against it: the texts are spread over many repos, so something has to gather them. And a repo that nobody looks after can hold old texts.

## What keeps a text true

- **Age is a weak sign.** A [check of 217 entries](https://devops-daily.com/posts/service-catalog-drift) in service catalogues, on 2026-10-22, found that GitHub contradicted 9.7% of them. The authors "expected a clear slope" with age "and did not find one": 8.0% for files changed in the last year, 11.4% for older ones, p = 0.49. That is a small sample of public repos, and it is about catalogues and not about procedures.
- **Procedures grow old with what they describe.** Google's [workbook on reliability](https://sre.google/workbook/on-call/) says: "Details in playbooks go out of date at the same rate as production environment changes." Some there keep them general "so they change slowly".
- **So the best sign is use.** Whoever has just followed a procedure knows whether it was right. That is my conclusion from the two points above. No measurement of it was found.

## Can a program see a difference?

A small trial held 14 texts against collected data, in three ways. For three of the texts the right answer was "they differ".

| Way | The three that differ | False alarms | The same each time |
| --- | --- | --- | --- |
| Does each thing that is named exist? | 1 of 3 | 0 | yes |
| A condition written into the text, for a program | 3 of 3 | 1, from a field that the source had not reported | yes |
| A small model that reads text and data, asked 3 times | 9 of 9 answers | 2 texts | no, 2 of 14 texts changed their verdict |
| A larger model, asked 3 times | 7 of 9 answers | 2 texts | no, 5 of 14 texts changed their verdict |

**How far this carries:** not far. The sample is small. The same agent wrote the conditions, knew the data and judged the result, and for one of the false alarms the text itself may be wrong. It shows what is possible, not how often it works.

- 10 of the 14 texts could carry a condition. An act ("never do this") and a procedure could not.
- A model's mark would come and go with no change in the world.
- "The source did not report it" and "it is empty" have to be two different values.

**What the design takes from it.** Loom does only what the first row does. It tells when a text has lost its place, because a thing is gone, because its short name finds nothing, or because its pattern uses a word that the Map does not know. It never says that a text and the Map differ. The owner's reason is that the system presents and the reader decides. The condition stays a way that can be added later, because it adds a line to a text and changes nothing else.
