# Identity: who acts, for whom, and with what leave

This is a research note, not a design. It ends with a proposal, and nothing in it is decided.

The question came from the owner on 2026-12-21: how should Loom handle identity? Not only at the gateway for outside calls, but also when agents talk to each other. It is close to two subjects that are already in the [list of deep dives](../deep-dives.md): the egress gateway and the connectors. The first reading on those is in [Secrets and the gateway](secrets-and-gateway.md).

The owner read the first version on 2026-12-21. The owner liked most of what it proposes, and named the placeholder and the gateway as a model to follow. The proposal as a whole is not yet taken as the working direction. One point is decided: on a git forge, the agent is the author under its own account. It is in the part on acting in the world.

The owner then asked for a design document: [Identity and the gateway](../docs/identity-and-the-gateway.md). On 2026-12-21 the owner took that document as the working direction.

## The short answer

- **Every call has three questions.** Who acts? For whom? With what leave? Most systems answer the first. Few answer the second, and the makers of the gateways say so themselves.
- **Loom is in a good place to answer all three.** The kernel starts every step, and it keeps the record. So it already knows which launch is calling, which run that launch belongs to, and who started the run. Nobody has to prove it to the kernel.
- **A step should hold no credential.** A gateway outside the step adds it. In 2025 this was an idea. At the end of 2026 it is how the hosted agents of several makers work, and none of them needs an identity provider for it.
- **One door for all outside data, and one connector for each outside system.** A tool keeps its one form. A tool in a container sends its calls through the door, and a small module at the door judges each call. The owner asked for this line (2026-12-21). An experiment built it for a git push, and it held.
- **"For whom" can be a chain in the record.** Others carry it in a token, because the program that starts the work and the program at the door are two programs. In Loom they are one.
- **Inside Loom, agents do not talk to each other.** A step starts from the record. So identity between agents inside Loom is a question of authorship: every entry in the record says who wrote it.
- **Across the border there are two doors.** The gateway is the way out, and the way to call the engine is the way in. How the agents of two organisations trust each other is not settled anywhere. Loom should keep the doors narrow and wait.
- **A connector should name the acts.** A rule on host names cannot tell a read from a merge. A grant has to say which acts are allowed, and only a connector knows the acts of its system.
- **The weak point is not the identity.** The failures that were published came from a right identity with too much leave. Narrow grants and gates before outward acts matter more than any token format.

## The words

| Word | Meaning in this note |
| --- | --- |
| Actor | Anything that can act: a person, a launch of a step, an install of Loom, an automation, a program or an agent outside Loom. |
| Identity | The name of an actor, with a way to prove it. |
| For whom | The chain from a single call up to the one who started the work. |
| Grant | What an actor may do: which connection, which acts, until when. To give leave is to make a grant. |
| Credential | A secret that an outside system accepts: an API key, an access token, a signing key. |
| Connector | The code that knows one kind of outside system, such as a git forge, and can name its acts. |
| Connection | One account at such a system that a person has connected: where the credential is found, which hosts it is valid for, and which acts are allowed. |

