# Platform service

This document says what the Platform service is, what it does, and what it leaves to the engine. The picture of this part is in [the Platform service diagram](../diagrams/components/platform-service.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The need for this part was found in [the walk-through of the security advisory case](walkthrough-advisories.md).

## What it is

The Platform service is the one part of the Integration Platform that is always on.

A run starts, does its steps and ends. Some work must happen when no run is running: a schedule comes due, an outside event arrives, a person opens a view, a run waits at a gate. The Platform service is the program that is awake for that work.

It is a part of the Integration Platform. It is not a part of the engine, and it is not a layer that other products share.

## What it does

| Job | What happens | For which part |
| --- | --- | --- |
| Keeps time and listens | At a set time, or when an outside event arrives, it starts a run. It remembers what it has seen, so the same event does not start two runs. | [Automation](automation.md) and its triggers |
| Fetches live data | When a view needs live data, it fetches for the live data source. Nothing it fetches is stored. | Live data sources |
| Serves the Pane | It hands the Pane its views, the artifacts and the open gates, and takes the answers of gates and feedback back to the engine. It passes the questions of a card to [the Map](map.md), and the answers back. | The Pane |
| Asks people | When a run waits at a gate, it makes a request of it for [Messages](messages.md), and the person finds it in the Inbox. It passes the answer on to the engine, and takes the request back when the gate closes in another way. | People |

## What it leaves to the engine

- **Runs.** The Platform service starts a run and does nothing more with it. The engine advances the run.
- **Artifacts, gates and feedback.** The engine keeps them. The Platform service reads them and passes answers on, and keeps no copy that could differ.

What the Platform service keeps for itself is only what it needs to do its jobs, such as what a trigger has seen and the events that wait.

What it needs from the engine is listed in [what the Integration Platform asks of the engine](engine-needs.md).

## What it leaves to Awareness

[Awareness](awareness.md) is a part of its own, and always on as well. The Platform service runs no collector and keeps no fact of the Map. When a person asks the Map in the Pane, the Platform service passes the question on, in the name of that person.

What it fetches for a live data source is still not stored. The two do not meet: a live data source is for the screen, and a collector is for the Map.

## Open questions

- **Plain Go or Dagger.** A check by a trigger and a fetch by a live data source are not steps of a run. Are they built in plain Go inside the Platform service, or as Dagger calls? With Dagger, everything must be turned into Dagger modules and run on a hosted Dagger engine, which probably costs more. With plain Go, something that a workflow wrote runs outside the sandbox and around the gateway. This is a [deep dive](../deep-dives.md#35-plain-go-or-dagger-for-the-work-outside-a-run).
- **WebAssembly.** A third way to run what a workflow wrote. A WebAssembly module can reach nothing unless the program that runs it offers it. The Platform service could then run a check or a fetch inside itself, and offer the module one way out: a call through the gateway. The module starts fast, and its bytes never change, so it can be kept as an artifact. A run would build the module, and the Platform service would only run it. The research note [WebAssembly for what a workflow wrote](../research/webassembly-for-workflow-code.md) holds what was read. The start time of a module is not measured yet.
- **Rust or Go.** The kernel of the engine is written in Go. Is the Platform service written in Go too, or in Rust? The research note found that this is tied to the runtime. Go means the runtime wazero, and an interface of Loom's own between a module and the Platform service. Rust means the runtime Wasmtime, and the standard interface. The question of one person working alone bears on it too.
- **Where an automation is kept.** It can be an artifact with revisions that the engine keeps, or a record of the Platform service. This is a [deep dive](../deep-dives.md#34-how-an-automation-is-built-and-kept) too.
- **One person working alone.** Is the Platform service a part of the same program as the engine, or a program of its own?
- **Events that wait.** When the budget is used up or the engine is down, events must wait. For how long, and what happens to a scheduled time that was missed?
- **News from the engine.** How does the Platform service learn that a gate opened or that a revision was written: does the engine tell it, or does it ask again and again?
- **Who is asked.** Where is it set which person gets the gate of an automation? How the person is told is a question of [Messages](messages.md#open-questions).
- **Who a person is.** The Pane must know who is reading and answering. Where sign-in lives is not designed.
