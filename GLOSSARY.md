# Loom design

The design of Loom as a whole: the Loom engine, the products beside it, and how their parts fit together. This glossary holds the words that the documents and diagrams of this repo use with one meaning. The words of the engine itself, such as run, workflow, step and gate, are in the glossary of [loom-engine](https://github.com/emil-jacero/loom-engine).

## Language

### Parts of Loom

**Loom**:
The whole: the Loom engine, the Lab, Awareness, Messages, and the products, which are the Integration Platform and the Software Factory.
_Avoid_: Loom Platform, AI platform

**Loom engine**:
The part that defines and runs workflows and records every run. The Integration Platform is built on it.
_Avoid_: Framework, runtime, kernel

**Integration Platform**:
The product that starts runs on a schedule or on an outside event, and shows the results to people.
_Avoid_: Frontend, portal

**Platform service**:
The one part of the Integration Platform that is always on. It keeps time and listens for the triggers, fetches for the live data sources, serves the Pane, and hands each open gate to Messages.
_Avoid_: Platform, loom-platform, server, backend

**Software Factory**:
The product that takes an idea to merged code in a Project, with agents that do the work and a person who decides. It runs on Kubernetes and has a store of its own, so it is not built on the Loom engine. Its design is in [the Software Factory document](docs/software-factory.md).
_Avoid_: Software Factory Platform, Development Platform

**Lab**:
The part that improves workflows offline, from recorded runs.
_Avoid_: Playground, test bench

**Awareness**:
The part that knows the world that agents and people work in. It has two halves, the Map and the Handbook, and gives one answer from both. The engine and the products ask it.
_Avoid_: Knowledge base, context, inventory

**Insight**:
The part of the Lab that reads past runs to find what went well and what went badly.
_Avoid_: Analytics, monitoring

**Experiment**:
The part of the Lab that replays recorded runs with a change, and scores the result against the feedback.
_Avoid_: Test, trial, benchmark

**Messages**:
The part that carries what agents ask and tell a person, and what the person answers. It checks each request, keeps the record of it, and hands the answer back. Both products send into it. Its screen is the Inbox. Its design is in [the document about messages](docs/messages.md).
_Avoid_: Message system, notifications, mailbox

### Who takes part

**Person**:
A human who takes part in Loom: one who reads views, answers at gates and gives feedback. The plural is people.
_Avoid_: User, human, operator

### Look and feel

**Design System**:
How every product of Loom looks and behaves: one style file, one file that gives Mermaid diagrams the same look, one that draws the state circle, the icons and the letters, and a page that describes each part. It stands in the folder [design-system](design-system/). What a view of the Pane is built from is the Pane framework.
_Avoid_: Style guide, component library

**Theme**:
One set of colours of the Design System, with a light and a dark form. Every product offers all of them, and begins with one of its own.
_Avoid_: Skin, palette, colour scheme

### Pane

**Pane**:
The screen of the Integration Platform, where people and agents meet. It shows views.
_Avoid_: Frontend, dashboard, single pane of glass

**View**:
An arrangement of panels for one purpose.
_Avoid_: Page, dashboard, screen

**Panel**:
A group of cards that one rule chose. The rule chooses and sorts artifacts by their kind, by facts about them, and by the fields that their workflow declares. Or it names one question to the Map.
_Avoid_: Section, widget, list

**Card**:
One drawn item in a panel. It shows one revision of an artifact, live data, or the answer to one question to the Map. In the Inbox, a card shows one request.
_Avoid_: Tile, widget

**Live card**:
A card that shows live data. It is marked as live, and it takes no feedback.
_Avoid_: Widget, stream card

**Pane framework**:
The building blocks and rules for views, panels and cards: how they are written, arranged, changed and read. The platform owns it.
_Avoid_: Framework, design system, component library

**View tools**:
The tools through which an agent of a workflow uses the Pane framework. With them it creates and maintains templates and arranges the panels of a view.
_Avoid_: Pane tools, UI tools

**Template**:
A narrower version of the Pane framework that serves one purpose, for a card, a panel or a view. A workflow creates and maintains it. It is an artifact, and a person approves it before a view can use it.
_Avoid_: Card kind, card type, component

**Layout**:
The arrangement of the panels and cards of one view. A layout is an artifact.
_Avoid_: Configuration, design

### Awareness

**World**:
All the infrastructure and software that belong together, such as the network of a home, a company or one of its customers. It is closed to every other world. The "outside world" of the diagrams is something else: every system that Loom does not own.
_Avoid_: Environment, tenant, estate

**Map**:
The half of Awareness that holds what the outside systems of a world can be asked: things, the links between them, and their past. Each fact says from where it is and when it was last seen. Only collectors bring facts into it.
_Avoid_: Inventory, CMDB, graph, catalog

**Handbook**:
The half of Awareness that holds what only a person can say about a world. It is made of small texts of five kinds: short names, rules, reasons, procedures and traps. They stand in git, and a merge by a person is the yes.
_Avoid_: Wiki, runbook, documentation

**Handbook repo**:
The one repo of a world for the texts that belong to no other repo, such as those about a group of things or about the whole world.
_Avoid_: Docs repo, wiki

**Rule**:
A text of the Handbook that says what must be so, or must never be done. It is a text and no lock: what an agent can do is decided by its grants. The rule of a [panel](#pane) is something else: it chooses which cards the panel shows.
_Avoid_: Policy, constraint, guardrail

**Reason**:
A text of the Handbook that says why something is as it is, or what it is for. "On purpose" is enough. A reason that allows something to break a rule names that rule. It says what holds now, and a decision record says why something was chosen on a day.
_Avoid_: Rationale, decision

**Procedure**:
A text of the Handbook that says how something is done safely, from the first step to the last. It shows when it last worked.
_Avoid_: Runbook, playbook, how-to

**Trap**:
A text of the Handbook about something that surprised somebody in this world, and that no system tells. When it is about a program, it says on which version it was seen.
_Avoid_: Gotcha, known issue, lesson

**Note of use**:
What somebody says who has followed a procedure: that it worked, or that it was wrong. It is kept in Awareness and not in git. What was wrong stands in the proposal of a better text.
_Avoid_: Feedback, review, rating

**Thing**:
One entry of the Map: a server, an app, a volume, an address, a name in DNS. It has a kind and fields.
_Avoid_: Asset, entity, node, object

**Link**:
How two things of the Map hang together, such as "runs on". It has a kind too. A link in a text, which leads to a page, is an ordinary link.
_Avoid_: Edge, relation, relationship

**Collector**:
The code that reads one kind of outside system and turns what it shows into things and links. It reads through the gateway, and only reads. It is not the connector, which says which act a call is, and not a live data source, whose data is not stored.
_Avoid_: Scanner, crawler, importer, sync

**Look**:
One time that a collector reads its system. It says when, from which place, and whether it could see everything. "Gone" is said only after a complete look, or when a person ends a doubt. The look of a product, which the Design System gives it, is the ordinary word.
_Avoid_: Scan, sync, poll

**Short name**:
What people call a thing that matters, such as "the forge", with the query that finds it. It can join two entries that are one thing. It stands in the Handbook and goes on when the thing moves. Every other thing has the name of its place.
_Avoid_: Alias, label, tag

**Area**:
The part of a world that some work is about. It is what hangs on a short name, or what a query finds that the owner wrote for it. An agent begins there, and may ask for the rest of the world.
_Avoid_: Scope, project, zone

**Helper**:
A question to the Map with a name and with blanks to fill in, such as "what changed". It shows the query behind it, when there is one.
_Avoid_: Tool, macro, saved query

### Messages

**Inbox**:
The one screen where a person sees what agents ask and tell, from all of Loom. It has two modes: "Needs you" holds every open request and carries the number of those that the person can answer now, and "For you" holds news, notes, and threads that stand still for a reason that the person cannot change.
_Avoid_: Queue, notification centre

**Request**:
What an agent asks of a person: an answer, a pick between designs, a review, a merge, work by hand, a command, a secret or a leave. It is "Blocked by you" when the agent stands still until the person answers, and "Waits for you" when the agent goes on for now.
_Avoid_: Prompt, ticket, action item

**Leave**:
The permission of a person for one act of an agent, for once, for this thread or run, or always in this Project. Loom keeps it as a grant. On a card the word is "permission", and there it also stands for a review, a merge and a command.
_Avoid_: Approval

**News**:
A message that tells what happened and asks for nothing. The web API of the engine also calls its stream of events news.
_Avoid_: Update, notification, report

**Note**:
A small improvement that came up on the way and was not made. The person chooses whether it is fixed now, later in the same thread, or kept as debt. The words that a person adds to an answer are a note too, in the ordinary sense.
_Avoid_: Idea, suggestion, finding

### Automation

**Automation**:
A binding of one or more triggers to a workflow version, with the inputs and the budget of the run. It starts a run when one of its triggers fires.
_Avoid_: Job, pipeline, schedule

**Trigger**:
The part of an automation that decides when a run starts.
_Avoid_: Hook, listener

**Schedule trigger**:
A trigger that fires when a set time comes.
_Avoid_: Cron, timer

**Event trigger**:
A trigger that fires when something happens outside Loom.
_Avoid_: Source, webhook, listener

### Identity and the gateway

**Actor**:
Anything that can act: a person, a launch of a step, an automation, a live data source, a collector, Awareness when it writes the copy of the Map or reads the texts of the Handbook, or a program outside Loom. A model is no actor, because every act goes through the launch that called it.
_Avoid_: Principal, subject, agent identity

**Chain**:
The line from one call up to the one who started the work. It answers the question "for whom", and the engine keeps it in the record.
_Avoid_: Delegation, impersonation

**Gateway**:
The one door for every call that leaves the engine, the Integration Platform and Awareness. It checks the grant, adds the credential and records the call. The Software Factory has a gateway of its own, for every call that leaves a sandbox.
_Avoid_: Proxy, egress gateway, outside door

**Connector**:
The code that knows one kind of outside system, such as a git forge, and says which act a call is.
_Avoid_: Integration, plugin, adapter

**Connection**:
One account at an outside system that a person has connected: its connector, its hosts, and where its credential is found.
_Avoid_: Integration, account link

**Grant**:
What an actor may do: through which connection, which acts, on what, and until when. It is set before a run, or by the answer of a gate.
_Avoid_: Permission, scope, role

**Credential**:
A secret that an outside system accepts, such as an API key or an access token. A step never holds one. The documents of the Software Factory call it a login.
_Avoid_: Key, password

### Software Factory

These words belong to the Software Factory. Some of them mean something else in the engine or in the Pane, and their entries say so.

**Project**:
The place that holds everything that agents may work on and use: repos, documents, secrets, Claude accounts, threads and sessions. It is a tenant: nothing of one Project can be seen from another. With a capital letter it is always this one, and not the project of the engine.
_Avoid_: Workspace, tenant, space

**Item**:
A piece of work on the board of a Project: an issue of one of its repos, or a draft that exists only in Loom. The board shows it as a card, and a press on it opens its panel. This card and this panel are not the ones of the Pane.
_Avoid_: Task, ticket, issue

**Thread**:
What tracks one item from start to finish. It holds a record and a state, and it outlives every agent that works in it.
_Avoid_: Session, conversation, chat, run

**Way of a thread**:
The picture of a thread in time: one part for each phase, with the time that is used, the time that is estimated, and the places where the person is needed.
_Avoid_: Progress bar, timeline

**Workflow of the Software Factory**:
A folder that says how a thread runs: its phases, where it stops for the person, and what each phase hands over. A workflow of the engine is something else: a flow of steps that the engine runs.
_Avoid_: Process, template, flow

**Record**:
All that a thread leaves for a person to read: its messages, questions, decisions and documents.
_Avoid_: History, log

**State**:
The structured facts of a thread, kept beside its record: its phase, its status, its branch, its sandbox and its handoffs. The state of a thing in the Map is the ordinary word.
_Avoid_: Metadata, status

**Store**:
Where the Software Factory keeps the state of every thread, and the documents. The messages and the answers stand in Messages. It belongs to the Software Factory, and not to the engine.
_Avoid_: Database, backend

**Backup**:
A copy of the store and of the record of Messages in a folder outside the cluster, made each hour. Loom needs it only when the cluster or its disk is gone. The backup of an app that the Map shows is the ordinary word.
_Avoid_: Hourly copy, snapshot

**Handoff**:
What a phase gives to the fresh agent of the next one. It is a set of fields, and none of them may be empty. The last phase hands over to the Project.
_Avoid_: Summary, briefing

**Sandbox**:
The closed place where one agent works, with its own copy of the repos and with no login. The engine uses the word for the same idea: there it is the closed place of one step.
_Avoid_: Box, container, pod

**Step of an agent**:
One thing that an agent does, such as a change of a file or a run of the tests. Loom saves it before the next one begins. A step of the engine is something else: a part of a workflow.
_Avoid_: Action, turn

### Data

**Artifact**:
A named piece of work that a step or a person wrote. It has a name that is unique in the project, and a list of revisions.
_Avoid_: File, output, document

**Revision**:
One state of an artifact. It never changes, and it records who made it and why.
_Avoid_: Version, snapshot

**Kind**:
What something is, out of a list that was set before. An artifact has a kind, such as the score of an advisory: a step says it when it writes the artifact, and the workflow declares it. A thing in the Map has one too, such as an app: its collector declares it. A text of the Handbook is of one of five kinds, which are fixed and have no fields.
_Avoid_: Type, class, schema

**Form**:
What an artifact is made of, such as text, a table, a picture or a video. The form decides how it is shown, and which part of it a comment can point at. It is not the kind: a score of an advisory can have the form of a table.
_Avoid_: Format, media type, file type

**Capture**:
A copy of outside data as it was at one moment, kept as an artifact when a run read it.
_Avoid_: Snapshot, cache, download

**Live data**:
Outside data, shown as it is at this moment. It is not an artifact.
_Avoid_: Stream, real-time data

**Live data source**:
The part of the Integration Platform that fetches live data from one outside system and hands it to the Pane. A workflow can write one, and what it wrote is an artifact.
_Avoid_: Source, tool, integration, feed

### Feedback loop

**Feedback**:
A verdict, a rating, a correction or a comment that a person gives on an artifact, or on one part of it.
_Avoid_: Review, annotation

**Feedback store**:
The place where every piece of feedback is kept, exactly as it was given. A record in it is never edited.
_Avoid_: Feedback ledger, feedback log

**Distiller**:
A workflow that turns feedback into lessons.
_Avoid_: Summarizer

**Lesson**:
One thing learned from feedback: what was observed, why, and a text for later runs. A lesson says to change a thing or to keep it.
_Avoid_: Problem, feedback item, entry, statement

**Recall**:
The lessons that a run reads. Recall is an artifact that is shared across runs, and each new set of lessons is a new revision of it.
_Avoid_: Memory, knowledge base
