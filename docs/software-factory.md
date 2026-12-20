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

## Notes on the way

The Software Factory takes the idea of the note from Idea to Code. A note is a candidate for an improvement that turns up while the work goes on. One example is a comment of a person on a message or on a document.

- **A model writes the notes.** It is the model of the thread, which is prompted to do so, or a second model that runs beside it and only looks for such candidates.
- **The notes wait for the end of the phase.** At the end of each phase, the person gets them as questions and decisions.
- **The person chooses one of three things for each note:** fix it now, keep it for later in the same flow, or keep it as debt. Debt is picked up apart from the flow.

## A project

A project is a tenant. It holds all data about the work in it, and it keeps the information and the design documents of one project apart from every other project.

A project can hold several repos. One example is a large system of small services.

## A thread

The work happens in a thread.

- **Everything takes feedback.** A person can give feedback on every message and on every artifact of the agent. How it is given depends on the kind of the artifact, as the next section says.
- **A message is an artifact.** A message of an agent is an artifact with one revision. The message system must not become slow because it stands on the artifact system. An experiment will later compare the two ways: a message as an artifact, and a message system of its own. It measures the cost in speed and how complex each one is.

## Feedback on each kind of artifact

- **Text**, such as a message, a document or code: a comment on the chosen words or lines.
- **A picture:** the person marks or draws on it, and comments.
- **A page**, which is a mocked site or a running site: a comment on the whole, or on one part that the person picks, such as one element or one area.
- **A diagram:** a diagram that is a picture takes feedback as a picture does. A diagram that is written as text, in Mermaid or something like it, lets the person pick one block or one area of it.

A running site is a kind of artifact of its own. Something must start the site, in a container or a pod. How that works is open.

## A branch and a child thread

These are two things.

- **A branch** leaves its thread to build or fix one thing at the side, and then returns to its thread. Its thread gives it only the context that the task needs, and chooses that context with care.
- **A child thread** lives on by itself.

The branch comes first. The child thread waits, and it may be dropped.

## A thread with several changes

This section is a first picture, written to have something to discuss. Nothing in it is decided.

Idea to Code keeps each piece of work as an OpenSpec change. A change lives in one repo, and one repo can have several changes of the same feature, because one change would be too large and is better split. A large feature in a project of about ten repos needs work in many of them. Then one workflow splits into several changes, and one thread follows all of them.

- **The thread designs the whole first.** It runs the first stages of Idea once, for the whole feature: the facts, what the feature does for its user, and the architecture. The result is one artifact, the design of the whole. It holds the contracts between the repos, the repos that change in the order of their merges, and the repos that are left alone, each with a reason.
- **Then it splits.** The agent writes one row for each change into the checklist, from the design of the whole, as it writes the slices from a plan. A repo can get more than one row. One gate lets a person approve the design and the split before any change starts.
- **Each change runs apart from the thread.** It gets only what it needs: the part of the design for its repo, the contracts that it must keep, and pointers. It runs the rest of the flow by itself, from its own plan to its own pull request, and reports back with the pull request, its report and a short summary. So the thread never holds the code of ten repos in its context.
- **The order follows the contracts.** A change that others build on goes first. Changes that do not depend on each other run at the same time. A change may be built against a written contract before the other side is merged, but it does not ship before it.
- **The checklist gets one more level:** the thread, then the changes, then the phases, stages and steps of each change.
- **The inbox still shows one row for the thread.** A question of one change names its change and its repo. When one change stands still and the others go on, the thread is blocked in part.
- **A contract that turns out wrong goes back to the thread.** The change leaves its path and reports it. The thread writes a new revision of the design of the whole. Because the design is an artifact with revisions, the harness can tell which changes were built on the old revision.
- **The thread ends with a check of the whole:** the changes together, in a system that runs them all.

Open in this picture:

- Whether a change is a branch, a child thread, or a thing of its own. It is much larger than a small fix at the side. This needs a discussion of its own.
- Whether a thread that is blocked in part counts as blocked in the inbox.
- How many changes run at the same time, for the cost and for the attention of the people.
- Who reviews what: one review of the whole, one for each change, or both, and for which profile.
- What happens when some changes are merged and a later one fails.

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
- **What is done stays in reach.** A question, a decision or a review that the person has finished moves to a group of its own, which is closed until the person opens it. With nothing left to do, the inbox looks empty and calm.
- **Notices are unread or read.** A notice or a report blocks nothing. The person can mark one as unread again.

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
- **A message as an artifact, or a message system of its own.** An experiment will compare them. It is in the research list.
- **A running site as an artifact.** It is in the research list.
- **A thread with several changes.** The section above is a first picture, with its own open points.
- **The child thread**, which waits.
