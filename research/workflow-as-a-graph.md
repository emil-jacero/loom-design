# A workflow as a graph without loops

This is a research note, not a design. Dagger, on which the Loom engine is built, organises its work as a directed acyclic graph: a graph whose arrows never lead back to where they started. This note asks:

> Can a workflow of the engine be described as such a graph, as Dagger describes work, when a workflow must branch and loop?

## The short answer

- **One run is already such a graph.** Every visit of a step is a new entry in the record of the run. A step that is visited three times gives three entries. This holds for every system that was read.
- **The description is another matter.** Dagger's graph holds no branch and no loop. The program that calls Dagger decides, and the graph only grows. For Loom, the kernel is that program.
- **A capped loop can be unrolled, as expected.** A small program unrolled every workflow of the engine into a graph without loops. A loop becomes a chain of branches.
- **But the unrolled graph is too large to be the description.** It grows with the product of the caps. An invented software workflow of 9 steps became 1350 nodes. One run of it is at most 38 steps long.
- **No system that was read unrolls a loop before the run.** Airflow and Argo insist on a graph without loops, and both still keep a loop in the description. They build each pass while the run goes, under a cap.
- **A branch in a graph costs at the join.** Every graph system has a state "skipped", and rules for a step whose parent was skipped. Several report trouble with these rules. The engine has no such problem today, because a run is at one step at a time.
- **What is worth taking from Dagger** is not the form of the description. It is the form of the record: each step of a run gets an identity from what it is and what it took in, and the record grows as the run goes.

## The words

| Word | Meaning in this note |
| --- | --- |
| Graph without loops | A directed acyclic graph, often written DAG. Nodes, and arrows between them that never lead back. |
| Description | What a person writes before any run: the steps, and where each outcome leads. In the engine this is `workflow.json`. |
| Record of a run | What happened in one run, step by step. |
| Cap | The largest number of times a run may enter a step. In the engine this is `max_visits`. |
| Unroll | To replace a loop by copies of its steps, one copy for each pass, so that no arrow leads back. |
| Join | A step that comes after two or more branches. |

## What the engine does today

