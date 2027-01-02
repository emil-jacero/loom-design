# What the Integration Platform asks of the engine

This document gathers, in one list, everything that the design of the Integration Platform needs from the Loom engine. A shorter list at the end holds what [Awareness](awareness.md) needs. Each need names the document it comes from. The list is meant to be held against the roadmap of the engine.

The needs come from [the walk-through](walkthrough-advisories.md), [the Platform service](platform-service.md), [the Pane](pane.md), [artifacts](artifacts.md), [automation](automation.md) and [Messages](messages.md).

## How to read the lists

The column "Today" says what [loom-engine](https://github.com/emil-jacero/loom-engine) offers now.

| Word | Meaning |
| --- | --- |
| Yes | The `loom` command offers it. |
| Partly | The command offers a part of it, and the row says which. |
| Planned | The roadmap or the design of the engine names it, and it is not built. |
| Not found | It is not in what was read. |

What was read: the usage text of the `loom` command in its source, the flags of its feedback commands, the README, `docs/design.md` and `docs/roadmap.md`. The code of the kernel was not read, so "Not found" means not found in those places.

## The first need: a way in for a program

Today the engine is a command that one person runs on one computer. It reads and writes a local store. The Platform service is a program, and it needs a way to call the engine: to start a run, to read an artifact, to pass on an answer.

| Need | From | Today |
| --- | --- | --- |
| A way for another program to call the engine | [Platform service](platform-service.md) | Planned: milestone 10. Today the `loom` command only. `loom serve` advances runs and offers no way in. |

Every need below assumes this one.

## Starting runs

| Need | From | Today |
| --- | --- | --- |
| Start a run of a workflow with given inputs | [Automation](automation.md) | Yes: `loom start` |
| Start a run of a chosen version of a workflow | [Automation](automation.md) | Partly: a run pins the workflow as it is when the run starts. No way to choose an earlier version was found. |
| Keep the content of an event as a capture when a run starts | [Walk-through](walkthrough-advisories.md), step 2 | Not found |
| Refuse a second start with the same key | Walk-through, step 2 | Not found |
| Record what started a run | Walk-through, setup and step 7 | Not found |
| Give an artifact a name that comes from the event, so that one advisory is one artifact | Walk-through, step 3 | Partly: a run can bind a slot to a name that has no revision yet. |
| A budget over many runs, and a clear answer when it is used up | Walk-through, step 2 | Planned: a budget for each project, milestone 11 |
| A run that starts one child run for each item | Walk-through, step 7 | Planned: the design has child runs. Not checked whether they are built. |

## Artifacts

| Need | From | Today |
| --- | --- | --- |
| Read a revision of an artifact, and list its revisions | [The Pane](pane.md) | Yes: `loom artifact show` and `loom artifact list` |
| Take a new revision that a person wrote | The Pane | Yes: `loom artifact edit` |
| A kind for each artifact, said by the step that writes it | The Pane | Planned in part: milestone 4 gives each artifact an open set of facts, and a workflow can add its own. A kind could be such a fact. |
| Fields of a kind that the workflow declares, and that the engine can read | The Pane | Partly: a workflow declares the fields that a person can correct. No way to read the value of a field was found. |
| Answer a rule: the newest revision of every artifact of a kind, filtered and sorted by facts and by declared fields | The Pane | Not found: `loom artifact list` lists the project artifacts by name. |
| One link for each artifact, so that a message can name it | The Pane, feedback | Planned: milestone 4 gives each artifact one URL. |
| A capture: a copy of outside data, kept as an artifact when a run read it | [Artifacts](artifacts.md) | Open in the roadmap: milestone 4 lists "what a revision holds when the thing lives outside Loom" as a point to settle. A capture is this design's answer. |
| A step that reads an artifact that is not text, such as a picture or a video | [Artifacts](artifacts.md) | Planned: a person can add any file since the first change of milestone 4, and the files of a git commit or an OCI artifact for a step wait for a workflow that needs them. A step can read only text today. |
| A step that hands over an artifact that is not text | [Artifacts](artifacts.md) | Planned: the fourth change of milestone 4. Today a step hands over its artifacts as text. |
| A set of files that belong together, as one artifact | [Artifacts](artifacts.md) | Not found: a revision holds one file, by the code of 2026-12-22. |
| An artifact that a person approves at a gate before it is used, such as a template | The Pane | Planned: in the design, an approved gate seals the artifacts it approved. Not checked whether it is built. |

## Gates and feedback

| Need | From | Today |
| --- | --- | --- |
| A gate says what it means when the person skips it | [Messages](messages.md#when-an-automation-asks) | Not found: a gate names its answers, and nothing about a skip |
| Answer a gate, with feedback | The Pane | Yes: `loom answer` |
| Feedback on a part of an artifact: a comment or a correction, with a reason | The Pane | Yes: `loom feedback comment` and `loom feedback correct`, with a reason and the part it is about |
| A workflow declares the feedback that its artifacts take | The Pane | Yes for fields: `loom feedback fields` lists the fields, the ratings and the scopes that a workflow declares. Not found for a template. |
| List the open gates of a project | The Pane | Partly: `loom status` lists every run with its status, and a waiting run has an open gate. |
| Say who a gate goes to | The Pane | Planned: the design sends a gate to a role in the project. |
| Give the corrections of a revision together with it | The Pane | Partly: `loom feedback list` lists the records of one run, not of one artifact. |
| Feedback that points to an artifact or to an outside link | The Pane | Not found |

## News

| Need | From | Today |
| --- | --- | --- |
| Tell when a run changes state, a gate opens or a revision is written | [Platform service](platform-service.md) | Planned: milestone 10. Not found today. The design sends the journal to outside tools for reading runs, which was not checked as a way to get news. |

## What waits for research

These needs are not settled, because the question behind each one is on [the list of deep dives](../deep-dives.md).

| Need | The question behind it |
| --- | --- |
| A short outside call that is not a run, with the sandbox and a limit on cost | Plain Go or Dagger for the work outside a run |
| Keep an automation as an artifact with revisions | How an automation is built and kept |
| One door for every outside call, which adds the credential | The gateway and secrets. The roadmap of the engine now holds them as milestone 5. The design, with its own list of needs, is in [Identity and the gateway](identity-and-the-gateway.md). |
| Serve the view tools to the agents of a workflow | How the view tools are built |

## What the Integration Platform does not ask

The engine needs no clock, no open door to the outside for events, no screens, and no way to send messages to people. The Platform service does the first three, and hands an open gate to [Messages](messages.md), which reaches the person.

## What Awareness asks

[Awareness](awareness.md) is a part of its own beside the engine. It needs little from it. Some of it is planned in a milestone already, and the rest stands in none.

| Need | From | Today |
| --- | --- | --- |
| The gateway for a collector, for the Handbook when it reads its repos, and for the copy when it goes out. They are no steps and run all day | [The Map](map.md#the-way-through-the-gateway), [the Handbook](handbook.md#where-the-texts-stand) | Not found. The same need as that of a trigger, milestone 11 |
| A grant that holds acts of reading only, and a connector that tells reading from changing | [The Map](map.md#the-way-through-the-gateway) | Planned: milestone 5 has grants and a first connector |
| A record of the calls of a collector, without their replies | [Identity and the gateway](identity-and-the-gateway.md#callers-that-are-no-steps) | Not found |
| A grant for a step that names a world, and the question as a call through the gateway | [Identity and the gateway](identity-and-the-gateway.md#asking-the-map) | Not found |
| The answer of the Map kept as a capture of the run | [Artifacts](artifacts.md#outside-data) | Planned: the capture of the gateway |
| A run says which world and which areas it is about | [Walk-through of the forge](walkthrough-forge.md), step 1 | Not found |
| The overview of these areas in the context of a step, before its first question | [Awareness](awareness.md#one-question-one-answer), and walk-through of the forge, step 1 | Not found. Today a step gets what its workflow names |
| The leave to propose a text of the Handbook, in a repo that nobody named before the run | Walk-through of the forge, step 4 | Not found. How it should be given is [open](handbook.md#open-questions) |
| The yes of a person to one change, when no run waits for it | Walk-through of the forge, step 5 | Not found: a gate belongs to a run. Who merges then is [open](handbook.md#open-questions) |
| A step leaves a note of use when it has followed a procedure | [The Handbook](handbook.md#notes-of-use) | Not found |

## Where the documents of the engine differ

These are differences in words and in design between `docs/design.md` and `docs/roadmap.md` of the engine and this repo. None is a need. Each needs a decision on which side changes.

| In the engine's documents | In this design |
| --- | --- |
| "Source": the Catalog holds every versioned Source, and a workflow takes in advisories from a Source. | No bare "Source". An event trigger takes outside events, and a live data source feeds the Pane. |
| `loom-platform` and `loom-frontend` are components that every product shares. | The Platform service and the Pane are parts of the Integration Platform. |
| "A workflow step fills a view by picking a template and a slot from the ones it is granted; it never arranges the layout." | An agent creates and maintains templates and arranges the panels of a view. It never places a single card: the rule of a panel chooses. |
| "Live data is never stored as truth. It is fetched at read time" (`docs/data.md`). Service health and permissions are examples of live data there. | Live data for the Pane is still not stored. The Map stores what the outside systems show, with its source, its age and its past, and says that it is what was seen and not what is true now. |
| A URL is a storage kind of milestone 4. | A URL is not an artifact, because what is behind it can change. The capture of what it showed is the artifact. |

## Open questions

- In which order should the engine take these needs up? Settled on 2026-12-20: the way in and the news are milestone 10 of its roadmap, the gateway and secrets are milestone 5, and the rest falls under milestone 4 (artifacts) and milestone 11 (automations and the Pane).
- Loom is built for one person first, and milestone 11 builds automations and the Pane for one person. Which of the other needs does one person working alone have too?
