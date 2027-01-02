# Walk-through: security advisories

This document tests the design with one real case. It follows the case through every part, from the outside event to the lesson that a later run uses. At each step it says which part carries the step, and whether the design holds there.

The words are in the [glossary](../GLOSSARY.md). The picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

## The case

A team wants every new security advisory scored against its own context, and wants the scored advisories in one view, in order of severity. A person corrects a score that is wrong, and later scores get better from it. The same view shows the current health of the team's services.

The case comes from [loom-engine](https://github.com/emil-jacero/loom-engine): milestone 11 in `docs/roadmap.md`, and the example of a view in `docs/design.md`. The engine already has a workflow that rates the severity of one advisory.

```mermaid
sequenceDiagram
    participant O as Outside world
    participant T as Event trigger
    participant E as Engine (run)
    participant P as Pane
    participant H as Person
    O->>T: a new advisory
    T->>E: starts a run, with the advisory
    E->>O: reads what the team runs
    E->>E: writes the score, an artifact
    E->>P: the score, and an open gate
    O-->>P: service health, live
    P->>H: the view
    H->>P: a correction, with its reason
    P->>E: feedback
    E->>E: distiller writes a lesson
    Note over E: the next run recalls the lesson
```

Each step below ends with one of three verdicts:

- **Holds:** a part of the design carries the step.
- **Holds, research open:** a part carries it, but that part is only a research idea so far.
- **Hole:** no part carries it.

## Setup, before the first advisory

A person sets up three things: an automation, a view and a live data source.

- **The automation** binds an event trigger ("a new advisory is published") to a version of the scoring workflow, with the inputs and the budget of a run.
- **The view** has one panel for the scored advisories and one live card for the health of the services.
- **The live data source** fetches the health of the services from the team's monitoring system.

**Verdict: hole.** The design says what each of the three is. It does not say where an automation is kept. An automation changes over time, for example when it moves to a better workflow version, and a run should record which state of the automation started it. The layout of a view is an artifact with revisions. An automation has no such rule yet.

## Step 1: an advisory is published

The event trigger must notice the new advisory.

Some outside systems send an event when something happens. Many do not: a feed of advisories is usually read by asking it "what is new since last time?". I did not check the real feeds for this document. If the feed must be asked, the event trigger is a clock, a check and a memory of the last item it saw.

**Verdict: hole.** Three things are missing.

- **Something that keeps running.** A trigger waits or asks for as long as its automation exists. No part of the design runs between runs.
- **Memory for a trigger.** The trigger must remember what it has already seen. The design gives a trigger no memory.
- **A door for its outside calls.** The gateway is drawn for the outside calls of a step. A trigger is not a step, so its calls go around the gateway, with no credential and no limit from it.

## Step 2: the trigger starts a run

The trigger hands the advisory to the engine and starts one run for it.

The engine can start a run today. The advisory is outside data that the run reads, so by the rule in [artifacts](artifacts.md) it is kept as a capture. The trigger sits outside the engine, and the engine keeps the artifacts. The door that starts a run must therefore take the content of the event and keep it as a capture, with where it came from and when.

**Verdict: holds, with three gaps at the door.**

- **The same advisory arrives twice.** The door needs a key for each event, so that a second start with the same key is refused. The digest of the capture can be that key. An advisory that was changed by its publisher has a new digest, so it starts a new run, which is the wanted result.
- **Many advisories arrive at once.** A budget for one run does not limit a hundred runs. The engine's design plans a budget for each project. When that budget is used up, the events must wait somewhere. That is a second kind of memory for the trigger.
- **The engine is down.** The events must wait then too.

## Step 3: the run scores the advisory

The run rates the advisory. It reads what the team runs, from an inventory system, to say which services are affected. It writes the score as an artifact, with the reason. A program decides whether the score needs a person. If it does, the run waits at a gate.

- **Recall, gates, the journal and the budget** exist in the engine.
- **What the team runs** is what [the Map](map.md) knows, since Awareness was designed on 2026-12-31. The step can ask it in place of an inventory system.
- **The read of the inventory** is an outside call of a step. It goes through the gateway, which adds the credential and can make the capture.

**Verdict: holds, research open.** The gateway and the secrets are research. Until they exist, a tool makes its own capture and holds its own credential, as the engine does today.

Two smaller points showed up here.

- **One artifact for each advisory.** The score of an advisory should be one artifact with revisions, so that a changed advisory gives revision 2 of the same artifact. The name of that artifact comes from the event. The automation therefore needs a rule that makes artifact names from the content of an event. I did not check whether the engine can create an artifact with such a name when a run starts.
- **A person is not told.** A gate that waits is shown on the Pane, but nobody watches the Pane all day. The design had no part that tells a person that a gate is open. Since then it has one: [Messages](messages.md).

## Step 4: the score appears in a view

The panel shows every scored advisory, ordered by severity. The live card next to it shows the health of the services.

**Verdict: hole, and it is the largest one for the Pane.** In the design, a card shows one revision of one artifact. This panel shows many artifacts at once: one for each advisory, sorted by a value inside each of them, and filtered to the ones that still matter. Three things follow.

- **A card for many artifacts.** The Pane needs a card that shows a set of artifacts, such as "the newest revision of every score", and not one fixed revision. What it shows changes whenever a run writes. Each row is still one revision, so feedback on a row works as designed.
- **Artifacts with a kind and with fields.** To collect "every score" and sort by severity, the engine must know that an artifact is a score, and must be able to read the severity inside it. Today the engine lists artifacts by name.
- **News from the engine.** The Pane must learn that a run wrote a new revision or opened a gate. Without that, the Pane has to ask the engine again and again.

The live card holds, with the question that [artifacts](artifacts.md) already lists: what fetches the health data when no run is running? It is the same missing part as in step 1.

One more point: which advisories "still matter"? An advisory that the team has dealt with should leave the list. Nothing in the design changes the state of an item after its run has ended.

## Step 5: a person corrects a score

A person reads a row, sees that "moderate" is wrong, and corrects it to "important", with the reason.

The engine stores a correction as feedback: the new value, the reason, and the revision it is about. The record is never edited, and the artifact does not change.

**Verdict: holds, with one rule missing for the Pane.** The person expects the row to show "important" at once and to move up in the list. The artifact still says "moderate". The Pane needs a rule: a row shows the corrected value where a correction exists, marks it as corrected, and sorts by it.

## Step 6: a later run uses the correction

The distiller turns the correction into a lesson. Recall puts the lesson into the context of the next runs of this workflow.

**Verdict: holds.** This is the feedback loop of the engine, and its second milestone tested it on this very workflow.

## Step 7: the context changes

A week later the team upgrades a service, so an old score is out of date. Or the Lab finds a better version of the workflow.

- **Scoring again.** A schedule trigger can start a run each night that scores the open advisories again. That one run must find the open advisories, which is the same search as in step 4, and start one child run for each of them. The engine's design has child runs.
- **A better workflow version.** An automation binds a workflow version. A person must move the automation to the new version. This is the same gap as in the setup: an automation has no revisions.

**Verdict: holds, once the gaps of the setup and of step 4 are closed.**

## What the walk-through found

| Nr | Hole | Shows in | Size |
| --- | --- | --- | --- |
| 1 | Nothing in the design keeps running between runs. Triggers, live data sources, the Pane and the telling of people all need it. | Steps 1, 2, 3, 4 | Large |
| 2 | A card shows one artifact. The case needs a card over a set of artifacts, sorted and filtered. | Steps 4, 7 | Large |
| 3 | A trigger has no memory: what it has seen, and the events that wait. | Steps 1, 2 | Medium |
| 4 | The outside calls of a trigger and of a live data source go around the gateway. | Steps 1, 4 | Medium |
| 5 | An automation has no revisions, and a run does not record which automation started it. | Setup, step 7 | Medium |
| 6 | Nothing tells a person that a gate is open. | Step 3 | Medium |
| 7 | Nothing changes the state of an item after its run has ended. | Step 4 | Small |
| 8 | The Pane has no rule for showing a corrected value. | Step 5 | Small |

Hole 1 is the part that the engine's own design calls `loom-platform`: the service that holds automations and triggers and runs the engine for many projects. After this walk-through it got a name and a place: the [Platform service](platform-service.md), a part of the Integration Platform. Holes 3 to 5 are open questions in its document. Hole 6 is closed by [Messages](messages.md): the gate stands in the Inbox, and a notification goes out. Holes 2 and 8 are closed in [the Pane](pane.md): a panel is the card over a set of artifacts, its rule chooses by kind and by declared fields, and a row shows the corrected value.

The feedback loop, gates, recall and the rule on captures all held. So did the decision to keep triggers and live data sources apart: the case needs both, and they never met.

## What the Integration Platform asks of the engine

This is the list as the walk-through found it. The full and current list is in [what the Integration Platform asks of the engine](engine-needs.md).

"Today" means that the README of the engine shows a command for it. I read the README and the design documents, and not the code.

| Need | For | Today |
| --- | --- | --- |
| Start a run of a workflow version with given inputs | Automations, a person | Yes |
| Keep the content of an event as a capture when a run starts | Step 2 | Not found |
| Refuse a second start with the same key | Step 2 | Not found |
| Record what started a run: which automation, in which revision | Setup, step 7 | Not found |
| A budget over many runs, and a clear answer when it is used up | Step 2 | Planned, for each project |
| Read a revision of an artifact, and list its revisions | The Pane | Yes |
| List artifacts by kind, with the newest revision, and read fields inside them | Steps 4, 7 | Not found: artifacts are listed by name |
| List the open gates | The Pane | Partly: `loom status` shows runs, and a gate is answered for one run |
| Take a gate answer and feedback, a correction included | The Pane | Yes |
| Take a new revision that a person wrote | The Pane | Yes |
| Tell when a run changes state, a gate opens or a revision is written | The Pane, telling people | Not found |
| A short outside call that is not a run, with the sandbox, the gateway and a limit on cost | Triggers, live data sources | Not found |

## Open questions

- For one person working alone, is that service a part of the same program as the engine, or a program of its own?
- Is a check by a trigger, or a fetch by a live data source, a short call through the engine? Then the sandbox, the gateway and the limit on cost apply to it. The other choice is a second way out that the Integration Platform builds for itself.
- Is an automation an artifact with revisions, as the layout of a view is?
- Does the card over a set of artifacts belong to the Pane only, or must the engine learn kinds and fields for artifacts?
- Does a live data source need the approval of a person before a view uses it, as a template does? It uses a credential, so the case for approval is stronger than for a template.
- How does an item leave a list: a person writes a new revision, a person gives feedback, or a later run decides?
- How is a person told that a gate is open? Settled on 2027-01-02: it stands in the Inbox, and a notification goes out, as [Messages](messages.md) says. Where it is set who is told about what is still open.