The kernel holds the flow of a workflow as data. A run is at one step at a time. The kernel keeps a count of visits for each step, and it works out the next step from three things: the description, the step the run is at, and how that step ended. A step ends in one of five outcomes, and a gate ends in one of its answers ([`internal/kernel/next.go`](https://github.com/emil-jacero/loom-engine/blob/de7cdeb/internal/kernel/next.go)).

A description may hold a loop. The deep research workflow has one: when a person sends the plan back, the run goes back to the step that wrote it.

```mermaid
flowchart LR
    S["scope (at most 3 visits)"] -->|done| P{"plan"}
    P -->|revise| S
    P -->|approve| R["research"]
    R -->|done| W["write"]
    W -->|done| D["deliver"] --> E@{shape: fr-circ, label: " "}
```

Three rules keep this safe.

- **Every loop has a cap.** The engine refuses a description in which a loop has no capped step.
- **Past the cap, the step ends as "limit".** The run then follows the transition for that outcome, or it is abandoned.
- **The cap counts all visits in a run.** It does not start again on a new round of an outer loop.

The engine took no ready-made workflow engine for this, and gave the reason in a decision record: "Loom's workflow is data" ([ADR 0005](https://github.com/emil-jacero/loom-engine/blob/de7cdeb/docs/adr/0005-no-workflow-engine.md)). The same record names a warning sign: "a fifth kind of step or a guard language" would mean that the flow stops being data.

## How Dagger's graph works

The facts below are from the source of Dagger at the version that the engine uses, `v1.0.0-beta.28`, and from its documents.

**A node is one call, and an arrow is an input.** The unit is a `Call`: "a function call, including all inputs necessary to call it again". It holds the object it is called on, a name, the arguments and the module. It has no field for a condition or for a loop ([`call.proto`](https://github.com/dagger/dagger/blob/v1.0.0-beta.28/dagql/call/callpbv1/call.proto)). A call names its inputs by their digests, so an input must exist before the call. That is why the graph cannot have a loop.

**The identity of a node is a digest of what it is and what it took in.** Two equal calls are one node, and the second one gets the stored result. A call that failed is not stored, so it runs again ([`cachebasics.md`](https://github.com/dagger/dagger/blob/v1.0.0-beta.28/internal-docs/cachebasics.md)).

**Nothing runs until a value is asked for.** "Nothing executes until you `await` a leaf operation" ([Python SDK](https://docs.dagger.io/reference/sdks/python/)).

**A branch is written in the program that calls Dagger.** The program asks for a value, decides in its own language, and then makes more calls. Only the calls of the path that was taken exist in the graph. "Dagger modules handle errors in the same way as the language they are written in" ([error handling, v0.21](https://docs.dagger.io/0.21/extending/error-handling/)).

**A loop is written there too, and it unrolls into more nodes.** Dagger's own example builds a matrix with two `for` loops, and each pass adds calls ([cookbook, v0.21](https://docs.dagger.io/0.21/cookbook/builds/)). A pass is a new node only when it differs from the pass before. An equal call that already succeeded is not run again.

**The one loop in Dagger's interface is hidden inside one node.** `LLM.loop` runs a model against its tools until the model ends its turn. In the source it is an ordinary `for` loop inside one call, with a cap that is optional. Each pass is written down afterwards as further nodes ([`core/llm.go`](https://github.com/dagger/dagger/blob/v1.0.0-beta.28/core/llm.go#L2493-L2534)).

**The graph lives for one session.** What stays afterwards is a cache, and Dagger says of it: "If the engine crashes or is killed ungracefully, losing the cache is acceptable. It is just a cache." ([`cache_persistence.md`](https://github.com/dagger/dagger/blob/v1.0.0-beta.28/internal-docs/cache_persistence.md)). Nothing in Dagger waits for days and goes on after a restart. A design proposal of the team says it plainly: "No checkpointing machinery" ([`async-agents.md`](https://github.com/dagger/dagger/blob/v1.0.0-beta.28/hack/designs/async-agents.md)).

What follows from these facts is an inference of this note: the flow of a workflow is not a graph in Dagger's sense before it runs. One run of it is. A kernel that holds the flow as data and calls Dagger once for each step stands where every program that calls Dagger stands. The engine does not depart from Dagger here. It uses Dagger as Dagger is meant to be used.

## The experiment: unrolling

A small throwaway program reads a `workflow.json` and unrolls it. It follows the rule of the kernel. A node of the unrolled graph is one state of a run: the step, and the counts of visits so far. Every transition raises a count, so no arrow can lead back.

This is the deep research workflow, unrolled. The loop is gone, and its three passes are a chain of branches:

```mermaid
flowchart LR
    S1["scope, visit 1"] --> P1{"plan, visit 1"}
    P1 -->|approve| R1["research"] --> W1["write"] --> D["deliver"] --> E@{shape: fr-circ, label: " "}
    P1 -->|revise| S2["scope, visit 2"] --> P2{"plan, visit 2"}
    P2 -->|approve| R2["research"] --> W2["write"] --> D
    P2 -->|revise| S3["scope, visit 3"] --> P3{"plan, visit 3"}
    P3 -->|approve| R3["research"] --> W3["write"] --> D
    P3 -->|"revise: cap reached"| A["abandon"] --> E
```

Four steps became twelve nodes. The steps after the loop appear three times, because a run that revised twice is in another state than a run that revised never.

The program ran on the five workflows of the engine, and on invented workflows that were written only to see how the size grows.

| Workflow | Steps | Caps | Nodes when unrolled | Longest run, in step visits |
| --- | --- | --- | --- | --- |
| `cve-severity`, `tender-sort` (engine) | 1 | none | 1 | 1 |
| `recall` (engine) | 2 | 3 | 6 | 6 |
| `deep-research`, `stub` (engine) | 4 | 3 | 12 | 8 |
| Two loops, one after the other (invented) | 4 | 3 and 3 | 24 | 12 |
| A loop inside a loop (invented) | 4 | 3 and 9 | 90 | 24 |
| A loop inside a loop (invented) | 4 | 10 and 100 | 3730 | 220 |
| A software workflow: plan, build each slice, verify and fix, ship (invented) | 9 | 3, 8 and 4 | 1350 | 38 |

What the numbers show:

1. **Every workflow unrolls.** The picture "a loop is finite, so it is a chain of branches" is right.
2. **The unrolled graph grows with the product of the caps.** Loops that follow each other add up. Loops that sit inside each other, or that share a step, multiply.
3. **One run stays short.** A run walks one path. Its length grows with the sum of the caps.
4. **A smaller picture is not safe.** One node for each visit of a step, with no counts of the other steps, gets a loop as soon as a loop sits inside a loop.

So the unrolled graph is a good check and a poor description. A program can make it when it is wanted. No person should write it or read it whole.

### A use for it: showing a workflow to people

Because a program can make the unrolled graph from the description, a tool can show a workflow "as if every branch and every loop went to its end". Three things can be made this way, and none is written by hand.

- **The numbers.** How long the longest run can be, and how many different runs exist. The longest run, times the budget of one step, is the worst cost of a run, known before the run starts.
- **The picture, folded.** The whole unrolled graph is too large to read beyond small workflows. A picture can show each loop once, with its cap, and open a loop into its passes when a person asks.
- **A run laid over it.** Where a run is, which branch it took, and how many passes of each loop it used. Many runs laid over each other show how often each branch is taken.

The folded picture has one limit, which finding 4 above names: it must fold by loop, not by step, or arrows that lead back appear again.

## The prototype: the record of one run as a graph

A second throwaway program builds the graph of a run from what the engine records today. Each visit of a step is a node. Its identity is a digest of what the step is and of what it took in. An arrow points at the node that made something it took in.

It ran on a real finished run of deep research, and on a new run of the stub workflow of the engine, which calls no model. That run was sent back twice at the gate, then approved. This is its graph:

```mermaid
flowchart LR
    B@{shape: sm-circ, label: " "} --> Q["the question"]
    S1["scope, visit 1"]
    P1{"plan: revise"}
    S2["scope, visit 2"]
    P2{"plan: revise"}
    S3["scope, visit 3"]
    P3{"plan: approve"}
    R["research"]
    W["write"]
    Q --> S1
    S1 -->|"its plan"| S2
    P1 -->|"the answer"| S2
    S2 -->|"its plan"| S3
    P2 -->|"the answer"| S3
    S3 -->|"its plan"| R
    S3 -->|"its plan"| W
    R -->|"its findings"| W
    S1 -.-> P1
    S2 -.-> P2
    S3 -.-> P3
    P3 -.-> R
```

A solid arrow is something that a step took in. A dotted arrow only says what came next. The arrows from the question to the later steps are left out of the picture.

What it showed:

1. **The record of today is enough.** Each start of a step records what the step took in, and each end records what it gave out. The graph was built with no change to the engine.
2. **A step takes in more than it reads.** Today a step gets the output of every earlier step and the last answer. By its code, the step research never reads the answer. With only what each step reads, the real run has 6 arrows and not 8. This is the case for the rule that every step says what it takes in and what it gives out.
3. **The id of the run must stay out of the identity.** Today it is part of what a step gets, so no step of one run could ever be the same node as a step of another. Without it, two real runs with the same question gave their first step the same identity, as long as the code was the same.
4. **Steps read things that nobody gave them.** The date of today, a model, the web (244 calls in one step) and a secret. So the same identity does not promise the same result.
5. **The record already keeps those results.** For one step: 15 conversations with a model and 127 files of what the web showed. A replay can use them, and call nothing. Dagger does the same for its own model calls.
6. **Two passes of a loop are two nodes.** Visit 2 took in the plan of visit 1, and visit 3 the plan of visit 2.
7. **One case breaks.** Visit 2 and visit 3 wrote the same plan, and the two answers at the gate said the same. A fourth visit would have taken in exactly what the third took in, and would have been the same node. Only the cap stopped it. So an answer of a person must be a node of its own, and the identity of a step must hold which answer it follows.

Not checked: a run that calls a model and goes through the loop, work side by side, and how fast this is on a long run.

## What other systems do

| System | The description | A branch | A loop | A wait for a person |
| --- | --- | --- | --- | --- |
| [Airflow](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html) | A graph without loops, in Python | A branch task. The other paths are "skipped". | A marked group with a cap, built pass by pass | A task in the state "awaiting input" |
| [Argo Workflows](https://argo-workflows.readthedocs.io/en/latest/walk-through/dag/) | A graph without loops, in YAML | A condition. The task is "skipped" or "omitted". | A template that calls itself, stopped at 100 calls | A suspend step |
| Tekton, GitHub Actions | A graph without loops | A condition, and skipping | None | An approval from outside |
| [Step Functions](https://states-language.net/spec.html) | A state machine, loops allowed | A choice state. Nothing is skipped. | An arrow back, and a counter | A callback, up to one year |
| [Temporal](https://docs.temporal.io/workflow-definition) | Code | `if` in code | A loop in code | A signal |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow) | A graph, loops allowed | A conditional edge | A loop, and one limit for the whole run | An interrupt with a stored checkpoint |
| Bazel, Nix | A graph without loops | None while it runs | None while it runs | None |

Three things stand out.

**Nobody unrolls before the run.** Airflow added loops in version 3.4 and asks the question itself: how can a graph without loops have a loop? Its answer: "The looping nature is handled at runtime only." It builds one pass at a time: "It does not create all `max_iterations` up front." It does not allow a loop inside a loop ([Airflow, loops](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/loops.html)). Argo writes a loop as a template that calls itself, and stops it at 100 calls ([Argo, recursion](https://argo-workflows.readthedocs.io/en/latest/walk-through/recursion/)). Unrolling ahead of the run exists everywhere, but only for work over a list that is known before the run.

**The cost of a branch is paid at the join.** In a graph, a step runs when its parents are done. After a branch, some parents never run, and every system needs a rule for that. Airflow has 13 such rules and warns: "You almost never want to use all_success or all_failed downstream of a branching operation" ([Airflow, Dags](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html)). Tekton changed its rule in a way that broke old pipelines ([TEP-0059](https://github.com/tektoncd/community/blob/main/teps/0059-skipping-strategies.md)). In LangGraph a join can stay silent for ever, "and no error is raised", or run twice ([LangGraph, control flow](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow)). A state machine with one active step has no join: the path that was not taken is never entered. An unrolled loop adds one branch and one join for each pass, so it would bring this problem into the engine.

**A long wait does not depend on the form of the description.** Graph systems, state machines and code all have a wait that lasts. It depends on a stored record of the run.

One more finding is an inference from all of the above: every system keeps two things, the description and the record of one run. The record never has a loop, whatever the description is. The systems differ only in whether the description may have one.

## What this means for Loom

This part is the view of this note. One thing in it was decided after the note was written: the first way below is now in [the roadmap of the engine](https://github.com/emil-jacero/loom-engine/blob/main/docs/roadmap.md). Milestone 4 holds the rule that every step says what it takes in and what it gives out, and milestone 7 holds the identity of a step and the record as a graph. Nothing else here is decided.

There are four ways to "use a graph without loops". They are not equal.

```mermaid
flowchart TD
    Q["Use a graph without loops for a workflow"]
    Q --> A["1. The record of a run is the graph"]
    Q --> B["2. The description is made of blocks, and a loop is one block"]
    Q --> C["3. The description is the unrolled graph"]
    Q --> D["4. The description is code that grows the graph"]
    A --> A1["Worth doing: this is the part of Dagger that fits"]
    B --> B1["Worth a try with the second workflow"]
    C --> C1["No: too large, and it brings the join problem"]
    D --> D1["No: code that waits for days needs a system like Temporal"]
```

**1. The record of a run as a graph.** Each visit of a step becomes a node. Its identity is a digest of the step, its settings and what it took in. Its arrows point at the artifacts that it used. The graph grows as the run goes, as Dagger's does. This would give the engine several things that its roadmap already asks for:

- where an artifact came from, which the milestone on artifacts asks for;
- a run that can be started again from any node, with a changed input, which playback and the Lab need;
- work that is not done twice when the same step gets the same input;
- a place for work that runs side by side, which today is hidden inside one step.

It has two costs. A step must say what it takes in and what it gives out. And a new pass of a loop must differ in an input, or two passes would be one node. The prototype above found both, and found that the record of today already holds most of what is needed.

**2. A loop as a block.** The description stays small, and a loop is written as a block around a part of the workflow: "repeat these steps, at most N times, until this answer". Between the blocks, the description is a graph without loops. This is what Airflow does with its marked group, and what Step Functions does for work side by side. A block gives a cap that starts again on each outer round, which the engine does not have today. Its limit is known: a loop with several ways in or out does not always fit into blocks ([Workflow Patterns, arbitrary cycles](http://www.workflowpatterns.com/patterns/control/structural/wcp10.php)). A software workflow has such loops: a result that is sent back can go to more than one earlier step. This needs a try on a real workflow, and "a workflow inside a workflow" is already planned for the second workflow.

**3. The unrolled graph as the description.** The experiment speaks against it: 9 steps became 1350 nodes. It would also bring the join problem into an engine that does not have it.

**4. Code that grows the graph.** This is how a program uses Dagger. It cannot hold a wait of days. The engine looked at this when it chose to keep the flow as data, and the reason still holds.

The first way does not need the others. It changes the record, and leaves the description as it is.

One thing would change the picture. A graph earns its keep when steps run side by side, and the engine runs one step at a time. If a workflow should one day declare steps that run side by side, joins come with them. Then the safe form is the one that Step Functions uses: a block whose branches all finish before the run goes on.

## What is still open

- What happens to the things that a step reads and nobody gave it. The date could become an input that the kernel gives. The answers of a model and what the web showed are results, and the record keeps them.
- What the identity of an answer of a person is made of, so that two equal answers are two nodes.
- Whether the loops of a real software workflow fit into blocks.
- Whether the cap should start again on each round of an outer loop.
- Not settled in the sources: whether one Dagger session can stay open for days, and whether a waiting run survives a restart in Airflow, Argo and Tekton. For the last three it follows from where their state is kept, but no sentence that says so was found.

## How this was made

- Dagger was read in its source at `v1.0.0-beta.28` and in its documents, by a research agent. Three of its claims were checked again by hand: the fields of a call, the words on the cache, and the loop of the model.
- The other systems were read in their own documents, by a second research agent. The words of Airflow on loops were checked again by hand. The sizes of unrolled loops in that reading are inferences, and the experiment of this note measured them.
- The experiment and the prototype are two throwaway programs in Python, of about 100 and 150 lines. The first read the five workflows of [loom-engine](https://github.com/emil-jacero/loom-engine) at commit `de7cdeb`. The second read the record of four runs of that engine. Neither is part of any repo.
