# Loom roadmap

This document says in what order Loom is built, as a whole: its stages, and what each stage brings to each part of Loom. The roadmap of one part says more. Today only the engine has one, in [`loom-engine`](https://github.com/emil-jacero/loom-engine/blob/HEAD/docs/roadmap.md).

The site makes its Roadmap page from this document and from the roadmap of the engine. The build reads the headings, and the points that start with a word in bold and a colon. Keep their form. A number in such a point is the number of a milestone in the roadmap of the engine.

## Today

The engine and the Integration Platform are being built, for one person.

Part two, the platform, has begun beside part one: another program can call the engine, and a first version of the Integration Platform runs.

Beside the building, the design goes on. The Software Factory is designed at a high level and has a complete mock. A Design System gives every product of Loom one look, and this mock is the first to wear it. Awareness, which tells agents and people what is there in the infrastructure that they work on, is designed at a high level too.

## The stages

Loom is built in twelve milestones, in two parts. A third part has no milestone yet. A milestone shows one thing, and it is closed when that thing is shown.

### Part one: Loom for one person

- **Milestones:** 1, 2, 3, 4, 5, 6, 7, 8, 9

The engine runs on one machine, for one person and one project. No milestone of this part builds anything for a team.

### Part two: The platform

- **Milestones:** 10, 11, 12

First a program can drive the engine. Then Loom does routine work on its own and shows the results, for one person. Then several people work in one project. This part was to wait until part one is complete enough and works. On 2026-12-23 the owner decided to build both parts side by side, all but milestone 12.

### Part three: The Software Factory

The Software Factory itself: an idea becomes merged code, with agents that do the work and people who decide. It has a store of its own and is not built on the engine. It has no milestone yet.

### After that

Work that waits until the twelve milestones are closed.

## The parts

### Engine

Runs a workflow and keeps its record.

- **State:** being built
- **Detailed roadmap:** 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
- **Milestones:** 1, 2, 3, 4, 5, 6, 7, 8, 10
- **Today:** Runs workflows on one machine, and another program can call it.
- **Part two:** The way in for other programs, in milestone 10. Later, each run is shut in a sandbox of its own, so several people can share a project.
- **After that:** Other tools that can run a step.

The engine runs a workflow, keeps a record of the run, and waits when a person has to answer.

### Lab

Tests a change to a workflow before it is released.

- **State:** by hand
- **Milestones:** 9
- **Today:** Experiments that were run by hand.
- **After that:** A Lab that works across projects.

So far, experiments have been run by hand, in the milestones 2 and 8. They test whether feedback makes the next run better. The Lab itself is built in milestone 9. The owner paused it on 2026-12-24, until the Integration Platform is done.

### Integration Platform

Starts workflows by itself and shows their results.

- **State:** being built
- **Milestones:** 11, 12
- **Today:** A first version runs, for one person.
- **After that:** A model router, chat, and view layouts that people design.

It has three parts. Automation starts a workflow on a timer or when something happens. The Pane is the screen that shows the results. The Platform service is the one program that is always on. The design is at a high level, and some questions are open.

What exists today:

- A first version, in the repo `loom-platform`, which is not public. Automations start runs at a set time, or for each new item of a feed, within a budget for the day. The Pane shows the results beside live data.
- The design documents: [artifacts](artifacts.md), [automation](automation.md), [the Pane](pane.md), [the Platform service](platform-service.md) and [a walk-through](walkthrough-advisories.md).
- [One mock](../mocks/pane-advisories/) of a Pane, with invented data.
- [Deep dives](../deep-dives.md): the open subjects, and the research notes that some of them have.

Milestone 11 follows this design: automations and the Pane, for one person. It is not closed yet. Milestone 12, teams, was written before this design, so it will change.

### Software Factory

Takes an idea to merged code, with agents that work and people who decide.

- **State:** being designed
- **Today:** A design at a high level and a complete mock. No code.
- **Part three:** The first version, for one person. So far the plan is that it comes after the Integration Platform, and learns from it.
- **After that:** Several people, other agents than Claude Code, and what happens to the software after the merge.

A person brings repos into a Project, starts work from a board, and follows it in threads. Each agent is Claude Code in a sandbox of its own, and a fresh one takes over at every phase. Loom keeps the record outside the agent, so nothing is lost when an agent stops. The Software Factory runs on Kubernetes. It has a store of its own, which inherits the artifact system of the engine and refines it.

What exists today:

- [The design](software-factory.md), in one document with diagrams.
- [The complete mock](../mocks/factory-complete/), with invented data and in the look of the [Design System](../design-system/). [An older mock](../mocks/factory-inbox/) of the Inbox, a thread and a review is kept until the guided review is designed anew.
- [Deep dives](../deep-dives.md). Most of the rest hangs on four of them: the store, the definition of a workflow, the sandbox of Claude Code, and secrets.

The first version is good enough when one real Project ran only in Loom for two weeks.

### Awareness

Tells agents and people what is there, and how to handle it.

- **State:** being designed
- **Today:** A design at a high level of both halves, the Map and the Handbook. No code.

It has two halves. The Map collects what is there now from the outside systems, with the age of each fact and with its past. The Handbook holds what only a person can say: short names, rules, reasons, procedures and traps. One question gets one answer from both. It has no milestone, and when it is built is not decided.

What exists today:

- The design documents: [Awareness](awareness.md), [the Map](map.md) and [the Handbook](handbook.md).
- [A walk-through](walkthrough-forge.md) that tests both halves with one case.
- Two research notes, on [the Map](../research/the-map.md) and on [the Handbook](../research/handbook.md): what a trial taught, and the sources.

### Messages

Brings what agents ask to a person, and the answer back.

- **State:** being designed
- **Today:** A design at a high level and a mock of the Inbox. No code.

Both products send into it: an agent in a thread of the Software Factory, and a run that stops at a gate. The person has one Inbox for all of Loom. It has no milestone, and when it is built is not decided.

What exists today:

- [The design](messages.md), in one document.
- [A mock of the Inbox](../mocks/inbox/), with invented data.
