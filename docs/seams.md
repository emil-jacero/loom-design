# Where the threads meet

This document fixes the places where two parts of Loom meet, so that several threads can build at the same time. A **thread** here is one piece of building work, done by one agent. A **seam** is a place where the work of one thread uses the work of another, such as the way in which the Pane reads an artifact from the engine.

Each seam says what exists today, what the threads build against, and which thread owns it. Everything that is not a seam is left to the agent of its thread, which decides it and writes it down.

**Status: a proposal by an agent, 2026-12-23.** Brought up to date on 2026-12-25 with what was built. Built and on `next`: Step contract, Gateway, Way in, Step kinds, Pane, Platform service, Playback, and of the Software workflow the thread `repo-work`. Not built: `feature-to-pr`, which the owner left to the Software Factory on 2026-12-24, and the Lab, which the owner paused on that day. Seam 10 was written anew on 2026-12-26, after the design of the Software Factory. The owner decided the frame on 2026-12-23:

- The work covers the roadmap of the engine without milestone 12, Teams. The Lab, milestone 9, comes last.
- Threads merge into a branch `next` with no approval by the owner. The branch `main` waits for the owner.
- Threads may make small test runs that call a model. The recall tests of milestone 8 need the word of the owner first.
- The threads use Towpath. The owner approves the plan of each thread, which is its high-level design. After that the agents are in full control.

## The threads

| Wave | Thread | Milestone | Needs first |
| --- | --- | --- | --- |
| 0 | **Step contract:** a step says what it takes in and what it gives out | 4 | The change `gate-link`, which is being built |
| 1 | **Gateway:** one door to the outside, with secrets and grants | 5 | Step contract |
| 1 | **Way in:** the web API of the engine, and its news | 10 | Step contract |
| 1 | **Step kinds:** a plain program as a step, and a workflow inside a workflow | 6 | Step contract |
| 1 | **Pane:** views, panels, cards and templates | 11 | Nothing. It starts on made-up data. |
| 1 | **Recall tests:** the plan and the programs of the experiments | 8 | Nothing. It stops before the first scored run. |
| 2 | **Platform service:** triggers, automations, live data, and the workflow that scores advisories. It is four threads of Towpath: `advisories`, `outside-door`, `automations` and `pane-on-engine`. | 11 | Way in, Gateway. `advisories` needs neither. |
| 2 | **Software workflow:** from a feature to a pull request. It is two threads of Towpath: `repo-work`, a step that changes the code of a repo, and `feature-to-pr`, the workflow. | 6 | Step kinds, Gateway |
| Later | **Factory screens:** threads, inbox, questions and reviews. The owner put them off on 2026-12-23, because Towpath and Plannotator do that job for now. Since 2026-12-26 they have a [design](software-factory.md) with a store of its own, so they need no seam of the engine. | Part three | Nothing of the engine |
| 2 | **Playback:** go on from a step of a finished run, with something changed. The thread is `playback`. | 7 | Step contract, Gateway, Step kinds |
| 3 | **Lab:** try a change to a workflow on recorded runs | 9 | Playback |

```mermaid
flowchart LR
    SC["Step contract"] --> GW["Gateway"]
    SC --> WI["Way in"]
    SC --> SK["Step kinds"]
    WI --> PS["Platform service"]
    GW --> PS
    PN["Pane"] --> PS
    GW --> SW["Software workflow"]
    SK --> SW
    FS["Factory screens"]
    GW --> PB["Playback"]
    SK --> PB
    PB --> LB["Lab"]
    RT["Recall tests"]
```

A thread of a later wave may start earlier against the seam, with a stand-in for the part that is missing.

## Seam 1: the web API of the engine

**Owned by** Way in. **Used by** Pane, Platform service.

**Today:** the viewer (`loom view`) has a web API under `/api`. It lists runs, starts and abandons one, follows one as a stream, and lists workflows. The change `gate-link` adds an answer to a gate and the reading of an artifact of a run.

**The seam:** this API grows into the way in. There is no second one. Every program outside the `loom` command uses it, and none reads the store.

