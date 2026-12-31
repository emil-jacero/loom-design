# The Software Factory

The Software Factory takes an idea to merged code. Agents do the work, and a person decides.

This document is its design at a high level, for one person. Nothing of it is built yet. The design for several people comes after this one. What is not designed yet stands at the end and in the [list of deep dives](../deep-dives.md).

**Loom** in this document means the Software Factory. The Loom engine and the other parts of Loom are named when they are meant.

- **[The complete mock](../mocks/factory-complete/)** shows every screen, with invented data. It opens in a browser, and one bug can be taken through it from the board to Done.
- **[The Design System](../design-system/)** says how each part of a screen looks and behaves, for every product of Loom.
- **[The diagram](../diagrams/components/software-factory.png)** shows the parts. The [architecture diagram](../diagrams/platform-architecture.png) shows Loom as a whole.
- **[The glossary](../GLOSSARY.md)** holds the words.

## What it is

Work on software is spread over many repos, sessions and folders. Agents work fast, and then wait for an answer that nobody knows they need. The Software Factory puts the work into Projects, takes each piece of it from a card to merged code, and shows what waits for the person.

- **Its agents are Claude Code,** which is not changed. Each one works in a **sandbox** of its own: a closed place, from which it reaches only what Loom lets it reach.
- **It runs on Kubernetes,** also on one computer.
- **It keeps its threads and documents in a store of its own.** That store inherits the artifact system of the Loom engine and refines it. The Software Factory is not built on the engine, because Kubernetes and several Projects are what the engine cannot do yet. An agent that is built on the engine may join much later.
- **It learned from three things:** the board from GitHub Projects, the questions and reviews from [Plannotator](https://github.com/backnotprop/plannotator), and the way of a thread from [Towpath](https://github.com/emil-jacero/towpath) and [Idea to Code](https://github.com/emil-jacero/idea-to-code).

## A day with it

An invented Project, a booking app for a shared laundry room:

1. **Morning.** Home says that two threads finished in the night, that one is blocked by the person, and that a new issue came from GitHub.
2. The person opens what waits for them, answers two questions, approves a review, and sends it all at once. The blocked thread goes on.
3. The new issue is already a card of the type Bug. The person drags it to In progress. Loom asks whether there is anything to add. They drop in a screenshot, keep the workflow "bugfix" and press Start. The agent estimates 2 hours for itself and 10 minutes for the person.
4. They ask a quick question about the code. The answer shows a real problem, and one press makes it a thread.
5. **Noon.** An account is at 90% of its limit. Loom asks whether to go on with another account. The agent works on meanwhile.
6. **Afternoon.** The computer restarts. Fresh agents pick up each thread where it was.
7. **Evening.** The timeline says when the next version is done, and which answers would make it sooner. The bug is merged, and its card stands in Done.

![Home, which is what the person sees first](../mocks/factory-complete/pictures/home.png)

## The main principle: the context stays outside the agent

A model forgets, and the record does not. So nothing that matters may live only in the head of one agent.

- **Any session can be stopped, and a fresh agent goes on without loss.** This holds for a crash, for a limit, and for the end of a phase. At most one step is done again. A step is one thing that an agent does, such as a change of a file or a run of the tests.
- **Loom stands between the agent and the person.** It keeps every message, every question with its answer, every decision, and all debt that the work found.
- **Loom keeps the agent on the path.** The workflow is the path. The agent may leave it, pause, or change the direction when that is needed.
- **Loom writes what it can.** It makes cards, summaries and reviews from short calls of the agent. The agent writes less, and it reads less.

The picture shows who talks to whom.

```mermaid
flowchart LR
    P["Person"] <-->|"questions, reviews, feedback"| L["Loom"]
    L <-->|"the handoff, and short calls of tools"| A["Agent in its sandbox"]
    L --- R[("Record and state of the thread")]
    A --- G[("Its own copy of the repos")]
```

## A Project

A Project holds everything that its agents may work on and use: repos, documents, secrets, Claude accounts, threads and sessions. It is a tenant: nothing of one Project can be seen from another.

- **Each idea starts in a Project of its own.** There is no personal space beside the Projects.
- **A repo can be in two Projects.** Only the repo itself is shared. Everything else stays apart.
- **Agents may change every repo of the Project,** each on a branch of its own. A repo of somebody else can be added to read. It is never changed, and it does not show on the board.
- **A new Project takes five steps:** name and description, repos, Claude accounts, workflows, secrets. Only the name is needed, and the rest can come later.
- **Every repo is on GitHub at first.** Loom makes a new private one after it has asked.
- **The settings** hold the same five parts, and the limits of the agents: what they may do, and what they ask before they do it. An agent cannot change them. The rules that the person wants everywhere stand outside the Projects and hold in all of them. So does what they set for themselves, such as when a review goes out.
- **An archived Project** stops its agents and stays readable. It changes nothing on GitHub.

## Items and the board

An **item** is a piece of work. It is an issue of one of the repos, or a draft that exists only in Loom. A change of an issue in Loom changes the issue on GitHub. A **card** is how an item looks on the board.

![The board of a Project, with the strip of each thread on its card](../mocks/factory-complete/pictures/board.png)

- **One card for each piece of work,** with a type and, when work has begun, the status of its thread as a strip along the lower edge. The strip shows the phase and the status. Only Loom changes it, so it stays calm. Above it stand the way of the thread in small and the time that is left. The step, the account and the sandbox stand in the panel. It opens beside the board when the person presses the card.
- **The board follows GitHub Projects:** columns, fields that the person makes, and saved views. The same items can be seen as a table, on a timeline and in charts. The person switches the charts on.
- **A new item** is written at the foot of the columns Backlog and Ready. It is a draft until the person makes it an issue.
- **Dragging a card to In progress asks first.** A window opens, as in a chat. The person adds words, pictures and documents, picks the workflow and the account, and presses Start.
- **Agents estimate two things apart:** their own time, for each phase, and the part of the person. Loom measures both, so the estimates can get better.
- **Debt is a type of item,** and no view shows it until the person turns it on. There can be hundreds of entries, and they would bury the rest.

![The window that asks before work begins](../mocks/factory-complete/pictures/start.png)

The timeline groups the threads by milestone. It shows the time of the agents and the part of the person, what is estimated, which thread waits for which, and when a milestone might be done. Its signs are those of [the way of a thread](#the-way-of-a-thread).

That day is always a range. The first day holds when the person answers at once, and the last one when an answer takes longer. While a thread of the milestone is paused, no day stands there. Work that has not begun is not counted, and the timeline says how much of it there is.

![The timeline: what the agents did, what is estimated, and when the person is needed](../mocks/factory-complete/pictures/timeline.png)

## A thread

A **thread** tracks one piece of work from start to finish. It always has an item.

### A chat in chapters

A thread reads as a chat, and its chapters are the phases of its workflow. A closed chapter shows what was decided in it. The work of the agent is one line that can be opened.

![A thread in its chapters](../mocks/factory-complete/pictures/thread.png)

A thread leaves two things. The **record** is what a person would read: messages, questions, decisions and documents. The **state** is the structured part beside it: the workflow, the phase, the status, the branch, the pull request, the last commit that was saved, the sandbox, the account, and the handoff of each phase.

An agent can read the other threads of its Project, and it cannot change them.

A thread has two views: by time, and "Waits for you", a tab with a number.

### The way of a thread

At its top, a thread shows its way: one part for each phase, as wide as its time. So the person sees at a glance how far the thread is, how long the rest takes, and when it needs them.

- **What is used is filled, and what is estimated has stripes.** The two are never mixed up, and the word "about" or "estimated" stands with an estimate. Only the short form on a card and on the timeline, such as "3 h 30 min left", goes without it.
- **A round mark with a person** stands where the person is needed: filled for now, and with a dashed edge for later.
- **Two sentences say the same in words:** the time that is left, for the agent and for the person, and the visits that are still to come.
- **A card shows the way in small,** without words and marks.

### The status

| Level | What it means | How it looks |
| --- | --- | --- |
| Working | The agent works. What it does, such as testing, stands only in the panel. | A pale fill |
| Needs you, Needs an agent, Needs something outside | It goes on for now, and waits for what the status names | An outline |
| Blocked | It stands still: by the person, by an agent, by something outside, or by an error | Filled |
| Paused | The person stopped it, and can let it go on | A pale fill, with the sign of a pause |

Each status has a sign and words, and a colour that says who must act. Orange is the person, and nothing else is orange. Red is an error. Everything else has the quiet colours of the page.

On a card the status is the strip along the lower edge, and a line in its colour goes around the whole card. Everywhere else it is a badge with round ends.

A thread ends as **Done**, when its work is out, or as **Dropped**, when the person stopped it for good. The record and the branch of a dropped thread stay, and its card goes back to the backlog. The work can start again from there, with a fresh thread. A thread that waited for the dropped one asks the person whether it goes on without it.

**A silent agent is asked once.** When it does not answer, the thread shows an error and comes to the person.

**No thread stands still unnoticed.** Some stand still and ask nothing, because they wait for an agent or for something outside, or because Loom is starting a fresh agent after a crash. On Home they come first under "At work now", and in the Inbox they stand below the others, under a line of their own. The number does not count them.

### The handoff

At the end of every phase a fresh agent takes over, and also when it must: after a crash, when a conversation got too long, or when a session cannot go on under another account. So every thread tests the handoff several times, and the case of a crash is nothing special.

![The handoff between two phases](../mocks/factory-complete/pictures/handoff.png)

| Group of fields | Fields | Who writes them |
| --- | --- | --- |
| From the record | The goal, what the person decided, what to read first, what waits for the person, how the person wants to work | Loom |
| In every workflow | Where it stands, what is next, what did not work, what runs now, what must never happen, what to mention later | The agent |
| From this workflow | What the phase asks for, such as where the plan was left and why | The agent |

- **The workflow must ask for it.** Loom does not load a workflow in which a phase has no handoff.
- **The agent fills it in while it works,** from the first minute of a phase. So there is one form for the end of a phase and for a crash.
- **A field may say "nothing". It may not be empty,** because then nobody knows whether somebody forgot. Loom does not close a phase with an empty field.
- **The next agent asks the old one.** It reads the handoff, says in its own words what it will do, and asks what it misses. The answers go into the handoff. After a crash nobody can be asked, and neither when a session was refused. Then Loom names the empty fields, and the fresh agent looks them up in the record.
- **A phase can ask to get less.** In the workflow Towpath, the phase Verify checks what the phase Build made. It does not hear at first what the agent of Build thinks of the result, because it must look with fresh eyes. It gets the rest when its own findings stand.
- **The person can read every handoff.** When something in it is wrong, they write it to the thread, and Loom keeps that beside it.
- **The last phase hands over to the Project:** what the Project must remember, and how the work is undone.

### The editor

The person can open an editor in the browser. On a thread it shows the files of the agent, live, and the person can change them too. On the Project it shows the default branch of each repo. What the person changes there stays theirs until they commit it, and Loom fetches new commits only when nothing is uncommitted. The editor has an address of its own, and it never gets the login of Loom.

## What waits for the person

A thread asks for three things: an answer, a review, or a merge. All of them stand in "Waits for you", in the order in which they hold up work.

![What waits for the person in one thread](../mocks/factory-complete/pictures/waits.png)

- **The number is the number of open things.** It falls with each answer that is sent.
- **The Inbox gathers it from all Projects.** The threads stand on the left, and the opened one on the right, with what happened in it and the decisions that it needs. One button below the list sends the answers of all threads. Until then an answered thread keeps its status, and says "Answered" beside it.
- **"Waits for you" and the Inbox also work on a phone.** There the Inbox is the list. A press opens a thread on the whole screen, and an arrow leads back.
- **A question says what it stops:** the whole thread, a later piece of the work, or nothing yet. This decides whether the thread says "Blocked by you" or "Needs you".
- **Home gathers it for one Project.** What needs the person comes first, in one large block, and the first thing is open to answer. With nothing to do, the block is one line that says so. Below it stand the cards at work, the cards that come next, and what happened since the last visit.
- **Nothing goes out without a yes.** The person presses each merge. This is the default, and the person can loosen it. So it is not one of the rules under "Never".
- **What the agent decided by itself** is one line under the questions. It opens into a list, and the person can still change each entry.
- **What is done stays in reach.** With nothing left to do, the Inbox looks empty and calm.

![The Inbox, with what waits in two Projects](../mocks/factory-complete/pictures/inbox.png)

### Questions

A question is one of three types: one choice, several choices, or free words.

- **It brings what the person needs to decide.** The person has not seen the plan or the reports of the agent. So the background is in plain words, it names things and never an id, and it says what exists today and why the choice matters. Pictures and extra words stand above the question, so that the person reads them first.
- **A person who still does not understand asks back.** The answer is added above the question.
- **The answer that the agent recommends is marked,** when it recommends one.
- **A choice can carry what speaks for and against it.** That stays folded until the person opens it.
- **Answers are sent together.** The person picks first and then sends. The answers of one thread reach the agent in one batch, and until then each of them can be changed.

The picture shows the way of one question.

```mermaid
sequenceDiagram
    participant A as Agent
    participant L as Loom
    participant P as Person
    A->>L: ask, with a few fields and pointers
    L->>P: a card, with the context above the question
    P->>L: I do not understand
    L->>A: clarify
    A->>L: explain
    L->>P: the answer, added above the question
    P->>L: picks, then sends all answers of the thread
    L->>A: one short message with the answers
```

An [older mock](../mocks/factory-questions/) shows each type of question beside the call of the agent.

### Reviews

A guided review is a page that an agent builds. It shows what matters most, and only as much as the reader needs, so that the review goes faster.

![A guided review, with the change beside its explanation](../mocks/factory-complete/pictures/review.png)

- **A review is an answer too, and goes out with the others.** "Approve" or "Give feedback" marks it, and it can be changed until the person sends. A person who wants the agent to go on at once can turn this around for all their reviews. Then the press in the review sends it. A merge is no part of this: as long as it needs a yes, it has a press of its own.
- **The buttons follow the feedback.** With no feedback, a review shows only "Approve". With feedback, it shows "Give feedback" and "Approve with feedback". The second one approves the change as it is, and Loom keeps the feedback for later work.
- **A person can change how their reviews look and work,** by asking for it.
- **It has a review framework of its own.** It is not built with the Pane framework. What the Pane framework teaches will help its design.
- **A review can be built for a profile,** such as the owner of an API, or security. This matters most when several people take part.

### A quick question

A person can ask about the code without starting work. An agent reads and answers, and it changes nothing. One press makes the answer a thread.

## How it looks

Every product of Loom has the same look. It stands in the [Design System](../design-system/): one style file, one file that gives Mermaid diagrams the same look, one that draws the state circle, the icons and the letters, and a page that shows each part and says what it does, how it behaves and how it looks.

- **There are four themes:** Great grey owl, Tawny owl, Blue-green and Forest. Each has a light and a dark form.
- **Every product offers all four, and begins with one of its own.** The Software Factory begins with Great grey owl. So the person sees one Loom, and still knows which part of it they are in.
- **The person picks a theme under "You",** at the lower left, and light, dark or "As the computer". It holds in all their Projects.
- **On a phone a bar at the lower edge leads to the pages.** Inbox, Home, Board and Timeline are one press away, and the rest stands under "More". Inside a thread or a review the bar makes room for the field where the person writes.
- **Only what can be pressed looks like a button.** A button has a fill and soft corners. A status outside of a card has round ends, and is only read.

## Workflows

A workflow is a folder. It says how a thread runs: its phases with a guide for each, where it stops for the person, and what each phase hands over. A person can write one of their own.

Loom comes with three:

| Workflow | Phases |
| --- | --- |
| **Towpath** | Idea, Build, Verify, Ship |
| **bugfix** | Reproduce, Fix, Test, Ship |
| **research** | Question, Search, Report |

A thread can be made stricter than its Project at once. It is made looser only after a press of the person.

A thread may leave its path for a while, in any phase: to research a question, to explore, or to try something in a small experiment. It then returns to the place that it left.

## Never

No setting turns these rules off, and each one gets a test of its own.

| Rule | The test |
| --- | --- |
| No work is lost when an agent or the computer stops | Kill a sandbox in the middle of a step, and switch off the whole cluster. Each thread goes on, and at most one step is done again. |
| No agent sees anything of another Project | From a sandbox of one Project, try to reach the files, sandboxes, logins and record of another. |
| No secret stands in a message, a commit or a log | Search all of them, and the saved sandboxes, for marked secrets. |
| No thread stands still unnoticed | Stop an agent in every way there is. The thread shows it and comes into the Inbox. |
| No money is spent beyond the subscriptions without a yes | Let every account reach its limit. Nothing is called that costs money. |

## How it is built

![The parts of the Software Factory](../diagrams/components/software-factory.png)

Everything runs in one Kubernetes cluster. On one computer the cluster runs in Docker, and that is enough at first. A move to another cluster is then an install and a copy of the data.

| Part | What it does | What it never gets | When it fails |
| --- | --- | --- | --- |
| **Page** | Shows Loom, and keeps nothing | A login, the store | Reload it. Nothing is lost. |
| **Loom server** | Holds the rules, and writes into the store. Nothing else writes there. | A login | It starts again and reads the store. Until then the agents wait after their step. |
| **Supervisor,** at first a part of the server | Starts the sandboxes, puts them to sleep and wakes them. Sees a sandbox that died, a limit that is near, and a thread that stands still. | A login | As the server. When it is back, it looks at every sandbox. |
| **Store** | Holds the record and the state of every thread, and the documents. PostgreSQL and a place for files. | A login | Loom stops and says so. It comes back from the backup. |
| **Sandbox of a thread** | Claude Code, with its own copy of the repos on its own branch | A login, another Project, its own limits to change | A fresh agent goes on. At most the last step is done again. |
| **Sandbox of the editor,** one for each Project | The editor on the default branches | A login, another Project | It starts again. |
| **Sandbox of the GitHub sync,** one for each Project | Reads issues and pull requests, and writes what Loom says | The login itself | The board says since when it is not fresh. The agents go on. |
| **Gateway** | Adds the login to a call that leaves a sandbox | The store | Calls fail, the agents wait, and the threads show that something outside blocks them. |

The sandboxes and the gateway come from [Agent Substrate](https://github.com/agent-substrate/substrate), which runs agents in sandboxes on Kubernetes. A sandbox that waits is put to sleep and gives its memory back.

- **An agent begins its next step only when Loom has saved the last one.** A sandbox that dies loses what stood only in it. So a sleeping sandbox is a quick way to go on, and never the only copy.
- **Only the gateway holds logins,** also for the GitHub sync. So there is one place to guard, and one place to test.
- **Loom makes a backup of the store each hour,** in a folder outside the cluster that the person chooses. It is for the day when the whole cluster is deleted or a disk breaks. Then at most an hour is lost. A crash or a restart does not need it. The logins are not in it. Bringing the backup back is a test.
- **The server knows from the sandbox who speaks,** which Project and which thread. It does not take the word of an agent for it.
- **An agent can ask what is there in the world of its Project.** A Project can name a world of [Awareness](awareness.md). Its agents then ask the Map and the Handbook of that world through the gateway, and of no other world. A Project without one works as before.
- **The Project as files is a folder that Loom makes:** `repos/`, `threads/` and `documents/`. What an agent may do and spend does not stand in it, because an agent could change it there.

### Several Claude accounts

A Project can hold several Claude subscriptions of the person, which are called accounts here. Each thread uses one of them, so the work is spread over all. Loom suggests the one with the most left.

- **Loom asks the person at about 90% of a limit,** because at the limit itself the agent has stopped already. The person can change the number. The choices are to go on with another account, or to wait until the limit starts again.
- **It asks once for an account, and not once for each thread.** The answer holds for every thread that uses the account. The question says how many there are. It does not name those of another Project. Without an answer, all of them stand still at the limit. The question belongs to the account: when the thread that shows it is paused, dropped or moved, the next one shows it.
- **An answer moves only threads whose Project has the other account.** The others stay where they are. At the limit they stand still, say why, and go on when it starts again. The person can also give the Project another account.
- **The person can move a thread to another account at any time,** and chooses the account when work starts.
- **The session moves with the thread.** A session is the conversation of the agent, and it goes on under the other account. Each move is a line in the thread. When the other account cannot take the session, a fresh agent begins there, from the handoff and the record. Loom never tries to get past a refusal.
- **When no account can go on,** the thread waits until a limit starts again. An API key is the other way. It costs money and needs a yes.

## Feedback on each form of artifact

The person can give feedback on everything that an agent makes. How it is given depends on the form, which is what the thing is made of, such as text, a table or a video.

- **Text**, such as a Markdown file or code: a comment on the chosen words or lines.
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

## Notes on the way

A note is a candidate for an improvement that turns up while the work goes on. One example is a comment of the person on a message or on a document. The idea comes from Idea to Code.

- **An agent writes the notes.** It is the agent of the thread, or a second one that runs beside it and only looks for such candidates.
- **The notes wait for the end of the phase.** Then the person gets them as questions. These questions block nothing: the work goes on.
- **The person chooses one of three things for each note:** fix it now, keep it for later in the same thread, or keep it as debt.

## Debt

Debt is what the work found and did not fix. It is of every kind: technical, security, tests, documents and others. The debt system of Idea to Code is the model.

- **Where it comes from.** A check finds a smell or makes a suggestion that breaks no written rule. The work meets a problem that lies outside the change. The person keeps a finding or a note for later.
- **Debt never blocks.** It stops no thread and no phase.
- **One entry for each problem.** An entry holds its kind, one line of text, the place, one sentence on why, and where it was found: the time, the commit, the change, the check and the thread.
- **It belongs to the Project** and never stands in a repo. On the board an entry is an item of the type Debt.
- **An entry is open, picked, fixed or dropped.** A closed entry keeps its reason.
- **Only a person starts work on debt.** No thread picks up debt by itself.

The picture shows the life of one entry.

```mermaid
stateDiagram-v2
    [*] --> open: found and not fixed
    open --> picked: picked up
    picked --> open: work stopped
    picked --> fixed: the work is merged
    open --> dropped: the problem no longer stands
    fixed --> [*]
    dropped --> [*]
```

The work on debt has three steps.

- **Tidy** proposes which entries to close: an entry that repeats an older one, an entry whose place is gone or whose problem no longer stands, and a picked entry whose work is merged or stopped. The person confirms each close.
- **Sort** shows the open entries in groups: security first, then one group for each file. It stores no order and no priority.
- **Pick up** marks the chosen entries as picked for one piece of work, so that no other work takes them. A small pick becomes a fix by itself. A larger pick becomes the idea of a new thread.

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

- **Each decision is kept and can be read later**, for example by the next thread. In this way the product design, the architecture design and the program design of a Project get better all the time.
- **It runs in every phase.** A question of the agent is kept with its answer. What a person says without being asked, such as a like or a correction, is caught too. The notes above are a part of this.
- **Some of it is kept in the repo**, in files that are committed with the code: the glossary, the decision records and other documents in Markdown.
- **Some of it belongs to the Project**, and is never written into a repo, or should not be.

**Out of the loop** means outside a thread, after a review of the work.

- **It reads every kind of review:** the comments on a pull request, a guided review, and what Verify found.
- **It sorts each comment.** A comment that holds for one line only is fixed and not kept. A comment that would hold for the next change too is kept.
- **A person decides what a kept thing becomes.** Things that say the same are put together first.

Idea to Code names five things that a kept thing can become, each with what checks it: a requirement in a spec, which tests check; a decision record; a rule, which a model checks when it reads the work; a check, which is a program; and a term of the glossary.

A kept thing helps only when an agent reads it at the moment it applies: in the right phase, in the right role, or before it edits the file that the thing is about.

## Four levels of design

A feature is designed at four levels, from the outside in: Product design, Architecture design, Program design, and the order of the work. A level starts only when the level above has no open decision.

The picture shows the levels in their order.

```mermaid
flowchart TD
    P["Product design: what the change does for the one who uses it"] --> A["Architecture design: the parts, and where each is tested"]
    A --> G["Program design: a part, as its callers see it"]
    G --> S["The order of the work: slices and tests"]
    S --> B["Build, slice by slice"]
    G -.->|"a wrong decision is replaced at its own level"| A
    A -.-> P
```

### What each level holds

This is what Idea to Code does today.

**Product design: what the change does for the one who uses it.** The person decides, and every question of this level goes to them.

- What the change does, and what it leaves out.
- The requirements, each with scenarios that say when something happens and what follows.
- The critical behaviours: the few behaviours that must not fail, each with one criterion and one sentence of reason.
- Stories, where somebody sees the behaviour.
- The new terms of the Project.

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

**The order of the work: slices and tests.** The agent decides, and asks nothing.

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

- **A level reads the level above.** Architecture design gets the settled decisions of Product design, and Program design gets those of Architecture design.
- **The build follows the slices.** It builds them in order, one at a time, each with its tests first.
- **A level reads the lasting files that concern it.** Architecture design reads the test strategy document. Program design reads the written rules first, and asks only what no rule settles.
- **A writer of the build gets a brief and nothing else.** A writer is a fresh agent. The test writer gets its slice, the full text of the scenarios that the slice makes true, the blocks of the interface sheet for its seams, and the decisions. The code writer gets the tests, the names of the interface sheet, the glossary and the decisions.
- **An answer of the person binds a writer.** A choice of the agent is a default: a writer may leave it, and says why.
- **Verify holds the code against it.** One reader holds the code against each answer of the person, and another holds it against the written standards.
- **The review opens with the weak points:** the choices that the agent is least sure of, then the critical behaviours.

### Where the Software Factory keeps it

Where a thing is kept follows how far it reaches and how long it lives.

```mermaid
flowchart LR
    subgraph PJ["The Project"]
        PD["The product design of a feature"]
        CT["The contracts between the repos"]
        JR["The record: questions, answers, decisions"]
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

- **The Project holds what spans repos, and the record of the work:** the product design of a feature, the contracts between the repos, and every question, answer and decision.
- **A repo holds what its code must stay true to:** the specs, the glossary, the decision records, the standards and the test strategy. They travel with the code, they are reviewed in the pull request, and a tool that knows nothing of the Software Factory can read them.
- **One place is the source, and the other holds a print**, as `decisions.md` is a print of the log. Then the two places cannot drift apart.
- **So the levels lean two ways.** Product design leans to the Project. Program design leans to the repo. Architecture design is in both: between the repos it belongs to the Project, and inside a repo it belongs to the repo. The slices belong to their change, in its repo.

## The first version

The first step is one thread that goes from its card to a merge. The first version is good enough when one real Project ran only in Loom for two weeks.

These things come later:

- **Several people,** and what comes with them: who takes part in what, and a review for each profile.
- **Other agents than Claude Code,** and much later an agent of Loom's own on the Loom engine.
- **Operations:** what happens to the software after the merge.
- **A screen for all artifacts of a Project.** It hangs on the design of the store. Documents show in their thread.
- **Rules of the person's own on the board,** such as "when this happens, move the card".
- **The board on a phone.** "Waits for you" and the Inbox work there from the start.
- **One thread that leads others.** At first, large work is several threads with lines between them, which say who waits for whom. The section below is the first picture of more.

### Later: a thread that follows several changes

This is a first picture. Nothing in it is decided.

A large feature in a Project of about ten repos needs work in many of them. Then one thread could follow several changes. A change lives in one repo, and one repo can have several.

```mermaid
flowchart LR
    D["The design of the whole: contracts, and the repos in order"] --> G{"The person approves the split"}
    G --> C1["Change 1 in repo A"]
    G --> C2["Change 2 in repo B"]
    G --> C4["Change 4 in repo A"]
    C1 --> C3["Change 3 in repo C"]
    C2 --> C3
    C3 --> W["The check of the whole"]
    C4 --> W
```

- **The thread designs the whole first:** the contracts between the repos, the repos that change in the order of their merges, and the repos that are left alone, each with a reason.
- **Then it splits.** The person approves the design and the split before any change starts.
- **Each change runs apart from the thread.** It gets the part of the design for its repo, the contracts that it must keep, and pointers. It reports back with its pull request and a short summary. So the thread never holds the code of ten repos.
- **The order follows the contracts.** A change that others build on goes first. Changes that do not depend on each other run at the same time. A change may be built against a written contract before the other side is merged, but it does not ship before it.
- **A contract that turns out wrong goes back to the thread.** The thread writes a new version of the design, and Loom can tell which changes were built on the old one.
- **The thread ends with a check of the whole:** the changes together, in a system that runs them all.

Still open in this picture: whether a change is a thread of its own, how many changes run at the same time, who reviews what, and what happens when some are merged and a later one fails.

## Open questions

The [list of deep dives](../deep-dives.md) holds these and more. The rest hangs on the first four.

- **The store: the artifact system and a journal.** What the artifact system takes on, what holds messages, questions and decisions, and how the two fit together.
- **The definition of a workflow:** its exact form, the fields of the handoff, and whether a thread also shows the parts of a phase, as a checklist.
- **The sandbox of Claude Code:** what it may reach, which tools the agent gets, and how tests run in it that start containers of their own.
- **Secrets:** how they are stored, how an agent uses one that it never sees, and in whose name Loom writes on GitHub.
- **What a fresh agent at every phase costs,** how much it reads when it begins, and whether the handoff carries enough. If it does not, a fresh agent takes over only when it must, and the handoff stays.
- **A question that is open in two places,** such as the computer and the phone: what the second one shows when the first one has answered.
- **What a person sets for themselves,** outside the Projects. When a review goes out and which theme Loom shows are the first such settings.
- **How much works on a phone.** The Inbox and "Waits for you" do. Reading a plan there and approving it is not designed.
- **How well an agent estimates each phase.** The way of a thread needs it, and nobody has tried it. When the estimates are bad, the way shows the phases without minutes.
- **What the wait costs** when an agent begins its next step only after the last one is saved.
- **The tests of the Software Factory itself,** with agents that try each part of a screen against its written description.
- **How the context of a question is made,** and how much of it is enough.
- **A message that asks for nothing,** such as a report: how the person sees that it is new.
- **A side step that comes back:** work that leaves a thread to build or fix one thing, gets only the context that it needs, and returns.
- **How improvement in the loop and out of the loop meets** the lessons, the recall and the Lab of Loom.
- **A running site as something to give feedback on.**
- **How a change in one repo is kept:** which place is the source for its product design, and what the repo holds when people also work on it without the Software Factory.
