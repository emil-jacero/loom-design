# Loom roadmap

This document says in what order Loom is built, as a whole: its stages, and what each stage brings to each part of Loom. The roadmap of one part says more. Today only the engine has one, in [`loom-engine`](https://github.com/emil-jacero/loom-engine/blob/main/docs/roadmap.md).

The site makes its Roadmap page from this document and from the roadmap of the engine. The build reads the headings, and the points that start with a word in bold and a colon. Keep their form. A number in such a point is the number of a milestone in the roadmap of the engine.

## Today

The engine is being built, for one person.

Part two, the platform, starts when part one works.

Beside the building, the design goes on. The Integration Platform is designed at a high level. The Software Factory has its first ideas and two mocks.

## The stages

Loom is built in twelve milestones, in two parts. A third part has no milestone yet. A milestone shows one thing, and it is closed when that thing is shown.

### Part one: Loom for one person

- **Milestones:** 1, 2, 3, 4, 5, 6, 7, 8, 9

The engine runs on one machine, for one person and one project. No milestone of this part builds anything for a team.

### Part two: The platform

- **Milestones:** 10, 11, 12

First a program can drive the engine. Then Loom does routine work on its own and shows the results, for one person. Then several people work in one project. This part starts only when the owner says that part one is complete enough and works.

### Part three: The Software Factory

The Software Factory itself: an idea becomes merged code, with agents that do the work and people who decide. It has no milestone yet.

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
- [Research notes](../research/topics.md) on the open questions.

Milestone 11 follows this design: automations and the Pane, for one person. Milestone 12, teams, was written before this design, so it will change.

### Software Factory Platform

Takes an idea to merged code, with agents that work and people who decide.

- **State:** first ideas
- **Today:** First ideas and two mocks. No design and no code.
- **Part one:** Its first workflow, from a feature to a pull request, runs on the engine, in milestone 6.
- **Part two:** Two people share one run, in milestone 12.
- **Part three:** The Software Factory itself. It comes after the Integration Platform, and learns from it.

People work in threads, inside a project. A harness stands between the model and the person, and keeps the context outside the model. The workflow follows Idea to Code: Idea, Build, Verify and Ship. Nothing of this is designed yet.

What exists today:

- [The first ideas](software-factory.md), in one document with diagrams.
- Two mocks with invented data: [the Inbox, a thread and a review](../mocks/factory-inbox/) and [the three types of question](../mocks/factory-questions/).
- [Research notes](../research/topics.md) on what must be found out first: the kinds of gates, what a thread is, how a feature is split into changes, and the context of a question.

Its first workflow, from a feature to a signed pull request, runs on the engine.
