# Things to research and explore

This is the running list of subjects to look into before they are designed. Add a new subject at the end. When a subject gets a research note of its own, link the note from its row. When a subject is settled, move it to the second table and say where the result is.

## Open

| Subject | What to find out | Note or source | Added |
| --- | --- | --- | --- |
| Secret references | How a workflow names a secret without holding its value, with Dagger's providers doing the reading. Try it with a real store such as Vault or 1Password. | [Secrets and the gateway](secrets-and-gateway.md) | 2026-12-18 |
| Egress gateway, as in Substrate | Whether one gateway in the engine can add credentials to every outside call of a step, so that a step holds none. | [Secrets and the gateway](secrets-and-gateway.md), [Substrate](https://github.com/agent-substrate/substrate) | 2026-12-18 |
| agentgateway | Whether it can take the place of the kernel's model proxy: Dagger's real requests through it, tool filtering, and credentials for ordinary HTTP calls. | [Secrets and the gateway](secrets-and-gateway.md), [agentgateway](https://github.com/agentgateway/agentgateway) | 2026-12-18 |
| Network limits in Dagger | Whether a Dagger container can be stopped from reaching a host directly. Without this, a gateway cannot be enforced on one computer. | [Secrets and the gateway](secrets-and-gateway.md) | 2026-12-18 |
| How a trigger is built | Plain Go, a Dagger module, or both: a Go service that waits, and Dagger modules for the checks a trigger runs. | [Automation and triggers](../docs/automation.md) | 2026-12-18 |
| Templates for cards | Which existing formats let an agent describe an interface from fixed building blocks without writing code, and what Loom can take from them. | [Artifacts](../docs/artifacts.md) | 2026-12-18 |

## Settled

| Subject | Result | Where it is written | Settled |
| --- | --- | --- | --- |
