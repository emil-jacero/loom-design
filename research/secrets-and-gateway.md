# Secrets and the gateway

This is a research note, not a design. It collects what is known about two parts that Loom may get, and lists what to find out and try before they are designed.

- **A secret manager:** how a workflow gets the credentials it needs, such as an API key or an access token.
- **A gateway:** one door for every call that a step makes to the outside, so that the step itself holds no credential.

The idea for the gateway comes from the egress gateway of [Substrate](https://github.com/agent-substrate/substrate). "Egress" means traffic that goes out.

## What Loom does today

- **Secrets:** a step in a workflow names an argument and an environment variable. The kernel passes the variable to the step's module as a Dagger secret (`env://NAME`). Every secret lives in the environment of `loom serve`.
- **Model calls:** the kernel runs a proxy in front of the model API (ADR 0007 in [loom-engine](https://github.com/emil-jacero/loom-engine)). Each launch of a step has its own address with a random token, so the proxy knows which step is calling. The proxy removes tools from a call. It adds no key.
- **The rule on keys:** no key is in the store, the journal, an artifact, a module's source or a model's context.

## What was found

### Dagger secrets

[Dagger](https://dagger.io) reads a secret from a provider at the moment a function is called. The providers are an environment variable, a file, a command, 1Password, Vault and AWS. Dagger keeps the value out of its logs and its cache.

- **It delivers secrets and does not manage them.** It has no store of its own, no rule for who may use which secret, no rotation and no record of use.
- **A module can read the value.** A module that receives a secret can read its plain text. A step that reads a hostile web page can be tricked into sending the secret away.

### The egress gateway of Substrate

Substrate is a runtime that runs sandboxed agents on Kubernetes. Its rule is that an agent has an identity but no credentials.

- **Injection:** the agent sends a request with a placeholder in a header. The gateway, outside the sandbox, replaces the placeholder with the real credential.
- **Policy:** a policy lists the host names an agent may call and the header to replace for each. Anything else is refused, and so is a request when the gateway cannot get the credential.
- **Where credentials come from:** a small plugin, the credential provider, is the only part that reads the secret store. The gateway tells it which agent is asking, and the provider decides whether that agent may have the secret.
- **Interception:** for HTTPS, the gateway ends the agent's connection and opens a new one to the real host. The agent must trust a certificate authority of the gateway for this to work.
- **Limits seen:** the policy matches on host names only, not on path or method. An added check sees headers only, not bodies. Quotas are listed as future work.

Substrate as a whole does not fit the Loom engine: it needs Kubernetes, and it runs long-lived agents in gVisor or microVMs, which is the job Dagger does for the engine. The pattern of its gateway is what matters here.

For the Software Factory it does fit. The Software Factory runs on Kubernetes, and its sandboxes and its gateway come from Substrate ([the design](../docs/software-factory.md), 2026-12-26).

### agentgateway

[agentgateway](https://github.com/agentgateway/agentgateway) is an open source proxy for agent traffic, a Linux Foundation project written in Rust. Substrate can use it as its gateway in place of Envoy.

- **Traffic:** calls to model providers, MCP (the protocol that gives a model tools), and A2A (calls between agents).
- **Features listed:** sign-in and access rules, rate limits, budget and spend controls, content filters for prompts, and OpenTelemetry output.
- **Without Kubernetes:** it has a standalone mode with a plain configuration file.
- **Not confirmed:** whether it can add a credential to an ordinary HTTP call that is not a model call.

## Ideas to explore

1. **Secret references in the engine.** A workflow names a secret by reference, such as `vault://team/github`, and never holds a value. The workflow says which step may use which reference. The journal records each use without the value. Dagger's providers do the reading, so Loom builds no secret store.
2. **A gateway in the engine.** The proxy for model calls grows into the one door for every outside call of a step: model calls, outside APIs, and later MCP. It adds the credential, allows only the hosts a step is granted, counts the spend against the budget, and records each call.
3. **Two classes of secret.** An injected secret is added by the gateway, and the step never sees it. A handed secret is passed to the module, for a case such as a signing key, and is marked as the riskier kind.
4. **Connections in the Integration Platform.** A connection is where a person connects an outside system: a named secret reference and the hosts it is valid for. Live data sources and the outside calls of steps use connections through the gateway.
5. **Captures at the gateway.** The gateway sees every response a run reads, so it may be the place where captures are made. See [artifacts](../docs/artifacts.md).

## Questions to answer

- Can Dagger stop a container from reaching a host directly? If not, the gateway works locally only for steps that choose to use it, and real enforcement waits for the cluster. Answered on 2026-12-21: Dagger has no switch for it, but the engine can be closed from outside, in two ways. See [Closing the network of a Dagger container](network-of-a-dagger-container.md).
- Does a step call the gateway on purpose, at an address it is given, or is its traffic intercepted as in Substrate? Interception needs a certificate authority inside every container.
- Build or adopt: does the kernel's proxy grow, or does agentgateway take its place? The proxy already knows Loom's launches and filters tools. agentgateway already knows MCP, rate limits and spend controls.
- What identity does a call carry: the launch, the run, the workflow, the person who started the run?
- A secret that reaches an artifact cannot be removed, because an artifact never changes. What is done then?
- How does a secret reference work for one person on one computer, with no secret store at all?
- Where does a live data source run after the run that wrote it has ended, and how does it reach the gateway?

## Experiments to run

| Experiment | What it shows |
| --- | --- |
| Let the kernel's proxy add the model key, and give Dagger a placeholder key. | Whether a launch can run with no model key at all. |
| Send the `search` tool's call through the proxy, which adds the search key and stores the response by its digest. | Whether one gateway can serve tools as well as models, and make captures. |
| Try to block a Dagger container's direct access to the network. Done on 2026-12-21: see [Closing the network of a Dagger container](network-of-a-dagger-container.md). | Whether the gateway can be enforced locally. It can. |
| Run agentgateway in standalone mode in front of the model API, with Dagger's real requests. | Whether streaming, thinking and prompt caching pass through unchanged, and whether it can filter tools as ADR 0007 needs. |
| Read a secret from Vault or 1Password through a Dagger provider, from the kernel. | Whether secret references work with a real store. |

## Sources

- [Substrate](https://github.com/agent-substrate/substrate), with its guides on [egress credential injection](https://github.com/agent-substrate/substrate/blob/main/docs/guides/egress-credential-injection.md), [security](https://github.com/agent-substrate/substrate/blob/main/docs/security/security.md) and [extensibility](https://github.com/agent-substrate/substrate/blob/main/docs/security/extensibility.md)
- [agentgateway](https://github.com/agentgateway/agentgateway)
- [Dagger: the Secret type](https://docs.dagger.io/getting-started/types/secret/). This page could not be opened when the note was written (2026-12-18), so the facts on Dagger come from search results and from the code of loom-engine.
