# Things to research and explore

This is the running list of subjects to look into before they are designed. Add a new subject at the end. When a subject gets a research note of its own, link the note from its row. When a subject is settled, move it to the second table and say where the result is.

## Open

| Subject | What to find out | Note or source | Added |
| --- | --- | --- | --- |
| Secret references | How a workflow names a secret without holding its value, with Dagger's providers doing the reading. Try it with a real store such as Vault or 1Password. | [Secrets and the gateway](secrets-and-gateway.md) | 2026-12-18 |
| Egress gateway, as in Substrate | Whether one gateway in the engine can add credentials to every outside call of a step, so that a step holds none. | [Secrets and the gateway](secrets-and-gateway.md), [Substrate](https://github.com/agent-substrate/substrate) | 2026-12-18 |
| agentgateway | Whether it can take the place of the kernel's model proxy: Dagger's real requests through it, tool filtering, and credentials for ordinary HTTP calls. | [Secrets and the gateway](secrets-and-gateway.md), [agentgateway](https://github.com/agentgateway/agentgateway) | 2026-12-18 |
| Network limits in Dagger | Whether a Dagger container can be stopped from reaching a host directly. Without this, a gateway cannot be enforced on one computer. | [Secrets and the gateway](secrets-and-gateway.md) | 2026-12-18 |
| Plain Go or Dagger for the work outside a run | A check by a trigger and a fetch by a live data source are not steps of a run. Compare building them in plain Go with building them as Dagger calls: the time and the compute of one call on a hosted Dagger engine, how much must be turned into Dagger modules, and how safely each runs something that a workflow wrote. Try both with one real feed and one live card. | [Automation and triggers](../docs/automation.md), [the walk-through](../docs/walkthrough-advisories.md) | 2026-12-18 |
| How an automation is built and kept | An automation starts a run of a workflow when a trigger fires, on a schedule or on an event. Find the options for where it is kept (an artifact with revisions, or a record of the part that runs it), how a run records what started it, and where a trigger keeps what it has seen and the events that wait. | [Automation and triggers](../docs/automation.md), [the walk-through](../docs/walkthrough-advisories.md) | 2026-12-18 |
| WebAssembly for what a workflow wrote | Whether a check by a trigger and a fetch by a live data source can run as a WebAssembly module inside the Platform service. Find out how fast a module starts, how a run builds one and keeps it as an artifact, in which languages an agent can write one, how its time and memory are capped, and whether its one way out can be a call through the gateway. Compare a runtime written in Go with one written in Rust, and look at the tools that are built for this, such as Extism and Spin. Nothing of this is checked yet. | [Platform service](../docs/platform-service.md) | 2026-12-19 |
| Rust or Go for the Platform service | The kernel of the engine is Go. Find out whether the choice of a WebAssembly runtime forces Rust, and what a second language costs when one person works alone and the Platform service may be a part of the same program as the engine. | [Platform service](../docs/platform-service.md) | 2026-12-19 |
| The Pane framework and its templates | Which existing formats let an agent describe a card, a panel or a view from fixed building blocks without writing code, and what Loom can take from them. | [The Pane](../docs/pane.md) | 2026-12-18 |
| How the view tools are built | The platform offers the Pane framework to the agents of a workflow as tools. Compare Dagger tools with tools that the platform serves over MCP, which is the likely choice. Find out how a step reaches them, and who writes the artifact when an agent writes a template. | [The Pane](../docs/pane.md) | 2026-12-19 |

## Settled

| Subject | Result | Where it is written | Settled |
| --- | --- | --- | --- |
