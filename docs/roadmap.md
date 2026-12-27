# Loom roadmap

This document says in what order Loom is built, as a whole: its stages, and what each stage brings to each part of Loom. The roadmap of one part says more. Today only the engine has one, in [`loom-engine`](https://github.com/emil-jacero/loom-engine/blob/main/docs/roadmap.md).

The site makes its Roadmap page from this document and from the roadmap of the engine. The build reads the headings, and the points that start with a word in bold and a colon. Keep their form. A number in such a point is the number of a milestone in the roadmap of the engine.

## Today

The engine is being built, for one person.

Part two, the platform, starts when part one works.

Beside the building, the design goes on. The Integration Platform and the Software Factory are designed at a high level, and the Software Factory has a complete mock.

## The stages

Loom is built in twelve milestones, in two parts. A third part has no milestone yet. A milestone shows one thing, and it is closed when that thing is shown.

### Part one: Loom for one person

- **Milestones:** 1, 2, 3, 4, 5, 6, 7, 8, 9

The engine runs on one machine, for one person and one project. No milestone of this part builds anything for a team.

### Part two: The platform

- **Milestones:** 10, 11, 12

First a program can drive the engine. Then Loom does routine work on its own and shows the results, for one person. Then several people work in one project. This part starts only when the owner says that part one is complete enough and works.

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
- **Today:** Runs workflows on one machine.
- **Part two:** Another program can call the engine, in milestone 10. Later, each run is shut in a sandbox of its own, so several people can share a project.
- **After that:** Other tools that can run a step.

The engine runs a workflow, keeps a record of the run, and waits when a person has to answer.

### Lab

Tests a change to a workflow before it is released.

- **State:** by hand
- **Milestones:** 9
- **Today:** One experiment so far, run by hand.
- **After that:** A Lab that works across projects.

So far, one experiment has been run by hand, in milestone 2: a test of whether feedback makes the next run better. The Lab itself is built in milestone 9.

### Integration Platform

Starts workflows by itself and shows their results.

- **State:** being designed
- **Milestones:** 11, 12
- **Today:** Design documents and one mock. No code.
- **Part one:** Nothing is built. Part one is for one person.
- **After that:** A model router, chat, and view layouts that people design.

It has three parts. Automation starts a workflow on a timer or when something happens. The Pane is the screen that shows the results. The Platform service is the one program that is always on. The design is at a high level, and some questions are open.

What exists today:

- The design documents: [artifacts](artifacts.md), [automation](automation.md), [the Pane](pane.md), [the Platform service](platform-service.md) and [a walk-through](walkthrough-advisories.md).
- [One mock](../mocks/pane-advisories/) of a Pane, with invented data.
- [Deep dives](../deep-dives.md): the open subjects, and the research notes that some of them have.

Milestone 11 follows this design: automations and the Pane, for one person. Milestone 12, teams, was written before this design, so it will change.

### Software Factory

Takes an idea to merged code, with agents that work and people who decide.

- **State:** being designed
- **Today:** A design at a high level and a complete mock. No code.
- **Part three:** The first version, for one person. So far the plan is that it comes after the Integration Platform, and learns from it.
- **After that:** Several people, other agents than Claude Code, and what happens to the software after the merge.

A person brings repos into a Project, starts work from a board, and follows it in threads. Each agent is Claude Code in a sandbox of its own, and a fresh one takes over at every phase. Loom keeps the record outside the agent, so nothing is lost when an agent stops. The Software Factory runs on Kubernetes. It has a store of its own, which inherits the artifact system of the engine and refines it.

What exists today:

- [The design](software-factory.md), in one document with diagrams.
- [The complete mock](../mocks/factory-complete/), with invented data. Two older mocks show the first ideas: [the Inbox, a thread and a review](../mocks/factory-inbox/) and [the three types of question](../mocks/factory-questions/).
- [Deep dives](../deep-dives.md). Most of the rest hangs on four of them: the store, the definition of a workflow, the sandbox of Claude Code, and secrets.

The first version is good enough when one real Project ran only in Loom for two weeks.