| Call | What it does |
| --- | --- |
| `POST /api/runs` | Starts a run: the workflow, its inputs, who started it, and a key. A second start with the same key gives back the first run. |
| `GET /api/runs`, `GET /api/runs/{id}` | As today |
| `POST /api/runs/{id}/answer` | Answers a gate, as `gate-link` builds it |
| `GET /api/gates` | The gates that wait, over all runs |
| `GET /api/artifacts` | A list by rule, see seam 4 |
| `GET /api/artifacts/{address}` | The facts and the list of revisions. For a project artifact, `counts` is the number of the revision that a later run reads when it names none, or `null`. |
| `GET /api/artifacts/{address}/content?revision=N` | The bytes of one revision, with its media type |
| `POST /api/artifacts/{address}` | A new revision, written by a person or a program |
| `POST /api/feedback`, `GET /api/feedback?artifact=…` | A record of feedback, and the records on one artifact |
| `GET /api/news?after=N` | See seam 2 |
| `POST /api/outside-calls` | A call to the outside through the gateway, for a program that is no step. It names its actor and its grants. A refusal of the gateway is 403. |
| `GET /api/costs?run=&started_by=&since=` | What runs cost. `cost` is `null`, and never 0, when the cost of one call is not known. |
| `GET /api/runs/{id}/go-on`, `POST /api/runs/{id}/go-on` | What can be changed when a finished run goes on from a step, and the start of the new run, see seam 8 |

