# The Software Factory: first ideas

This document holds the first ideas for the Software Factory Platform. It is not a design yet. The Software Factory comes after the Integration Platform, and it will learn from what is built there. What is still open is listed at the end, and in the [research list](../research/topics.md).

The picture of this part is in [the Software Factory diagram](../diagrams/components/software-factory.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

Two mocks show these ideas on a screen: [the Inbox, a thread and a review](../mocks/factory-inbox/) and [the three types of question](../mocks/factory-questions/).

The words are in the [glossary](../GLOSSARY.md). The words thread, branch, project, checklist and profile are not in the glossary yet, because their meaning is not settled.

## What it is

The Software Factory takes an idea to merged code, with agents that do the work and people who decide.

It is based on [Plannotator](https://github.com/backnotprop/plannotator). It is built on the Loom engine and on the principles of Loom.

## The context stays outside the model

This is the main principle. The harness stands between the model and the person.

The picture shows who talks to whom.

```mermaid
flowchart LR
    P["Person"] <-->|"questions, reviews, feedback"| H["Harness"]
    H <-->|"short calls of tools, and a small, chosen context"| M["Model"]
    H --- J[("Journal, artifacts, checklist")]
    H --- R[("Repos")]
```

- **The harness writes what it can.** It makes messages, diagrams and reviews from short calls of the model. The model writes fewer words, and it reads fewer.
- **The tools are made for this.** Each tool asks the model for as little as it can.
- **The harness keeps the model on the path.** A workflow has a main path, and the harness leads the model along it.
- **The model can leave the path.** It may pause, or change the work or its direction, when that is needed.
- **The harness keeps a journal.** It holds every message, every question with its answer, every decision, and all debt that the work found. Debt is of every kind: technical, security and others.

## Notes on the way

The Software Factory takes the idea of the note from Idea to Code. A note is a candidate for an improvement that turns up while the work goes on. One example is a comment of a person on a message or on a document.

- **A model writes the notes.** It is the model of the thread, which is prompted to do so, or a second model that runs beside it and only looks for such candidates.
- **The notes wait for the end of the phase.** At the end of each phase, the person gets them as questions and decisions. These questions block nothing: the work goes on.
- **The person chooses one of three things for each note:** fix it now, keep it for later in the same flow, or keep it as debt. Debt is picked up apart from the flow.

## Improvement in the loop and out of the loop

The Software Factory improves in two ways. Both come from the design of Idea to Code, which starts from three problems. An agent forgets what a person said in an earlier thread. An agent does not know what a person wants, and fills the gap with a guess. And an agent can break a rule that it knows. So what a person decides must be kept, turned into something that the next agent reads, and checked.

The picture shows the two ways, and where they lead.

```mermaid
flowchart LR
    T["A thread at work"] -->|"in the loop: decisions, likes, corrections"| K["Kept things"]
    V["A review of the work"] -->|"out of the loop: comments that hold for the next change"| K
    K --> O["A requirement, a decision record, a rule, a check or a term"]
    O -->|"read at the moment it applies"| N["The next thread"]
```

**In the loop** means inside a thread, while the work goes on.

- **Each decision becomes a piece of information that is stored and can be read later**, for example by the next thread. In this way the product design, the architecture design and the program design of a project get better all the time.
- **It runs in every phase.** A question of the agent is kept with its answer. What a person says without being asked, such as a like or a correction, is caught too. The notes of the section above are a part of this.
- **Some of it is kept in the repo**, in files that are committed with the code: the glossary, the decision records and other documents in Markdown.
- **Some of it belongs to the project**, and is never written into a repo, or should not be.

**Out of the loop** means outside a thread, after a review of the work.

- **It reads every kind of review:** the comments on a pull request, a guided review, a gate, and what Verify found.
- **It sorts each comment.** A comment that holds for one line only is fixed and not kept. A comment that would hold for the next change too is kept.
- **A person decides what a kept thing becomes.** Things that say the same are put together first.

Idea to Code names five things that a kept thing can become, each with what checks it: a requirement in a spec, which tests check; a decision record; a rule, which a model checks when it reads the work; a check, which is a program; and a term of the glossary.

A kept thing helps only when an agent reads it at the moment it applies: at the right stage, in the right role, or before it edits the file that the thing is about. This is the same work as bringing the levels of design to each stage, in the section on the four levels below.

Open: how these two ways meet the lessons and the recall of Loom, and the Lab, which improves workflows from recorded runs.

## Debt

Debt is what the work found and did not fix. It is of every kind: technical, security, tests, documents and others. The Software Factory takes the debt system of Idea to Code as its model.

- **Where it comes from.** A check of Verify finds a smell or makes a suggestion that breaks no written rule. The work meets a problem that lies outside the change. A person keeps a finding for later. Or a person saves a note as debt at the end of a phase.
- **Debt never blocks.** It does not keep Verify from passing, and it does not stop a thread.
- **One entry for each problem.** An entry holds its kind, one line of text, the place, one sentence on why, and where it was found: the time, the commit, the change, the check and the thread.
- **The debt log is kept outside every repo**, one for each project. This fits the project of the Software Factory, which holds the record of the work.
- **An entry is open, picked, fixed or dropped.** A closed entry moves to an archive, with a reason.
- **Only a person starts work on debt.** No thread picks up debt by itself.

The picture shows the life of one entry.

```mermaid
stateDiagram-v2
    [*] --> open: found and not fixed
    open --> picked: a person picks it up
    picked --> open: the work stopped
    picked --> fixed: the work is merged
    open --> dropped: the problem no longer stands
    fixed --> [*]
    dropped --> [*]
```

The work on debt has three steps.

- **Tidy** proposes which entries to close: an entry that repeats an older one, an entry whose place is gone or whose problem no longer stands, and a picked entry whose work is merged or stopped. A person confirms each close.
- **Sort** shows the open entries in groups: security first, then one group for each file. It stores no order and no priority.
- **Pick up** marks the chosen entries as picked for one piece of work, so that no other work takes them. A small pick becomes a fix by itself. A larger pick becomes the idea of a new thread.

## A project

A project is a tenant. It holds all data about the work in it, and it keeps the information and the design documents of one project apart from every other project.

A project can hold several repos. One example is a large system of small services.

The picture shows what a project holds.

```mermaid
flowchart TD
    PR["Project: a tenant"] --> RP["Repos"]
    PR --> TH["Threads"]
    PR --> RC["The record of the work, the design that spans repos, and the debt"]
    TH --> BR["Branch: returns to its thread"]
    TH --> CT["Child thread: lives on by itself"]
```

## A thread

The work happens in a thread.

- **Everything takes feedback.** A person can give feedback on every message and on every artifact of the agent. How it is given depends on the form of the artifact, as the next section says.
- **A message is an artifact.** A message of an agent is an artifact with one revision. The message system must not become slow because it stands on the artifact system. An experiment will later compare the two ways: a message as an artifact, and a message system of its own. It measures the cost in speed and how complex each one is.

## Feedback on each form of artifact

The form of an artifact is what it is made of, such as text, a table or a video.

- **Text**, such as a message, a Markdown file or code: a comment on the chosen words or lines.
- **A text document**, such as a Word file: a comment on the chosen words or on a paragraph.
- **A code change:** a comment on a line, as it was before the change or as it is after it.
- **A table:** a comment on a cell, a row or a column.
- **A spreadsheet**, which can have several sheets and formulas: a comment on a cell or on a range of cells of one sheet.
- **A paged document**, such as a PDF or slides: a comment on a page or on an area of it.
- **A picture:** the person marks or draws on it, and comments.
- **A video**, such as a recording of a screen: the person comments on a moment or on a stretch of time. On a paused video the person can also mark an area, as on a picture.
- **Music and other sound**, such as speech: the person comments on a moment or on a stretch of time.
- **A recording of a terminal:** a comment on a moment or on lines of the output.
- **A 3D model:** a comment on a point of it.
- **A page**, which is a mocked site or a running site: a comment on the whole, or on one part that the person picks, such as one element or one area.
- **A diagram:** a diagram that is a picture takes feedback as a picture does. A diagram that is written as text, in Mermaid or something like it, lets the person pick one block or one area of it.
- **A set of files** that belong together, such as a site with its pictures: a comment on one file or on the whole.

A running site is a form of its own. Something must start the site, in a container or a pod. How that works is open.

## A branch and a child thread

These are two things.

- **A branch** leaves its thread to build or fix one thing at the side, and then returns to its thread. Its thread gives it only the context that the task needs, and chooses that context with care.
- **A child thread** lives on by itself.

The branch comes first. The child thread waits, and it may be dropped.

## A thread with several changes

This section is a first picture, written to have something to discuss. Nothing in it is decided.

Idea to Code keeps each piece of work as an OpenSpec change. A change lives in one repo, and one repo can have several changes of the same feature, because one change would be too large and is better split. A large feature in a project of about ten repos needs work in many of them. Then one workflow splits into several changes, and one thread follows all of them.

The picture shows one thread with four changes in three repos.

```mermaid
flowchart LR
    D["The design of the whole: contracts, and the repos in order"] --> G{"A person approves the split"}
    G --> C1["Change 1 in repo A"]
    G --> C2["Change 2 in repo B"]
    G --> C4["Change 4 in repo A"]
    C1 --> C3["Change 3 in repo C"]
    C2 --> C3
    C3 --> W["The check of the whole"]
    C4 --> W
```

In the mock, one thread follows four changes, and one of them stands still:

![One thread follows four changes in four repos](../mocks/factory-inbox/pictures/changes.png)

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
- How large a change should be, and how a feature is split into changes. It is in the [research list](../research/topics.md).
- How one thread handles a very large feature. One way is that the thread starts branches, and each branch has changes of its own. There may be other ways.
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

Idea to Code also has gates, where a person reviews the work: the plan after the Idea phase, and the result before anything is pushed. And it has room to leave the path for a while: to research a question, to explore, or to try something in a small experiment. In the Software Factory, such a side step can happen in any of the four phases, not only in Idea. The work then returns to the place that it left.

The picture shows the four phases, the two gates, the loops, and the side step that each phase can take.

```mermaid
flowchart LR
    I["Idea: 8 stages"] -->|"gate: the plan"| B["Build: 6 stages"]
    B --> V["Verify: 5 stages"]
    V --> S["Ship: 4 stages"]
    S -->|"gate: the result"| M(["Merged"])
    B -->|"the next slice"| B
    V -->|"a fix round"| V
    S -.->|"something to fix"| V
    SS["A side step: research, explore or experiment"]
    I <-.-> SS
    B <-.-> SS
    V <-.-> SS
    S <-.-> SS
```

## Four levels of design

The Idea phase of Idea to Code designs at four levels, from the outside in: Product design, Architecture design, Program design, and Slices and tests. A level starts only when the level above has no open decision.

The picture shows the levels in their order.

```mermaid
flowchart TD
    P["Product design: what the change does for its user"] --> A["Architecture design: the parts, and where each is tested"]
    A --> G["Program design: a part, as its callers see it"]
    G --> S["Slices and tests: the order of the work"]
    S --> B["Build, slice by slice"]
    G -.->|"a wrong decision is replaced at its own level"| A
    A -.-> P
```

The first three parts of this section say what Idea to Code does today. The last part is a first picture for the Software Factory.

### What each level holds

**Product design: what the change does for its user.** The owner decides, and every question of this level goes to the owner.

- What the change does for its user, and what it leaves out.
- The requirements, each with scenarios that say when something happens and what follows.
- The critical behaviours: the few behaviours that must not fail, each with one criterion and one sentence of reason.
- User stories, where a user sees the behaviour.
- The new terms of the project.

**Architecture design: the parts of the change.** The agent asks where a real alternative exists, and decides the rest.

- The parts, their boundaries, and the technology that the change rests on.
- The seam map, with one row for each part: the interface that the tests of the part go through, what those tests catch and what they miss, and what stands in for each outside system.
- The gap check: each critical behaviour is held against the seams. A behaviour that no test proves is written down as such, with the reason.
- The decisions that are worth a decision record.

**Program design: a part, as its callers see it.** The agent decides. It asks only where two real options exist and no written rule settles the point, or where a library is new.

- The interface sheet, with one block for each seam: the exact names that a caller uses, what a caller must know (inputs, results, errors and order), and what the part hides.
- The libraries that the change adds, each with a check of its public facts.
- The errors.
- The layout of the files, and the names.
- The doubts: one sentence on each of the choices that the agent is least sure of, at most five.

**Slices and tests: the order of the work.** The agent decides, and asks nothing.

- The cut: the change is divided into vertical slices. A slice is a thin piece that goes through every layer it needs. It makes at least one scenario true, and it leaves the tests green.
- Slice 1 is the tracer bullet: one scenario with the least behaviour that still crosses every layer that the change touches, on real code.
- Each later slice adds one capability, and a scenario that no earlier slice made true.
- For each slice: what it delivers, the seams that its tests go through, the tests that it may break, the slices that it needs first, when it is done, and the evidence that it rests on.
- A slice takes its seams from the seam map. A slice that no seam can hold sends the agent back to Architecture design.

A decision that a lower level finds wrong is replaced at its own level, never at the place where the flaw showed. Each decision that the old one led to is then looked at again.

### Where Idea to Code keeps it

- **The log of the run, outside the repo.** Every question, answer and choice is a record there, marked with its level, and each record names the record that led to it. The log is the source.
- **The change folder, in the repo.** It is written from the log when the design is settled, and it lives as long as the change.
- **Lasting files, in the repo.** They outlive the change.
- **A store outside the repos**, for the design of a large feature of several repos.

| Level | In the change folder | Lasting, in the repo |
| --- | --- | --- |
| Product design | The proposal, the requirements with their scenarios, and the critical behaviours | The main specs, which take in the requirements when the change ships, and the glossary |
| Architecture design | The seam map | The decision records and the test strategy document |
| Program design | The interface sheet, the libraries and the doubts | The written standards |
| Slices and tests | The slices, and one list of tasks for each slice | Nothing of its own: the tests and the code that the slices leave |

The change folder also holds `decisions.md`. It is a print of the log, with one section for each level: what was decided, why, and what was not chosen. No one edits the print.

### How Idea to Code brings it to the right place

- **A level reads the level above.** Each stage names what goes into it. Architecture design gets the settled decisions of Product design, and Program design gets those of Architecture design.
- **The build follows the slices.** It builds them in order, one at a time, each with its tests first. The checklist of the thread gets one row for each slice.
- **A level reads the lasting files that concern it.** Architecture design reads the test strategy document. Program design reads the written rules first, and asks only what no rule settles.
- **A writer of the build gets a brief and nothing else.** A writer is a fresh agent. The test writer gets its slice, the full text of the scenarios that the slice makes true, the blocks of the interface sheet for its seams, and the decisions. The code writer gets the tests, the names of the interface sheet, the glossary and the decisions.
- **An answer of the owner binds a writer.** A choice of the agent is a default: a writer may leave it, and says why.
- **Verify holds the code against it.** One reader holds the code against each answer of the owner, and another holds it against the written standards.
- **The gate of the owner opens with the weak points:** the choices that the agent is least sure of, then the critical behaviours.

### In the Software Factory

Where it is kept is decided: it is split between the project and the repos. How the harness brings it to the right place is a first picture, and it is not decided.

Where a thing is kept follows how far it reaches and how long it lives.

The picture shows the two places.

```mermaid
flowchart LR
    subgraph PJ["The project"]
        PD["The product design of a feature"]
        CT["The contracts between the repos"]
        JR["The journal: questions, answers, decisions"]
    end
    subgraph RP["A repo"]
        SP["Specs"]
        GL["Glossary"]
        DR["Decision records"]
        ST["Standards and the test strategy"]
        DC["The decisions of a change, as a print"]
    end
    JR -->|"print"| DC
    PD -->|"requirements"| SP
```

- **The project holds what spans repos, and the record of the work:** the product design of a feature, the contracts between the repos, and the journal with every question, answer and decision. Each one is an artifact with revisions.
- **A repo holds what its code must stay true to:** the specs, the glossary, the decision records, the standards and the test strategy. They travel with the code, they are reviewed in the pull request, and a tool that knows nothing of the Software Factory can read them.
- **One place is the source, and the other holds a print**, as `decisions.md` is a print of the log. Then the two places cannot drift apart.
- **So the levels lean two ways.** Product design leans to the project. Program design leans to the repo. Architecture design is in both: between the repos it belongs to the project, and inside a repo it belongs to the repo. The slices belong to their change, in its repo.

This fits a thread with several changes. The thread settles the product design and the architecture between the repos once. Each change settles the architecture inside its repo, the program design and the slices.

The harness brings it to the right place, because the context stays outside the model.

- **Each stage of a workflow names what it reads.** The harness gives the model those parts and no more.
- **Each record carries its level and the record that led to it.** So the harness can choose by level, and it knows what to look at again when a decision is replaced.
- **The harness gives pointers, and the model pulls.** A brief names revisions of artifacts, and parts of them. The model reads a part when it needs it.
- **One way serves every reader:** a stage, a writer, a branch and a review. Each has a named need, such as a slice for a writer or a profile for a review.

Open in this picture:

- Which place is the source for the product design of a change in one repo: the project or the repo.
- What a repo holds when people also work on it without the Software Factory.
- How much a stage reads. This meets the question of what a chosen context costs.

## The checklist

A thread has a checklist. It is a list of tasks, and it shows how far the thread is.

- **With Idea to Code** it shows the phases and their stages, with the steps as details.
- **The harness keeps it.** The harness ticks the tasks, so the model does not have to remember to do it.
- **The model writes it from the plan.** The number of slices and what each one holds comes from the plan, so the model adds them in the Idea phase.
- **The model can change it later.** In the Verify phase, for example, there can be several rounds of verify and fix.


In the mock, the strip of a thread shows the phase, and the checklist opens below it:

![The checklist of a thread, with its phases, stages and steps](../mocks/factory-inbox/pictures/checklist.png)

## Gates and the inbox

A thread has gates, as a run of the engine has. The kinds of gates are not decided. The first thought is three kinds: one that blocks the whole thread, one that blocks only a part while the thread goes on, and a message that blocks nothing because it only informs. A guided review, or a plain review of a document or a diff, is one form of a gate.

The inbox of a person shows threads.

- **One row is one thread.** A row opens what that thread needs from this person, and only that: the questions and the reviews that it waits for.
- **A thread leaves the list** when the person has acted and it needs nothing more. It comes back when it needs the person again.
- **Two groups.** The first holds the threads that are blocked because of this person. The second holds the threads that are not blocked now, but need attention and may be blocked later.
- **What is done stays in reach.** A question, a decision or a review that the person has finished moves to a group of its own, which is closed until the person opens it. With nothing left to do, the inbox looks empty and calm.
- **Notices are unread or read.** A notice or a report blocks nothing. The person can mark one as unread again.


The [mock of the Inbox](../mocks/factory-inbox/) shows the two groups:

![The Inbox, with the threads that are blocked and the threads that are not blocked yet](../mocks/factory-inbox/pictures/inbox.png)

## Questions

A thread asks a person in one of three types: one choice, several choices, or free words.

- **A question brings what a person needs to decide.** It appears in the inbox of a person who may not have followed the thread. A question that is unclear, or that rests on something the person has not seen, cannot get an informed answer.
- **The harness and the model make that context together:** diagrams, other pictures and extra words. It stands above the question, so that the person reads it first.
- **A person who still does not understand can ask the thread.** The main agent of the thread explains.
- **A choice can carry pros and cons.** The model may write them, and the card keeps them folded until the person opens them.
- **A card always has one button that takes what the agent recommends.**
- **Answers are sent together.** A person picks an answer first and then sends it. The answers of one thread go to the agent in one batch, so that the agent is not interrupted for each one.

Idea to Code has a rule for the first point. The person has not seen the plan, the reports or the records of the agent. So the background of a question is in plain English, it names a thing in words and never by an id, and it makes clear what exists today and why the choice matters.

How the context of a question is made needs a deep dive.

The picture shows the way of one question.

```mermaid
sequenceDiagram
    participant M as Model
    participant H as Harness
    participant P as Person
    M->>H: ask, with a few fields and pointers
    H->>P: a card, with the context above the question
    P->>H: I do not understand
    H->>M: clarify
    M->>H: explain
    H->>P: the answer, added above the question
    P->>H: picks, then sends all answers of the thread
    H->>M: one short message with the answers
```

The [mock of the questions](../mocks/factory-questions/) shows a card beside the call of the model:

![A single choice question with its context, beside the call of the model](../mocks/factory-questions/pictures/single.png)

## Reviews

A guided review is a page that an agent builds. It shows only what matters most, and only as much as its reader needs, so that the review goes faster.

- **A review is built for a profile**, such as the owner of an API, or security. Each person gets their own view in their own inbox.
- **A person can change how their reviews look and work**, by asking for it.
- **It has its own review framework.** The guided review is not built with the Pane framework. What the Pane framework teaches will help its design.
- **The buttons follow the feedback.** With no feedback, a review shows only "Approve". When the person has given feedback, it shows "Send feedback" and "Approve with feedback".


In the mock, a guided review for one profile looks like this:

![A guided review for the profile of an API owner, after one comment](../mocks/factory-inbox/pictures/review.png)

## What is still open

- **The kinds of gates**, and who sets the kind. It is in the [research list](../research/topics.md).
- **What a thread is.** It can be an agent of the usual kind that has the workflows as tools, or a narrower build on the engine and its workflows. It is in the research list.
- **What a chosen context costs.** Fewer tokens is not always a lower cost. It is in the research list.
- **How much each person takes part.** Each person of a project should choose how much they are involved, and in which areas. It is in the research list.
- **The design of questions:** how the harness and the model make the context of a question, how much is enough, and how a person asks the thread for a clarification. It needs a deep dive, and it is in the research list.
- **How improvement in the loop and out of the loop meets the lessons, the recall and the Lab.**
- **A message as an artifact, or a message system of its own.** An experiment will compare them. It is in the research list.
- **A running site as an artifact.** It is in the research list.
- **A thread with several changes.** The section above is a first picture, with its own open points. Whether a change is a branch needs a discussion of its own.
- **The size of a change, and how a feature is split into changes**, with the case of a very large feature in one thread. It is in the research list.
- **How the harness brings the four levels of design to each stage.** The section above is a first picture. Where the levels are kept is decided.
- **The child thread**, which waits.
