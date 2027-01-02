# Automation and triggers

This document says how a workflow run starts without a person starting it. The picture of this part is in [the automation diagram](../diagrams/components/automation.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

## What an automation is

An automation starts a run of a workflow when something happens. It is part of the Integration Platform. It binds three things:

- **A trigger:** what must happen.
- **A workflow version:** what runs.
- **The inputs and the budget** of the run.

## Triggers

A trigger is the part of an automation that decides when a run starts. There are two kinds.

| Kind | It fires when | Example |
| --- | --- | --- |
| Schedule | A set time comes. | Every weekday at 07:00. |
| Event | Something happens outside Loom. | A security advisory is published. A pull request is opened. |

A trigger only starts a run. From then on the engine advances the run, and the trigger has no further part in it. When the run stops at a gate and needs a person, [Messages](messages.md) brings it to the Inbox.

A trigger is not a live data source. A trigger takes an event and starts a run, and it shows nothing on the Pane. A live data source shows outside data on the Pane as it is now, and it starts nothing. The two are separate parts.

A trigger is not a collector either. A [collector](map.md#collectors) fills the Map and starts nothing.

## Where triggers live

Triggers live outside the engine, in the Integration Platform. The [Platform service](platform-service.md) keeps time and listens for them, because it is the one part that is always on. The engine offers one thing to them: a way to start a run of a workflow version with given inputs. A person who starts a run by hand uses the same way in.

The engine then needs no clock and no open door to the outside for this, and one person working alone can run workflows by hand with no automation at all.

## Open questions

- **How is a trigger built?** It can be plain Go, a Dagger module, or both. A trigger must listen or keep time for as long as the automation exists, and a Dagger call is short. One option: the part that waits is a Go service, and a check that a trigger runs, such as "is there a new item in this feed?", is a Dagger module.
- **What does a run get from its trigger?** The event that fired it could be kept as a capture and given to the run as input. See [artifacts](artifacts.md).
- **The same event arrives twice.** What stops two runs from starting?
- **A scheduled time is missed** because the service was down. Does the run start late, or not at all?
- **A run that waits for an outside event.** The engine can hold a run until an outside event arrives. Does that event come in through the same door as the events of triggers?
- **Where does it run for one person working alone?** As a part of the same program as the engine, or as a program of its own?
- **Where is an automation kept?** It can be an artifact with revisions, as the layout of a view is, or a record of the part that runs it. A run should record which state of the automation started it.
- **A change in the Map.** Can a trigger fire when the Map sees something, such as a new load balancer with a public address? It would come some minutes late, and once for each look that saw it.
- **Who may create an automation,** and what limits its spend over many runs?