- Every field stands in the [reference of the engine](https://github.com/emil-jacero/loom-engine/blob/next/docs/reference.md).
- Data is JSON. An error is `{"error": "<a sentence>"}` with a fitting HTTP status.
- The rules of ADR 0023 hold: the loopback address by default, and a token on every other address.
- A field may be added at any time. A field is never renamed or removed while the threads are at work.

## Seam 2: news

**Owned by** Way in. **Used by** Pane, Platform service.

**Today:** the stream of one run sends the whole run again each time it changes. Nothing tells of all runs. Every entry of the journal has a number that grows over all runs.

**The seam:** `GET /api/news?after=N` is a stream of server-sent events. The id of each event is the number of its journal entry. A program that was away asks again with the last number that it saw, and misses nothing.

| Event | Fields |
| --- | --- |
| `run` | The run, its workflow, its status and its step |
| `gate` | The run, the step, the gate kind, and whether it opened or closed |
| `revision` | The address, the number, the kind and the media type |
| `feedback` | The address and the number of the revision, and the id of the record |

An event says that something changed. The program then reads the thing itself through seam 1.

## Seam 3: what a step takes in and gives out

**Owned by** Step contract. **Used by** every thread that writes a workflow, and Playback.

**Today:** a step gets the output of every earlier step, and hands over its artifacts as text. The last change of milestone 4 is planned to change both.

**The seam:** each step of a manifest gets two new fields.

- **`takes`** names what the step gets: an input of the run, a memory, the answer of a gate, or a thing that a named step gave. The kernel hands over that, and nothing else.
- **`gives`** names what the step hands over. Each entry has a name, a kind when it has one, and a media type.

A thing that is no text travels as a file and not inside the JSON of the step. The kernel stores it under its digest, as it stores every other artifact.

The other threads build against the two names `takes` and `gives`. How a file reaches a step is up to the thread.

## Seam 4: the kind of an artifact, and a list by rule

**Owned by** Step contract for the declaration, and Way in for the list. **Used by** Pane, Platform service.

**Today:** a revision has open facts. It has no kind.

**The seam:**

- **The kind** is said in `gives`, such as `advisory-score`. The kernel writes it on the revision as the fact `loom.kind`.
- **The fields of a kind** are declared in the manifest, under `kinds`: a name, a type (`text`, `number`, `time` or `one_of`) and the place of the value in the JSON of the artifact. The kernel reads the values when it stores the revision. An `one_of` sorts in the order in which its values are declared.
- **The form** of an artifact, such as a table or a video, follows from its media type. It is not declared apart.
- **A rule** is a query: `GET /api/artifacts?kind=advisory-score&where=severity:important&sort=-severity,-time`. It answers with the newest revision of each artifact, its facts, the values of its fields and its corrections.

## Seam 5: who acts, and for whom

**Owned by** Gateway. **Used by** every thread that writes a record.

**Today:** a record knows "a run" or "a person", with no name.

**The seam:** one form for the author of anything, from [identity and the gateway](identity-and-the-gateway.md):

```json
{"kind": "launch", "name": "run/r-3fa91c/step/build/visit/2/launch/1", "for": {"kind": "person", "name": "local"}}
```

- `kind` is `person`, `launch`, `automation`, `live-data` or `program`. When [Awareness](awareness.md) is built, `collector` joins them, and `awareness` for the call that writes the copy of the Map and for reading the texts of the Handbook.
- `for` is the start of the chain. It is left out when the actor is the start itself.
- With one person on one computer, the person has the name `local`.
- A run keeps this form as `started_by`. A run inside a run also keeps the visit that started it, as `parent`.

## Seam 6: a call to the outside

**Owned by** Gateway. **Used by** Software workflow, Platform service, Playback.

**Today:** the proxy of the kernel stands before the model API only. A step gets a secret as a value.

**The seam:**

- **A step names what it may reach** in its manifest, under `grants`: a connection, the acts, and on what. For reads with no credential it names hosts.
- **A step gets an address, never a credential.** The kernel hands it to the function `run` as the argument `connection_<name>`, a Dagger secret, because nothing outside a module can set the environment of its container. The module sets it on its container as `LOOM_CONNECTION_<NAME>`. A step that may read from hosts gets the argument `gateway_proxy`, the address of its web proxy.
- **A connection** is an entry in a local file of the person, outside every repo. It names the connector, the hosts, and where the credential is found.
- **Each call is a journal entry,** `loom.outside_call`, with the actor of seam 5, the connection, the acts with the things they act on, the grants that allowed them, the outcome, and the digest of the kept reply. Before a call goes out there is also `loom.outside_call.start`. A step's read by host has no kept reply, because it stays encrypted.
- **A caller that is no step,** such as a trigger, uses the same gateway through `POST /api/outside-calls` of seam 1.
- **A grant can read a value of a memory,** such as `{memory:repo/repo}`. The kernel puts it in before the step is launched, and only from a revision that a person made. A run that goes on works it out anew.
- **The three fields of a model call** that milestone 5 brings are the time to the first word, what changed since the call before, and the prices of the day. The [note on the numbers of a model call](../research/model-call-numbers.md) holds them.

## Seam 7: the kinds of a step

**Owned by** Step kinds. **Used by** Software workflow, Platform service.

**Today:** a step is `agent` or `gate`.

**The seam:** two more kinds.

- **`process`** runs a module with no model. It has the same `takes`, `gives`, `grants` and outcomes as an agent step.
- **`workflow`** starts a run inside the run. It names a workflow and binds its inputs. The outer step ends when the inner run ends, and gives what the inner run delivered. With `each`, it starts one inner run for every item of a list.

**What `feature-to-pr` adds, not built:** a `process` step can have ways on of its own, such as "next" and "last". It names them in the manifest, as a gate names its answers. With them a program can lead a run round a loop, always under a limit.

**The change of a repo** is an artifact of the kind `change`: text that `git apply` reads, with the commit that it belongs to. `repo-work` owns this kind. It is always the whole change since that commit. Three modules work with it, and any workflow can use them, as `fix-bug` does:

- `code-fetch` reads the repo and gives its files at one commit.
- `code-build` has a model change the code, and gives the change.
- `code-check` runs the tests of the repo on the change and gives a verdict: `passed`, `failed`, `weakened`, `does-not-apply` or `empty`.

What a person writes about a repo, such as its image and its test command, is one JSON artifact, bound as the memory `repo`.

## Seam 8: the digest of a step

**Owned by** Playback. **Used by** Lab.

**Today:** a visit of a step has a place in its run, and no name that holds over runs.

**The seam:** each visit gets a **step digest**, made from the step, the digest of its module, and the digests of what it took in. The word "identity" stays for who acts. The digest is written into the entry `loom.step.start` of each launch, with `made_from`, the parts that it was made of. To compare visits of two runs, compare these parts.

- The id of the run stays out of it. The answer of a person at a gate counts with the time at which it was given, so two passes of a loop never have the same digest.
- The date that a step sees is an input, which the kernel gives.
- **A run that goes on from a step of another run is a new run.** A table says from which run and which visit each earlier step was taken. The old run never changes, and nothing is copied. So the cost of the earlier steps stays with the old run.
- **It waits for a person** before a step that would change something outside, and before a step that holds a key itself.
- **A yes in it counts.** The lessons that a person approves in such a run are the ones that later runs read. So Loom refuses to go on where a yes would change nothing, would be about something else than the person sees, or could take away what they approved in between.

## Seam 9: automations, and what the Platform service keeps

**Owned by** Platform service. **Used by** Pane.

**Today:** built, as `loom-platform serve`.

**The seam:**

- **An automation is an artifact** of the kind `automation`: its trigger, its workflow, its inputs and its budget. A change is a new revision, and a run records in `started_by` which revision started it, such as `new-advisories@3`. So the cost of an automation is the sum over its revisions.
- **A view layout and a template are artifacts too,** of the kinds `view` and `template`.
- **The Platform service keeps its own small store** for what a trigger has seen and for what waits. It holds no copy of anything that the engine keeps.
- **The key of a start** (seam 1) is made from the automation and the event. So one event never starts two runs. One exception: an item whose run asked the model and never got an answer starts again (owner, 2026-12-25).
- **Only a revision that a person wrote is followed,** for an automation and for a live data source. What a run writes there waits until a person takes it over.
- **A time that was missed** starts one late run, and not one for each missed time.
- **A schedule waits** while its last run asks the person (owner, 2026-12-25).
- **A run that a person lets go on belongs to the person.** It is in no budget of an automation, and no schedule waits for it.
- **The card of lessons** shows as learned only what `counts` of seam 1 names.
- **The Platform service serves the Pane** and passes its calls on to the engine.

## Seam 10: a thread of the Software Factory

**Owned by** the Software Factory. **Used by** nothing yet.

**Today:** a [design](software-factory.md) of 2026-12-26. The agents of the Software Factory are Claude Code in sandboxes of its own, and not runs of the engine. So this seam is smaller than it was first drawn.

**The seam:**

- The Software Factory keeps the thread, with its state and its documents, in a store of its own. The engine knows nothing of it.
- That store inherits the artifact system of the engine and refines it. What it takes over is not designed yet. It is a subject in the [list of deep dives](../deep-dives.md#16-the-artifact-system-and-a-journal).
- An agent that is built on the engine can join later. Then a run that belongs to a thread carries the fact `thread` with its id, set at the start. A gate of such a run reaches the person as a request in the Inbox, and the answer goes back through seam 1.
- What agents ask of a person goes through [Messages](messages.md), a part of its own since 2027-01-02. Both products send into it, so it will need a seam with each of them. Neither is written yet.

## Rules for all threads

**Files of the engine.** Most changes of the last days touched the same few files. So each of these has one owner in each wave. Another thread that needs a change there asks the owner, or makes the smallest change and says so.

| Files in `loom-engine` | Wave 0 | Wave 1 | Wave 2 and 3 |
| --- | --- | --- | --- |
| `envelope.go`, `manifest.go`, `topology.go`, `schema/workflow.cue` | Step contract | Step kinds | Playback, then Lab. `feature-to-pr` adds the ways on of a step. |
| `loop.go`, `next.go`, `runner.go` | Step contract | Step kinds | Playback, then Lab |
| `proxy.go`, `calls.go`, `dagger.go` | | Gateway | Gateway |
| `internal/view/`, the web API | | Way in | Way in |

**The store.** `sqlite.go` belongs to nobody, and every thread needs it. A thread puts its own tables and its own queries into a file of its own beside it. It adds a table or a column, and never changes or removes one.

**`main.go`.** A new command gets a file of its own. `main.go` gets one line for it.

**Merging.**

- Each thread works in a git worktree of its own, on a branch of its own, and with a Dagger engine of its own.
- It takes in `next` at least before each pull request.
- A pull request into `next` needs two things: the tests and the checks of the repo pass, and the Verify phase of its thread has passed.
- One pull request merges at a time.
- When a merge breaks `next`, its thread repairs it before anything else merges.

**A change of a seam.** A thread that must change a seam changes this document first, in a pull request of its own, and tells the threads that use the seam.

**Towpath and the swarm.** Each thread is one or more threads of [Towpath](https://github.com/emil-jacero/towpath), each with an approved plan and a journal of its own. It builds, verifies and ships by itself. The agents may also share a swarm of Plannotator. Then they say four things there: a change of a seam, a file of another thread that they must touch, a pull request that is about to merge, and a merge that broke `next`. With no swarm, the journals of the threads and the pull requests tell the same.

**What a thread decides alone:** everything that is not a seam. It writes each decision into its journal with the reason, and the ones that a later thread needs into the place for decisions of the repo.

**What goes to the owner:**

- Something that cannot be undone, or that other people see: a message sent, a release, a new public place.
- Money beyond the small test runs.
- A change of what the owner decided before.
- What a screen looks like, when no mock shows it.
