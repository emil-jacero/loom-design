# Identity and the gateway

This document says how Loom knows who acts, for whom, and with what leave. It also says how a step reaches the outside world: through one door, the gateway, with no credential of its own. The picture of this part is in [the gateway diagram](../diagrams/components/gateway-and-secrets.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The owner took this design as the working direction on 2026-12-21. Later work builds on it, and it can still change. Its open questions are at its end.

The reasons, the sources and the three experiments are in three research notes: [Identity](../research/identity.md), [Secrets and the gateway](../research/secrets-and-gateway.md) and [Closing the network of a Dagger container](../research/network-of-a-dagger-container.md). This document gives the design and does not repeat them.

The engine already has one piece of this. Its proxy for model calls knows which step is calling (ADR 0007 in [loom-engine](https://github.com/emil-jacero/loom-engine)). Milestone 5 of the [engine's roadmap](https://github.com/emil-jacero/loom-engine/blob/HEAD/docs/roadmap.md), "Gateway and secrets", builds the first part of what is described here.

## The words

| Word | Meaning |
| --- | --- |
| Kernel | The program of the engine that starts every step and keeps the record. |
| Launch | One start of a step by the kernel. Each launch has its own sandbox. |
| Actor | Anything that can act: a person, a launch, an automation, a live data source, a collector, Awareness when it writes its copy or reads the texts of the Handbook, a program outside Loom. |
| Chain | The line from one call up to the one who started the work. It answers "for whom". |
| Credential | A secret that an outside system accepts: an API key, an access token. |
| Gateway | The one door for every call that leaves the engine, the Integration Platform and Awareness. It checks the grant, adds the credential and records the call. |
| Connector | The code that knows one kind of outside system, such as a git forge, and can say which act a call is. |
| Connection | One account at an outside system that a person has connected. |
| Grant | What an actor may do: through which connection, which acts, on what, until when. |

## Three questions at every door

A step runs in a sandbox. It reaches the world only through doors that the kernel holds.

**The rule:** before anything passes a door, the kernel knows who acts, for whom, and with what grant. It writes the three into the record, together with the call.

```mermaid
flowchart TB
    P["Person"] -->|"starts a run, answers a gate"| K
    X["Program or agent outside Loom"] -->|"the way in"| K
    subgraph LOOM["One install of Loom"]
        K["Kernel: names every actor, holds the chains and the grants"]
        subgraph SB["Sandbox of one launch"]
            L["Step: holds no credential"]
        end
        L -->|"model door"| K
        L -->|"gateway"| K
        L -->|"record door"| K
        R[("Record: every entry names its author")]
        K --> R
    end
    K -->|"adds the credential of a connection"| O["Outside systems"]
    K -->|"adds the model key"| M["Model API"]
```

| Door | What goes through | What the kernel does there |
| --- | --- | --- |
| The model door | Every model call of a step | Knows the launch, filters the tools, adds the model key. |
| The gateway | Every other call of a step to the outside | Names the act, checks the grant, adds the credential, records the call. |
| The record door | What a step writes: its output, an artifact, the start of a run inside a run | Writes the entry, with its author. |
| The way in | A person or a program that starts a run, answers a gate or reads an artifact | Knows the caller by a name that the install gave it. |

The model door and the gateway are one part of the kernel. The gateway grows from the proxy that the kernel runs today, and a model API is one more outside system.

## Who acts

The kernel gives every actor inside Loom its name. It does not have to find out who a launch is, because it started the launch.

| Actor | Who gives it its name | Its name |
| --- | --- | --- |
| A person | The operating system on one computer. A sign-in in a team. | The account of the person. |
| An install of Loom | Itself. It is the root of trust for everything it starts. | The name of the install. |
| A run, and a run inside a run | The kernel | The id of the run. |
| A launch | The kernel, at the moment it starts the launch | Its place: the run, the step, the visit, the launch. |
| An automation, a live data source | The Platform service, with the person who made it | Its place in the project. |
| A [collector](map.md#collectors), [the Handbook](handbook.md) when it reads its repos, and Awareness itself when it writes the [copy](map.md#when-everything-is-down) of the Map | [Awareness](awareness.md), with the person who set it up | Its place in the world. |
| A program or an agent outside Loom | The install, when a person lets it in | A name that the person chose, and the person. |

A model is no actor. A model chooses, but every act goes through the launch that called it.

A thread of [the Software Factory](software-factory.md) is no actor either. It is a record. The agents that work in it do not run on the engine, so they are no launches, and how they are named is not designed yet.

**The name of a launch** is written as one line, for example `run/r-3fa91c/step/build/visit/2/launch/1`. The names of the install and of the project come before it once Loom has them. The form is chosen so that it can later become an identifier of [SPIFFE](https://spiffe.io), the common standard for the names of workloads. Nothing else of that standard is needed on one computer.

**The proof of a launch** is a random token that the kernel makes when it starts the launch. The token is part of the address at which the step reaches the model door and the gateway. It lives as long as the launch, and it is worth nothing anywhere else.

## For whom

Every launch hangs on a chain that ends at a start.

```mermaid
flowchart TB
    A["The start: a person, or an automation and the person who made it"] --> B["Run"]
    B --> C["Visit of a step"]
    C --> D["Launch"]
    C --> E["Run inside the run"]
    E --> F["Visit of a step"]
    F --> G["Launch"]
    D --> H["Gateway"]
    G --> H
    H --> I["A call with the credential of a connection"]
```

The kernel wrote every link, so the gateway looks the chain up. It does not read it from a token. A step has nothing to forge and nothing to steal, and a model cannot change for whom it works.

- **The start is a person.** For a run that an automation started, it is the person who made the automation. For a run that a program outside started, it is that program, with the person who let it in.
- **A gate answer adds a name.** The record keeps who approved. The run still works for the one who started it.
- **A run inside a run** hangs on the visit that started it. Its chain is longer, and its start is the same.

## The gateway

### What a step holds

A step holds no credential. It holds one address at the gateway, which ends in the token of its launch.

A tool stays one part. A tool that needs a computer is a Dagger module, as today, and it uses its ordinary client: git, curl, a client library. The client is pointed at the gateway in place of the outside system. The gateway stands in for that system, as the proxy stands in for the model API today.

### What happens to a call

```mermaid
sequenceDiagram
    participant S as Step, in its sandbox
    participant G as Gateway, in the kernel
    participant C as Connector, a WebAssembly module
    participant O as Outside system
    S->>G: A call to its address at the gateway, with no credential
    G->>G: Finds the launch by its token, and the connection by the address
    G->>C: The method, the address and the start of the body
    C-->>G: The act, and what it acts on
    G->>G: Checks the grant of this launch
    G->>O: The same call, with the credential of the connection
    O-->>G: The reply
    G->>G: Writes the call to the record, and keeps the reply as a capture
    G-->>S: The reply
```

A call is refused, and the refusal is recorded, when:

- the token is not that of a launch that is running,
- the connector cannot say which act the call is,
- or the launch has no grant for this act on this thing.

A refused call never reaches the outside system.

### A read that needs no credential

A build reads from outside too: a base image, a package. Such a read needs no credential, and its client cannot be pointed at a stand-in for every package server. So the gateway has a second form.

- **The gateway passes the call on by its host.** The step is given the gateway as its proxy, with the token of its launch. The package tools use it by themselves.
- **The grant names hosts.** A step may read from the hosts that its workflow names, and from no other.
- **The call stays encrypted from end to end.** The gateway sees who reads, from which host and how much. It does not see what was read.

| | A call to an address of the gateway | A read that is passed on |
| --- | --- | --- |
| For | An outside system with a connection | Images and packages |
| The grant names | A connection, acts, and on what | Hosts |
| A credential | Added by the gateway | None |
| The gateway sees | The act, and the reply | The host and the size |

### What is recorded

Each call is in the journal of the run, with these fields.

| Field | Example |
| --- | --- |
| Who acts | The name of the launch |
| For whom | The start of its chain |
| The connection | `forge` |
| The act, and what it acts on | `push`, the repo `shop`, the branch `feature/cart` |
| The grant that allowed it | The line of the workflow, or the answer of a gate |
| The outcome | Passed on or refused, and the status of the reply |
| The reply | The digest of its capture |

The credential is never in the record. A [capture](artifacts.md) of the reply is an artifact, so a later replay of the run reads the capture and never acts on the world.

For a read that is passed on, the record holds who read, the host and the size. It holds no capture.

## Connectors and connections

A rule on host names cannot tell "read an issue" from "merge a pull request": both go to one host. So two parts do two jobs.

**A connector** knows one kind of outside system.

- It is a small WebAssembly module with one function. It gets the method, the address and the start of the body of a call. It answers with the act and with what the call acts on.
- It can reach nothing: no network, no file, no credential. It only judges. So a connector that somebody else wrote can be used without trust in its author's care for secrets.
- When it cannot read a call, it answers "unknown", and the gateway refuses.
- Its bytes never change, so it is kept by its digest, and the record of a call can name the exact connector that judged it.
- One connector serves a step, a trigger, a live data source and a collector. The connector says which act a call is. The collector makes the calls and understands the replies.

**A connection** is one account that a person has connected. It holds:

- which connector it uses,
- the hosts of the outside system,
- where the credential is found. This is a reference, never a value. The kernel reads the value at the moment of a call,
- the acts that are allowed at most,
- who owns it,
- and whose account it is: an account of the agent, or the person's own.

For an outside system with no connector, a grant can only name hosts, methods and paths.

## Grants

**The rule:** everything a run may reach is declared before the run starts. A model can use a grant. It can never widen one.

A call needs the leave of three sides.

| Side | What it says | Where it is written |
| --- | --- | --- |
| The workflow asks | Each step names the connections it needs, the acts, and on what. | The workflow. This is its `secrets` field of today, grown up. |
| The owner of the connection allows | This workflow may use this connection, for these acts. | The connection |
| The start may do it too | A run cannot do what the person who started it could not do. | The roles of the project. On one computer this side is always true. |

A run inside a run gets at most what the step that started it had.

For a workflow of the engine that goes from a feature to a pull request, the grants could read like this:

| Step | Connection | Acts | On what |
| --- | --- | --- | --- |
| Plan | `forge` | read | The repo of the project |
| Build | `forge` | read, push | The repo of the project, the branch of this run |
| Ship | `forge` | read, open a pull request | The repo of the project |
| Any step | `forge` | merge | Not granted. It needs a gate. |

### Leave during a run

Some acts need the leave of a person at the moment they happen: a merge, a release, a message to a customer. Such an act is a gate.

The answer of the gate is kept as a grant with four fields: who gave it, for which act, for which exact thing, and until when. How long a leave can last is in [Messages](messages.md#leave): once, for this thread or run, or always in this Project. The exact thing is, for a merge, the commit that the person saw. The gateway checks this grant like any other. The model does not judge whether the person's words covered the act.

## Whose name the world sees

When a step writes to an outside system, such as a commit or a pull request, a reader there sees a name.

- **The agent is the author, under an account of its own.** The person is named beside it. On a git forge the account is an app, the person is the co-author of the commit, and one line of the commit names the run. The owner decided this on 2026-12-21.
- **The connection decides.** A connection that holds an account of the agent makes the agent the author. A connection that holds a person's own credential makes the person the author, with the agent as co-author. So it can be set for each connection.
- **One account for all runs.** The outside system sees one agent, which can be given rights and followed. The name of a launch never leaves Loom.

| Name | How long it lives | Who sees it |
| --- | --- | --- |
| The account of the agent at an outside system | As long as the connection. The same for every run. | The outside system and its readers |
| The name of a launch | One launch | Loom only |

On one computer the only credential at the start is the person's own. So the person is the author there and the agent the co-author, until an account of the agent is connected.

A line in a commit is a claim that anyone can write. The proof is the forge's own record of which credential pushed, and the record of the call in the journal.

## Inside Loom: who wrote what

Inside one install of the engine, agents do not call each other. A step starts from the record, and the kernel starts a run inside a run. So between agents there is no call that would need a credential. What is needed is authorship.

**Every entry in the record names its author in one form:** an actor, and the chain it hangs on. For a person, the form also holds the method through which the entry came, such as the command line or a page.

A reader of an artifact or of the answer of a gate can then tell what a person wrote, what a program wrote and what a model wrote.

## The way in

- **A program or an agent outside is a caller with a name.** A person lets it in, and the install gives it a name and says what it may do. When it starts a run, it is the start of the chain, with that person. When it answers a gate, the record names it as that program. It is never recorded as a person.
- **An event has a sender.** An event trigger takes in something from outside. Who sent it has to be known before it may start a run.
- **A call to an agent outside is an outside call.** It goes through the gateway, with the credential of a connection. No name or token of Loom's own leaves the install.
- **Loom to Loom** is the gateway of one install and the way in of the other.

How the agents of two organisations should trust each other has no settled standard. This design adopts none. The two doors are narrow, so a standard can be added at a door later, and no step has to change.

## Callers that are no steps

The check of a trigger, the fetch of a live data source and the look of a collector run when no run is running. They follow the same rules.

| | A step | The check of a trigger, the fetch of a live data source | The look of a collector |
| --- | --- | --- | --- |
| Where it runs | A Dagger module, in the sandbox of a launch | A WebAssembly module, in the [Platform service](platform-service.md) | A WebAssembly module, in [Awareness](awareness.md) |
| Its way out | The gateway, at the address of its launch | One function that its host offers, which is the gateway | The same |
| Who acts | The launch | The automation, or the live data source | The collector |
| For whom | The start of the run | The person who made it | The person who set it up. When somebody asked for a look now, that one is named too |
| The grant | Set in the workflow, before the run | Set when the automation or the live data source is made, and approved by a person | Set when the collector gets its connection, and approved by a person. It holds acts of reading only |
| The record | The journal of the run | The record of the project | The record of the world |
| The reply | Kept as a capture | Not kept | Not kept. The Map keeps the chosen fields |

[The Handbook](handbook.md#where-the-texts-stand) reads the repos of its world in the same way as a collector: it is an actor, it works for the person who set it up, and its grant holds acts of reading only.

**The copy of the Map** is the one call of Awareness that writes. It goes to the place that a person named, with a grant for that place alone. Awareness is the actor, and works for that person.

### Asking the Map

The other way round, [the Map](map.md) is asked by steps, by agents outside and by people. For a step it is like an outside system: the question goes through the gateway, and the answer is kept as a capture. Four things differ.

- **The grant names a world.** A step asks about that world only, and the query cannot name another one.
- **No credential is added.** The gateway tells Awareness who asks and for whom, and Awareness believes the gateway.
- **A look now is an act of its own.** A grant can allow questions without it, because a look makes calls to outside systems.
- **A note of use is an act of its own too.** With it, whoever followed a procedure of [the Handbook](handbook.md#notes-of-use) says whether it was right. It is the only thing that an agent can leave in Awareness.

## Where code runs

| Code | Where it runs | How it reaches the outside |
| --- | --- | --- |
| A tool that needs a computer: files, a shell, a compiler, git | A Dagger module, in the sandbox of a launch | Its ordinary client calls the gateway. |
| A connector | A WebAssembly module at the gateway | It reaches nothing. |
| Code that needs only a way out: the check of a trigger, the fetch of a live data source | A WebAssembly module in the Platform service | One function of its host, which is the gateway |
| The look of a collector | A WebAssembly module in Awareness | The same |

Code that works inside is Dagger. Code that stands at the border, or needs nothing but the border, is WebAssembly.

## A sandbox with one way out

The gateway protects the credentials by itself, because a step holds none. It does not by itself protect the data: a container with an open network can send private code anywhere. So the sandbox of a step gets one way out.

- **Loom starts its own Dagger engine, on a network with no way out.** The engine that the Dagger command starts by itself is open, and nothing in Dagger closes the network of one container.
- **The gateway is the one address on that network.** The engine is told that address, and pulls its images through it. A step is told its own address there, with the token of its launch.
- **A container resolves no name.** It hands the name of a host to the gateway, and the gateway resolves it. So nothing leaks through names.
- **Every step gets its own address.** Dagger hands the engine's address at the gateway to every container that is given nothing. Loom sets the address of the launch on every container of a step, so no step acts in the engine's name.
- **A command that a model chose cannot call Dagger's own API.** By default such a command holds a token for it, and the engine would then fetch a page for the step. Loom turns this off for every such command.
- **A container reaches the gateway and no other server of the computer.** The closed network keeps a container from the internet, and not from the computer that it runs on. That needs a rule of its own.

All of this was tried on one computer. A build with packages and a real module of Loom worked on such an engine.

## One computer and a team

The names, the chain and the rules are the same in both. Only the proof changes.

| | One person, one computer | A team, on a cluster |
| --- | --- | --- |
| A person | Whoever runs the command. No sign-in. | A sign-in through an identity provider |
| A launch | A line in the journal and a random token | The same name. The proof is the sandbox, or a short signed token. |
| The giver of names | The kernel | The kernel, with a signing key and published public keys |
| A grant | The workflow, and a local file of connections | The same, and the roles of the project |
| A connection | Belongs to the person | Belongs to a person, to a project, or to the agent itself |
| The gateway | A part of the kernel | The same, one for each sandbox |

## When each part is built

The numbers are the milestones of the engine's roadmap. This table is a proposal to that roadmap. It changes nothing there.

| Milestone | What it brings of this design |
| --- | --- |
| 5. Gateway and secrets | The gateway as a part of the kernel, in both forms. The name of a launch and its chain on every outside call. Connections in a local file. A grant for each step. A first connector. The record of each call. An engine that Loom starts, on a network with no way out. |
| 6. Second workflow | A connector for a git forge. The grants of the workflow from a feature to a pull request. Leave from a gate, bound to a commit. A run inside a run gets at most the grant of its step. |
| 7. Playback | A replay reads the captures of the gateway and never acts on the world. |
| 10. The engine can be called | The way in: a name for each caller, and what each may do. |
| 11. Automations and the Pane | The gateway for a trigger and a live data source. Connections that a person makes on the Pane. |
| 12. Teams | A sign-in for people. The third side of a grant. Connections of a project. A signing key of the install. An engine for each run. |

## What this design does not solve

- **A wide grant.** A step that is tricked by a hostile page can use its whole grant, with a perfect identity. The grant of each step has to be small, and that is work for every author of a workflow.
- **A secret that signs.** A gateway can add a header. It cannot stand in for a secret that signs inside the client, such as a push over SSH or a cloud request signature. Such a secret is handed to the step and marked as the riskier kind, until the act itself can run at the gateway.
- **What comes back.** The gateway swaps credentials on the way out only. A token in a reply reaches the sandbox. So a sign-in and the renewal of a token never run inside a step.
- **A client that cannot be pointed at another address, for a call that needs a credential.** For such a client the gateway would have to open its encrypted call, which needs a certificate authority in every container. This is not designed.
- **A host that takes data from anyone.** A read that is passed on is checked by its host only. A granted host that accepts uploads is a way out for data. The list of hosts for each step has to be short.
- **Trust between organisations.** See the way in.

## What this asks of the engine

These needs add to [what the Integration Platform asks of the engine](engine-needs.md).

| Need | Today |
| --- | --- |
| The name of the launch and its chain on every outside call | Partly: the proxy knows the launch of a model call. |
| One form of "who wrote this" on every entry of the record | Partly: a gate answer names its method, and milestone 4 adds the author of an artifact. |
| A grant for each step in a workflow: connection, acts, on what | Partly: a step names its secrets. |
| A gateway in the kernel that runs a connector for each call | Planned: milestone 5 names the gateway. A connector is new. |
| The record of each outside call, with the capture of the reply | Planned: milestone 5 |
| An engine that Loom starts, on a network where the gateway is the one address | Not found. Tried by hand, see the research note. |
| The address of the launch at the gateway on every container of a step | Not found |
| No token of Dagger's own in a command that a model chose | Not found |
| The gateway for a caller that is no step | Not found. It belongs to milestone 11. A collector needs it too. |
| A name and a set of rights for each caller of the way in | Planned in part: milestone 10 builds the way in. |

## Open questions

- **One word for two things.** Milestone 7 of the engine gives each visit of a step "an identity": a digest of what the step is and what it took in. Which word does the engine use for that, so that "identity" means who acts?
- **Grow or adopt.** The engine's roadmap leaves open whether the gateway grows from the kernel's proxy or whether [agentgateway](https://github.com/agentgateway/agentgateway) takes its place. This document's answer is to grow. The kernel already knows the launch, and in its documents agentgateway cannot both know the caller and open an encrypted call.
- **Who owns a connection:** a person, a project, or the agent itself?
- **Who may add a connector.** Is a connector an artifact that a person approves before the gateway uses it, as a template is?
- **A new version of a workflow.** Is the owner of a connection asked again when the workflow that uses it changes?
- **Which acts need a gate,** and who sets that: the author of the workflow, the owner of the connection, or both?
- **A team.** For whom does a run work when a second person answers its gate?
- **Text from outside.** The gateway knows which launches have read text that nobody in Loom wrote. Should such a launch make no outward act without a gate?
- **The address is a secret.** Git writes the address of its remote, with the token of the launch, into the folder of a clone. How is it kept out of what a step writes?
- **The other servers of the computer.** How is a container kept from them: a rule on the computer, or a gateway that is a container with two networks?
- **The engine's own address.** The build of a module reads its packages in the engine's name. Should the engine read from a mirror at the gateway, so that it has no token that a container could hold?
- **What a passed-on read leaves behind.** Playback wants to know what a run read. Is the host and the size enough, with a lock file for the packages, or must the gateway keep a copy?
- **A key of the install.** Does an install get a key of its own, to sign what its runs made?
- **No run.** Where is the record of an outside call kept when no run exists, as for the check of a trigger? For a collector it is the record of its world, and how much of it is kept is open: it makes many calls, day and night.
- **The sender of an event.** How is it known before the event may start a run?
- **A small tool of a step** that only calls an outside system: a Dagger module, or a WebAssembly module?