One clash of words has to be named. Milestone 7 of the [engine's roadmap](https://github.com/emil-jacero/loom-engine/blob/main/docs/roadmap.md) gives each visit of a step "an identity": a digest of what the step is and what it took in. That says what a thing is. This note is about who acts. The two should not share one word.

## What Loom does today

- **Who is calling a model:** each launch of a step gets its own address at the kernel's proxy, and the address ends in a random token. A call without a known token is refused. This is the only place where the engine tells callers apart.
- **Secrets:** a step names a secret in the workflow, and the kernel passes it to the step's module as a Dagger secret. The module can read the value.
- **Who answered a gate:** the journal keeps the method through which the answer came, such as the command line or a page. It does not keep the person, because there is one person.
- **Who wrote an artifact:** milestone 4, which is being built, lets each artifact record "who or what added it".
- **The viewer:** it listens on the local address only. On another address it asks for a random token in the URL, and whoever sees the URL has full access.
- **Persons:** the engine knows none. Whoever runs the command is the person. The design of the Platform service lists "who a person is" as an open point.

So Loom has one working piece of identity, the token of a launch, and it is in the right place: the kernel gives it out and the kernel checks it.

## Who acts in Loom

| Actor | Exists today | Who gives it its name |
| --- | --- | --- |
| A person | Yes, as the one who runs the command | The operating system today. A sign-in later. |
| An install of Loom: the kernel, and later the Platform service | Yes | Itself. It is the root of trust for everything it starts. |
| A launch of a step | Yes | The kernel, at the moment it starts the launch. |
| A run, and a run inside a run | Runs yes, runs inside runs in milestone 6 | The kernel. |
| An automation | Milestone 11 | The Platform service, with the person who made it. |
| A thread of the Software Factory | Not yet | It is a record, not an actor. Since the design of 2026-12-26 its agents do not run on the engine, so they are no launches. |
| A program or an agent outside Loom that calls the engine | Milestone 10 | The install, when a person lets the program in. |
| An outside system that a step calls | Yes, with secrets | Itself. Loom holds a connection to it. |

A model is not in the table. A model chooses, but it never acts alone: every act goes through the launch that called it.

## Where it must be known who acts

A step lives in a sandbox, and it reaches the world only through doors that the kernel holds. There are three doors for a step and one for the outside.

```mermaid
flowchart TB
    P["Person"] -->|"starts a run, answers a gate"| K
    X["Program or agent outside Loom"] -->|"the way in"| K
    subgraph LOOM["One install of Loom"]
        K["Kernel: names every actor, holds the chain and the grants"]
        subgraph SB["Sandbox of one launch"]
            L["Step: holds no credential"]
        end
        L -->|"model door"| K
        L -->|"outside door"| K
        L -->|"record door"| K
        R[("Record: every entry names its author")]
        K --> R
    end
    K -->|"adds the credential of a connection"| O["Outside systems"]
    K -->|"filters the tools"| M["Model API"]
```

| Door | What goes through | Today | What is missing |
| --- | --- | --- | --- |
| The model door | Every model call of a step | The proxy knows the launch | Nothing for identity. It adds no key yet. |
| The outside door | Every other call of a step to the outside | Not built. A tool holds its own credential. | The gateway of milestone 5: who calls, for whom, which grant, and a record of the call. |
| The record door | What a step writes: its output, artifacts, later a message or the start of a run inside a run | The kernel writes what a step returns | One form for "who wrote this" on every entry. |
| The way in | A person or a program that starts a run, answers a gate or reads an artifact | The command line and the viewer | Milestone 10. A name for each caller, and what each may do. |

The [walkthrough of the advisories](../docs/walkthrough-advisories.md) found one more caller: a trigger and a live data source are not steps, so their calls "go around the gateway". They run in the Platform service, and they need the outside door too.

## What others do

A research agent read the primary sources on 2026-12-21: standards, drafts, product documents and code. What stands out for Loom:

1. **Two names on every call is where the field has gone.** The agent has a name of its own, and the person it works for is a second field. A draft of the IETF, [AI Identity Management System](https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/), says it for the standards world, and the cloud makers ship it. What all of them leave behind is the agent that simply is the person, with the person's own token. The same draft says: "Static API keys are an antipattern for agent identity."
2. **The placeholder and the gateway are now normal.** The sandbox holds a stand-in, and a proxy outside swaps in the real credential for a listed host. [Substrate](https://github.com/agent-substrate/substrate) does it: "Default actor sandboxes execute completely credential-free." Anthropic's [Managed Agents](https://platform.claude.com/docs/en/managed-agents/vaults) do it: "The agent never sees the secret value." Claude Code in the cloud does it for GitHub, where a command reads the token as the plain text `proxy-injected`. The research agent reports the same for the cloud version of Codex. None of them needs an identity provider. They tell callers apart by network address, by a small credential of the session, or by a signed token.
3. **These gateways know which agent, and not for whom.** Substrate says it openly. Of a person's sign-in: "Substrate does not see Alice's SSO token." Of agents that start agents: "This provenance/hierarchy needs to be recorded in the system that calls substrate." Authorization between two of its agents has the status "Future". So the system that starts the work has to hold the chain. For Loom that system is the kernel.
4. **The chain in a token is weaker than it looks.** The base standard for "on behalf of" is [OAuth Token Exchange](https://www.rfc-editor.org/rfc/rfc8693). It can nest earlier actors, but it says of them: "Prior actors identified by any nested "act" claims are informational only and are not to be considered in access control decisions." A newer draft, [transaction tokens](https://datatracker.ietf.org/doc/draft-ietf-oauth-transaction-tokens/), carries one fixed context through a chain of calls inside one trusted system. It is the closest standard form for a run that starts a run.
5. **Leave in a chat is not leave.** The IETF draft: "the agent MUST NOT treat local UI confirmation alone as sufficient authorization." The [A2A protocol](https://a2a-protocol.org/latest/specification/) says the same of its own state for a missing authorization. Anthropic says of the field that names the person in its agent token: "`actor_sub` doesn’t mean that the caller approved the call. The model chooses each call."
6. **Tokens must not be passed on.** The [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization): "MCP servers MUST NOT accept or transit any other tokens." Anthropic, for a gateway in front of tools: "Have a gateway call each tool with its own credential, and never pass the token on."
7. **Narrowing without a server exists, and nobody ships it for agents.** Macaroons, [Biscuit](https://github.com/eclipse-biscuit/biscuit) and [UCAN](https://github.com/ucan-wg/spec) are tokens that their holder can cut down before passing them on, with no call to a server. No agent product that was read uses them, and no outside system accepts them. Where one program is both the giver of names and the door, a table does the same work.
8. **Between organisations, nothing is settled.** A2A leaves the caller to the transport: "Identity information is handled at the protocol layer, not within A2A semantics." The protocol for tools gives the local case no model at all: a local server should "retrieve credentials from the environment". The research agent found a long row of competing drafts from the last months of 2026, some only days old.
9. **On a git forge there are three ways, and no shared habit.** The agent is the author and the person a co-author. Or the person is the author. Or a mix. [GitHub's own agent](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/risks-and-mitigations) takes the first way, signs its commits, links each commit to the session, and adds a rule: it "Prevents the user who asked Copilot cloud agent to create a pull request from approving it." For an automation that a person set up, GitHub turns it around: "Actions taken by a personal automation are attributed to the user who created the automation."
10. **The failures were about leave, not about names.** In the best known case, an agent with one person's valid GitHub token was steered by text in a public issue to copy a private repo into a public pull request. [The report](https://invariantlabs.ai/blog/mcp-github-vulnerability) says: "this is not a flaw in the GitHub MCP server code itself, but rather a fundamental architectural issue". Its fix is a rule on the session: one repo for each session. Simon Willison's name for the pattern is the [lethal trifecta](https://simonwillison.net/2025/Jul/6/supabase-mcp-lethal-trifecta/): private data, text from outside, and a way to send data out.

There is an argument in the field about whether agents need new identity machinery at all. One side says an agent is a workload, and a workload identity with OAuth is enough. The other side says a workload identity proves what a process is, and not who gave it its task or when it must stop. Both agree on the base: build on workload identity, never give the agent the person's credential, keep credentials short-lived. For Loom the argument is easier than for most. A critic of the workload view grants that it fits "concrete, short-lived tasks", and a step of Loom is exactly that. The open question is only at the border.

One open point of the first reading is now closed. [agentgateway](https://github.com/agentgateway/agentgateway) can add a credential to an ordinary HTTP call: its `backendAuth` policy attaches to any backend, and the key can be computed for each request from the answer of an outside service. It can also run as a proxy that a step reaches through `HTTPS_PROXY`. One limit showed up in its documents. In the mode that can open an encrypted connection, the caller cannot be authenticated. In the mode that can authenticate the caller, the connection cannot be opened. So "which launch is calling" and "add a header to an HTTPS call" do not come together in one documented setting.

## What this means for Loom

This part is the view of this note.

### Three questions at every door

One rule for all four doors: before anything passes, the kernel knows who acts, for whom, and with what grant, and it writes the three into the record with the call. The model door has the first of the three today. The other doors are not built, so the rule costs nothing to adopt now.

### The kernel gives every actor its name

A launch is born in the kernel, so the kernel does not have to find out who it is. The name of a launch is its place: the project, the run, the visit of the step, the launch. On one computer the proof is what the proxy uses today, a random token that lives as long as the launch and is worth nothing outside the kernel's doors.

The name should be written as one line that can later become an identifier of [SPIFFE](https://spiffe.io), the common standard for the names of workloads. That costs nothing now and keeps a road open. Nothing else of that standard is needed on one computer.

### "For whom" is a chain in the record

```mermaid
flowchart TB
    A["The start: a person, or an automation and the person who made it"] --> B["Run"]
    B --> C["Visit of a step"]
    C --> D["Launch"]
    C --> E["Run inside the run"]
    E --> F["Visit of a step"]
    F --> G["Launch"]
    D --> H{"Outside door"}
    G --> H
    H --> I["A call with the credential of a connection"]
```

Every launch hangs on a chain that ends at a start. The kernel wrote every link, so the gateway does not read the chain from a token. It looks it up. A step has nothing to forge and nothing to steal, and a model cannot change for whom it works.

Three things follow.

- **The start is a person.** For an automation it is the person who made it, as GitHub does. A program from outside that starts a run is named too, with the person who let it in.
- **A gate answer adds a name and does not change the start.** The record keeps who approved. The run still works for the one who started it.
- **If the chain ever has to leave the kernel,** because a gateway becomes a program of its own, the form to copy is the transaction token: one fixed context that every hop passes on and none can change.

### A step holds no credential, and a grant is set before the run

The engine's first principle says that every path a run can take is declared before the run starts. The same should hold for reach: **everything a run may reach is declared before the run starts. A model can use a grant. It can never widen one.**

A grant has three sources, and a call needs all three.

- **The workflow asks.** Each step names the connections and the acts it needs. This is the `secrets` field of today, grown up.
- **The owner of the connection allows.** A person says that this workflow may use this connection, for these acts.
- **The start may do it too.** In a team, a run cannot do what the person who started it could not do.

A run inside a run gets at most what the step that started it had. On one kernel this is a table. The tokens that can be narrowed with no server are the answer for a day when grants must travel between two installs that share nothing. That day is far, and no outside system would accept them.

### A connector names the acts, and a connection holds the leave

The gateway of Substrate matches host names only. That cannot tell "read an issue" from "merge a pull request": both go to one host. The proxy of Claude Code in the cloud shows the other way. It knows GitHub, so it can refuse to delete a branch, and it serves only the repos of the session.

So the two words of the design get two jobs.

- **A connector** knows one kind of outside system. It names the acts of that system, and it can tell which act a call is. This part of it runs at the gateway, outside the sandbox.
- **A connection** is one account that a person connected. It holds where the credential is found, the hosts, and the acts that are allowed.

A grant then reads as a sentence: this step may push to a branch of this repo through this connection. For a system with no connector, a grant can only name hosts, methods and paths.

### Leave during a run is a gate answer, bound to what was seen

The [sort of real build threads](what-a-thread-is.md#real-build-threads-sorted-into-the-moves) found that a person gives leave in a few words, for a merge or a release. An agent of the usual kind holds the credential and decides alone whether the words covered the act. The standards say that this is not enough, and Loom has the part that is missing: an act that needs leave is a gate.

The answer of such a gate should be kept as a grant with four fields: who gave it, for which act, for which exact thing, and until when. "Which exact thing" matters. [Idea to Code](https://github.com/emil-jacero/idea-to-code) found in its own use that an approval which is bound to no commit lets a later commit ride on it unseen. The kernel checks the grant at the outside door. The model does not judge it.

### Inside Loom, agents write to the record

A step starts from the record, and a step never calls another step. A run inside a run is started by the kernel. A thread, in the direction the owner took, is a record above runs. So inside one install there is no call between agents that would need a credential. What is needed is authorship.

- **One form of "who wrote this" for every entry:** a launch, with its chain, or a person, with the method. Today a gate answer names only its method, and milestone 4 adds the author of an artifact.
- **A reader can then tell** what a person wrote, what a program wrote, and what a model wrote.
- **One more fact comes almost free.** The gateway records what each launch read from outside. So the record knows which launches have read text that nobody in Loom wrote. A rule could build on it: such a launch makes no outward act without a gate. This would cut the third leg of the lethal trifecta. It is an idea, and it is not designed.

### At the border there are two doors

- **The way out.** A call to an agent or a tool server outside is an outside call like any other. It goes through the gateway, with the credential of a connection. No name or token of Loom's own leaves the install.
- **The way in.** A program or an agent outside is a caller with a name that the install gave it. It can do what the way in offers. If it answers a gate, the record names it as that program. It is never recorded as a person.
- **Loom to Loom** is the way out of one install and the way in of the other.

How the agents of two organisations should trust each other has no settled standard, and several drafts compete. Loom should not design this now. If the two doors stay narrow, a standard can be added at a door later, and no step has to change.

### In the world, an agent acts under its own name, for a named person

For a commit, a pull request or a message, there is a target and a first step.

- **The target, decided by the owner on 2026-12-21:** the agent is the author, under an account of its own at the outside system, and the person is named beside it. For a git forge the account is an app. A reader of the forge can then tell the agent's work from the person's, and the forge can apply rules to it.
- **It can be set.** The owner asked that this can be chosen. The connection is the place for it: a connection that holds an account of the agent makes the agent the author, and a connection that holds a person's own credential makes the person the author.
- **The first step, on one computer:** the only credential there is the person's own. So the person is the author and the agent is named as co-author, with the run. This is what happens in the repos of Loom today.

The owner also asked whether the agent's name is shared between runs. It should be, and two names have to be kept apart.

| Name | How long it lives | Who sees it |
| --- | --- | --- |
| The account of the agent at an outside system | As long as the connection. One for an install or a project, and the same for every run. | The outside system and its readers |
| The name of a launch | One launch | Loom only. It never leaves the install. |

A new account for every run would be noise at the forge, and nobody could give it rights or follow its work. So the forge sees one agent. Which run made a commit is said by a line in the commit, and which person it was for by the co-author. The same split is what the sources say: one lasting identifier for an agent, and short-lived proof for each piece of work.

A line in a commit message is a claim that anyone can write. The proof is the forge's own record of which credential pushed, and the record of the call in the journal of the run. A signed statement that says "this run made this commit" is a later step, and it needs a key that the install holds.

### A trigger and a live data source follow the same rules

The owner asked whether triggers should follow the same rules. This note says yes, for both of the callers that are no steps.

- **The same door.** The check of a trigger and the fetch of a live data source call the outside through the same outside door as a step: a connection, a grant, and a record of the call.
- **Who acts:** the automation, or the live data source. No launch exists, so its name is its place in the project.
- **For whom:** the person who made it. This is the rule that GitHub uses for an automation.
- **The grant** is set when the automation or the data source is made. For a live data source the design already asks for the approval of a person, because it uses a credential.
- **The record** needs a place. No run exists when a trigger checks, so the call cannot go into the journal of a run. It belongs to the record of the project.
- **An event has a sender.** An event trigger does not only call out. It takes in something from outside, and that is the way in. Who sent the event has to be known before it may start a run.

The [research on WebAssembly](webassembly-for-workflow-code.md) already gave these two callers "one way out". The next part takes that further.

### One door for all outside data

The owner asked: what if all outside data is forced to flow through one system, for the agent? And where is the line between a tool that is a Dagger module and a tool that is a WebAssembly module: is it whether the tool talks inside or outside?

The first version of this part split a tool that needs both, such as a git push, into two parts: the work in Dagger and the outward act at the door. The owner answered that two parts are more to maintain, and maybe two interfaces. That is right, and the split is taken back. This is the second version.

**A tool is never split.** A tool that needs a computer stays one Dagger module, and it uses its ordinary client: git, curl, a client library. Its calls to the outside go to the door. The door stands in for the outside system, as the model proxy stands in for the model API today. The tool holds a placeholder, and the door puts in the real credential.

**The connector is a small WebAssembly module at the door.** It has one job and one interface: it looks at a call and says which act it is. The kernel then checks the grant, adds the credential and records the call. A module is the right form here for the reason the earlier research found: it can reach nothing but what its host hands it. So a connector that somebody else wrote, or that an agent wrote, can judge a call and can do nothing else.

**Code that needs no computer can be a module too.** The check of a trigger and the fetch of a live data source run when no run is running, and they should start in milliseconds. They are modules in the Platform service, and their one way out is the same door.

| Code | Where it runs | How it reaches the outside |
| --- | --- | --- |
| A tool that needs a computer: files, a shell, a compiler, git | A Dagger module, in the sandbox of a launch | Its ordinary client calls the door. It holds a placeholder. |
| A connector: it names the act of a call | A WebAssembly module at the door | It reaches nothing. It only judges. |
| Code that needs only a way out: the check of a trigger, the fetch of a live data source, maybe a small tool of a step | A WebAssembly module, in the Platform service or the kernel | One function of the host, which is the door |

So the line is close to the one the owner drew. Code that works inside is Dagger. Code that stands at the border, or needs nothing but the border, is WebAssembly. And one connector serves a step, a trigger and a live data source.

What one door for all outside data gives:

- **Everything that came in is kept.** The door can keep each reply as a capture, which the [design of the artifacts](../docs/artifacts.md) asks for.
- **The record knows what each launch read from outside.** The rule against the lethal trifecta, above, builds on this.
- **A replay never acts on the world.** Milestone 7 needs every outside call in the record.

What it does not give, and what was wrong in the first version:

- **A module does not close the network of a container.** The first version said that the door then holds whatever Dagger can close. That was too much. The credentials are safe either way, because a container holds only placeholders, and a call that goes around the door carries nothing of worth. But a container with an open network can still send private code out, and can read what the door never sees. So "all outside data" still rests on whether the network of a container can be closed.
- **A container still reads from outside when it builds.** It fetches packages and base images. Those reads need no credential. With a closed network they have to go through the door too, or come from a cache.
- **A client must let itself be pointed at the door.** Git and most client libraries take another address. A client that does not needs the other way: the door opens its encrypted call, which needs a certificate authority in the container.
- **A connector must understand its system well enough.** To tell a push from the removal of a branch, it has to read the body of a git call. A connector that reads too little lets the wrong act through.
- **The language question comes back.** The earlier research found that Go with wazero and Rust with Wasmtime are two different roads.

This was tried on the same day. The result is in [The experiment on the door](#the-experiment-on-the-door).

### One computer and a team

The names and the chain are the same in both. Only the proof changes.

| | One person, one computer | A team, on a cluster |
| --- | --- | --- |
| A person | Whoever runs the command. No sign-in. | A sign-in through an identity provider. |
| A launch | A line in the journal and a random token | The same name. The proof is the sandbox, or a short signed token. |
| The giver of names | The kernel | The kernel, with a signing key and published public keys |
| A grant | The workflow, and a local file of connections | The same, and the roles of the project |
| A connection | Belongs to the person | Belongs to a person, to a project, or to the agent itself |
| The outside door | The kernel's proxy, grown, or agentgateway beside it | The same, one for each sandbox |

## The experiment on the door

The owner chose this experiment on 2026-12-21. It asks two things. Can a tool stay one part, with its ordinary client, when every outside call has to pass the door? And can the part that names the act be a WebAssembly module? It calls no model.

**What was built.** Three small programs, about 400 lines of Go together.

- **A fake forge:** repos served by git's own HTTP backend, behind one credential.
- **A connector for git:** a WebAssembly module with one function. It gets the method, the address and the start of the body of a call. It answers with the act, the repo and the branches. It can make no call.
- **The door:** a stand-in for the kernel. A tool calls the door in place of the forge, at an address that holds the token of its launch. The door finds the launch, asks the connector, checks the grant, adds the credential, passes the call on and writes one line to a journal.

Two launches were set up. Launch A may read and push one repo. Launch B may only read it. The step ran once as a plain process and once inside a Dagger container.

**What happened.**

| What the step tried | Result |
| --- | --- |
| A: clone, commit and push a branch, with plain git | Worked, from a process and from a Dagger container |
| B: push | Refused by the door |
| A: remove the branch | Refused. The connector read the commands in the body of the push. |
| A: push a tag | Refused |
| A: clone a repo it has no grant for | Refused |
| A token that the door does not know | Refused |
| A call around the door, straight to the forge | Refused by the forge. From the Dagger container the forge could not even be reached. |

None of the refused acts reached the forge.

**What it shows.**

- **A tool stays one part.** Nothing was changed in git. Its remote address is the door.
- **The step held no credential, and not even a placeholder.** Git sends a credential only when it is asked, and the door never asks. The step holds its address at the door, which is what a step holds for the model proxy today.
- **A module can judge a real protocol.** The connector is 130 lines. It told a read, the push of a branch, the removal of a branch and the push of a tag apart. When it cannot read a call, it says "unknown", and the door refuses.
- **The record has the three answers.** Each call is one line: the launch, for whom, the connection, the act, the repo, the branches. The credential is in no folder of a step, not in the journal and not in Dagger's output.
- **The door is cheap.** The connector took a median of 4.4 ms for a call, with a fresh instance each time, so that one call leaves nothing behind for the next. A whole call through the door took 7.5 ms. A clone took 42 ms through the door and 25 ms straight. The module came from the Go toolchain. The earlier research measured a module in Rust that starts thirty times as fast.

**What it found on the way.**

- **The network of a Dagger container is open.** From inside the container, a page on the internet answered. The door protected the credential. It did not keep the step from the internet. This is the weak point named above, now seen.
- **A Dagger container holds a token of Dagger's own.** Its variables include `DAGGER_SESSION_TOKEN`. What a step could do with it was not looked into.
- **The address is itself a secret.** Git writes the address of its remote, with the token of the launch in it, into the folder of the clone. The token is worth nothing after the launch and nothing outside the door. But it must not end up in an artifact.

**What it does not show.** The forge was a fake one on the same computer, over plain HTTP. Not tried: an encrypted call to a real forge, a large push, git over SSH, a client that cannot be pointed at another address, a grant for single branches, and a model that calls the tool.

The code and the full output are in [research/experiments/outside-door](https://github.com/emil-jacero/loom-design/tree/main/research/experiments/outside-door).

## What it costs, and where it is weak

- **A name does not fix a wide grant.** A step that is tricked by a hostile page can use its whole grant, with a perfect identity. The grant for each step has to be small, and that is work for every author of a workflow.
- **Without a closed network, the outside door is a courtesy for a container.** A Dagger container can reach the internet directly: the experiment saw it. So a step can go around the gateway. A second experiment found that the network can be closed, in two ways, and that a step can also go around through Dagger's own API unless that is turned off. See [Closing the network of a Dagger container](network-of-a-dagger-container.md). The credentials are safe either way, because a step holds only placeholders. What is not safe is the data: a container with an open network can send private code out.
- **Some secrets cannot be swapped in.** A placeholder works for a header. It fails for a secret that signs, such as a cloud request signature, a git push over SSH or a signing key. Anthropic lists this limit for its own vaults. Such an act must happen outside the sandbox, or the secret must be handed to the step, which is the riskier kind.
- **What comes back is not covered.** "Substitution is outbound only", as Anthropic says: a token in a reply reaches the sandbox. So a sign-in and the renewal of a token must never run inside a step.
- **Opening encrypted calls has a price.** The gateway needs a certificate authority of its own in every container, and a tool that ignores the proxy settings reaches nothing.
- **Gates for leave cost attention.** If every outward act asks, a person approves without reading. Which acts need a gate is a design question of its own.
- **A chain that is a table works for one kernel only.** It holds on one computer and on a cluster where the gateways ask the kernel. It does not reach across two installs.
- **This is much design for a system of one person.** On one computer nearly all of it is one table and one token. The risk is to design a team before the gateway exists.
- **The field moves by the week.** Several of the drafts that were read are weeks old, and one is days old. Nothing in this note should be built on a draft.

The smallest first step that keeps every road open has three parts, all inside milestone 5: the name of the launch and its chain in the record of every outside call, a grant for each step in the workflow that names a connection and its hosts, and a record of each call that never holds the secret.

## What is still open

- Which word the engine uses for the digest of a visit in milestone 7, so that "identity" means one thing.
- For whom a run works in a team, when a second person answers its gate or writes into its thread.
- Who owns a connection: a person, a project, or the agent itself. One maker names all three.
- What happens to a grant when a workflow gets a new version: whether the owner of the connection is asked again.
- How long a grant from a gate lives: one act, one run or one thread.
- Whether the part of a connector that acts, such as a push to a forge, can run at the gateway, so that no step needs a secret that signs.
- Whether an install gets a key of its own: to sign what its runs made, and to be known to an outside system with no shared secret.
- How a trigger and a live data source, which are no steps, use the outside door.
- How Loom makes sure that a command which a model chose never holds the token of Dagger's own. With that token, a step had the engine fetch a page for it.
- How the address of a launch at the door is kept out of what a step writes.
- Which acts need a gate before they leave Loom, and who sets that: the author of the workflow, the owner of the connection, or both.
- Whether a small tool of a step, which only calls an outside system, should be a module or a Dagger module.
- Where the record of an outside call is kept when no run exists, as for the check of a trigger.
- How the sender of an event is known before the event may start a run.

## Experiments to run

These add to the experiments in [Secrets and the gateway](secrets-and-gateway.md).

| Experiment | What it shows |
| --- | --- |
| Let the kernel's proxy record the launch, the run and the start for one call that is no model call. | Whether the chain is as cheap to look up as this note says. |
| One setting of agentgateway that tells two launches apart, opens an HTTPS call and adds a different credential for each. | Whether it can be the outside door, or whether the kernel's own proxy has to grow. |
| A push to a git forge from a step that holds no credential, over HTTPS through the gateway. | Whether the most common outward act of the Software Factory works with a placeholder. |
| A commit with an app as the author and a person as co-author. | What the forge shows, and which review rules then apply. |
| A workflow in which one step may read through a connection and another may write. | Whether a grant for each step can be written and checked. |
| Done on 2026-12-21: a door with a connector for git as a WebAssembly module, and a step in a Dagger container that pushes with its ordinary git. See [The experiment on the door](#the-experiment-on-the-door). | A tool can stay one part, a module can judge a real protocol, and a call through the door costs a few milliseconds. |
| The same door in front of a real forge, over an encrypted connection. | Whether it holds outside a test. |
| Done on 2026-12-21: close the network of a Dagger container to everything but the door. See [Closing the network of a Dagger container](network-of-a-dagger-container.md). | "All outside data" can be made true on one computer, in two ways. |

## How this was made

- The engine was read at commit `f962e41`: the roadmap, the schema of a workflow, and the decision records on the model proxy, the methods of a gate and the viewer. The design documents of loom-design were read as they are on `main`.
- A research agent read the outside sources on 2026-12-21 and wrote a long note with a quote and an address for each claim. That note is in no repo.
- Every sentence quoted here was then checked by hand against its page, on the same day. The pages are those of Substrate, the IETF draft on AI identity, A2A, the Model Context Protocol, Anthropic, GitHub, Invariant Labs and agentgateway. The sentence from OAuth Token Exchange is quoted from the standard.
- Not checked by hand, and given as the research agent reported them: what the cloud version of Codex does, the count of competing drafts, the three ways on a git forge beyond GitHub's own agent, and the words of the critic of the workload view.
- The experiment on the door was written and run on 2026-12-21, with Go 1.27.5, wazero 1.12.0, git 2.56.1 and Dagger v1.0.0-beta.28. The step ran as a plain process and inside a Dagger container. No model was called.
- Several sources are drafts or beta documents from the last weeks of 2026. They can have changed by the time this is read.
