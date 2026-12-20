# The Software Factory: first ideas

This document holds the first ideas for the Software Factory Platform. It is not a design yet. The Software Factory comes after the Integration Platform, and it will learn from what is built there. What is still open is listed at the end, and in the [research list](../research/topics.md).

The words are in the [glossary](../GLOSSARY.md). The words thread, branch, project, checklist and profile are not in the glossary yet, because their meaning is not settled.

## What it is

The Software Factory takes an idea to merged code, with agents that do the work and people who decide.

It is based on [Plannotator](https://github.com/backnotprop/plannotator). It is built on the Loom engine and on the principles of Loom.

## The context stays outside the model

This is the main principle. The harness stands between the model and the person.

- **The harness writes what it can.** It makes messages, diagrams and reviews from short calls of the model. The model writes fewer words, and it reads fewer.
- **The tools are made for this.** Each tool asks the model for as little as it can.
- **The harness keeps the model on the path.** A workflow has a main path, and the harness leads the model along it.
- **The model can leave the path.** It may pause, or change the work or its direction, when that is needed.
- **The harness keeps a journal.** It holds every message, every question with its answer, every decision, and all technical debt that the work found.

## A project

A project is a tenant. It holds all data about the work in it, and it keeps the information and the design documents of one project apart from every other project.

A project can hold several repos. One example is a large system of small services.

## A thread

The work happens in a thread.

- **Everything takes feedback.** A person can give feedback on every message and on every artifact of the agent: a document, code, a picture, a diagram, a page.
- **A message is an artifact.** A message of an agent is an artifact with one revision. The message system must not become slow because it stands on the artifact system.

## A branch and a child thread

These are two things.

- **A branch** leaves its thread to build or fix one thing at the side, and then returns to its thread. Its thread gives it only the context that the task needs, and chooses that context with care.
- **A child thread** lives on by itself.

The branch comes first. The child thread waits, and it may be dropped.

## Workflows

A person can make a workflow of their own. Such a workflow is scoped a little more openly than a workflow of the engine today.

The model for this is [Idea to Code](https://github.com/emil-jacero/idea-to-code), and the first mock uses it as its workflow. It has three levels.

- **A phase** is one of four large parts: Idea, Build, Verify and Ship.
- **A stage** is a part of a phase with one focus. Idea has eight stages, Build has six, Verify has five and Ship has four.
- **A step** is one action of a stage.

Idea to Code also has gates, where a person reviews the work: the plan after the Idea phase, and the result before anything is pushed. And it has room to leave the path for a while: to research a question, to explore, or to try something in a small experiment.

## The checklist

A thread has a checklist. It is a list of tasks, and it shows how far the thread is.

- **With Idea to Code** it shows the phases and their stages, with the steps as details.
- **The harness keeps it.** The harness ticks the tasks, so the model does not have to remember to do it.
- **The model writes it from the plan.** The number of slices and what each one holds comes from the plan, so the model adds them in the Idea phase.
- **The model can change it later.** In the Verify phase, for example, there can be several rounds of verify and fix.

## Gates and the inbox

A thread has gates, as a run of the engine has. The kinds of gates are not decided. The first thought is three kinds: one that blocks the whole thread, one that blocks only a part while the thread goes on, and a message that blocks nothing because it only informs. A guided review, or a plain review of a document or a diff, is one form of a gate.

The inbox of a person shows threads.

- **One row is one thread.** A row opens what that thread needs from this person, and only that: the questions and the reviews that it waits for.
- **A thread leaves the list** when the person has acted and it needs nothing more. It comes back when it needs the person again.
- **Two groups.** The first holds the threads that are blocked because of this person. The second holds the threads that are not blocked now, but need attention and may be blocked later.

## Reviews

A guided review is a page that an agent builds. It shows only what matters most, and only as much as its reader needs, so that the review goes faster.

- **A review is built for a profile**, such as the owner of an API, or security. Each person gets their own view in their own inbox.
- **A person can change how their reviews look and work**, by asking for it.
- **It has its own review framework.** The guided review is not built with the Pane framework. What the Pane framework teaches will help its design.
- **The buttons follow the feedback.** With no feedback, a review shows only "Approve". When the person has given feedback, it shows "Send feedback" and "Approve with feedback".

## What is still open

- **The kinds of gates**, and who sets the kind. It is in the [research list](../research/topics.md).
- **What a thread is.** It can be an agent of the usual kind that has the workflows as tools, or a narrower build on the engine and its workflows. It is in the research list.
- **What a chosen context costs.** Fewer tokens is not always a lower cost. It is in the research list.
- **How much each person takes part.** Each person of a project should choose how much they are involved, and in which areas. It is in the research list.
- **The child thread**, which waits.
