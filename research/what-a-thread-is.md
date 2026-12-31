# What a thread is

This is a research note, not a design. In the [Software Factory](../docs/software-factory.md), the work happens in a thread. The first ideas left open what a thread is built from, and named two ways:

> Is a thread an agent of the usual kind, which has the workflows as tools and works as an orchestrator? Or is it something narrower, built from the engine and its workflows?

On 2026-12-21 the owner took the answer of this note, "a thread is a record above runs", as the working direction. It is a direction to work in and to test, and no design yet.

The [design of the Software Factory](../docs/software-factory.md) of 2026-12-26 keeps this direction: a thread is a record, and agents come and go. In one point it goes another way. Its agents are sessions of Claude Code, and not runs of the engine. So what this note says about the engine holds for an agent that is built on it, which may join later. Whether the parts of the record are artifacts is open again.

## The short answer

- **Neither, as the question was put.** The question mixes three jobs: to hold the record of the work, to hold the path, and to do the work of one step. An agent of the usual kind does all three in one conversation. The engine keeps them apart.
- **A thread cannot be one run of the engine.** A run ends for good, it is at one step at a time, and it takes in words from a person only at a gate whose answers were written before the run started. A thread must live on after a run has failed, follow several changes at once, and take a message that nobody asked for.
- **A thread cannot be one long conversation either.** The main principle of the Software Factory is that the context stays outside the model. What makes an agent "of the usual kind" is that its conversation is its state. The two exclude each other.
- **Idea to Code shows where the first way leads.** It is that way in real use. Its own records hold more than a dozen cases in which the agent knew a rule and did not follow it, and each time the answer was to move the rule from words into a program. Its unit of work is already a folder with a log, which several sessions pick up one after the other.
- **The main path of the flow fits the engine. Its sides do not.** The four phases of Idea to Code, written as one workflow, pass the check of the engine today. Six things could not be written at all.
- **Other systems meet the same wall.** Wherever code holds the path, a person can speak only where the code asks. The makers of the usual agents now move the plan into code for large tasks, and then put a model above it again, to take what a person says.
- **So a thread is a record that stands above runs.** What stays open is narrower than the first question: who decides what a message leads to, when no gate asked for it. The engine already has a rule for decisions, and it fits here.
- **A first test on real messages mostly holds.** In twelve threads of real build work, one message in three of the person was unasked. Three in four of those fit a short list of moves as it was written. The list had to grow from eight moves to ten, and for nearly all of them a model has to choose the move, not a program.

## The words

| Word | Meaning in this note |
| --- | --- |
| Agent of the usual kind | A program such as Claude Code, Codex or Pi: one model in a loop with tools, whose conversation grows as it works. |
| Session | One life of such an agent: one conversation, from its start to its end. |
| Run | One execution of a workflow in the engine, from its first step to its end. |
| Path | The steps of a workflow in their order, with their gates and their loops. |
| Record | Everything that the work left behind and that can be read later: messages, questions and answers, decisions, artifacts, the checklist. |
| Unasked message | Something that a person says to a thread when no question and no gate waits for it. |
| Move | One of a small, fixed list of things that can follow an unasked message. The word is used in this note only. |

## Three jobs in one word

The first ideas give a thread many tasks. They sort into three jobs.

```mermaid
flowchart LR
    subgraph U["An agent of the usual kind"]
        C["One conversation: the record, the path and the work"]
    end
    subgraph E["The engine"]
        J[("The record: journal and artifacts")]
        K["The path: the kernel reads the workflow"]
        S["The work: one step, a new conversation each time"]
        K --> S
        S --> J
        J --> K
    end
```

- **To hold the record.** Every message, question, answer, decision and artifact, for days or weeks.
- **To hold the path.** To know which phase, stage and step comes next, where a person must decide, and how often a loop may turn.
- **To do the work of one step.** A model with tools writes a plan, a test or a fix.

In an agent of the usual kind, one conversation does all three. The path is in the words of its instructions, and the record is what the conversation still holds. In the engine they are three things, and two principles keep them apart ([principles](https://github.com/emil-jacero/loom-engine/blob/9307e00/docs/principles.md)):

- "Code decides when, models decide what. Every path a run can take is declared in its topology before the run starts."
- "A step starts from the record. Each step is a new process and a new model conversation."

The second one names its own violation: "a step that continues an earlier conversation". So a long conversation is not only missing from the engine. It is what the engine forbids.

## What a thread must do

The table holds what the first ideas asked of a thread, and how each of the two ways meets it.

| A thread must | An agent of the usual kind | One run of the engine, today |
| --- | --- | --- |
| Hold the record for weeks | Only what the conversation still holds. A record beside it must be built. | Yes: the journal and the artifacts. |
| Keep the model on the path | By words that the model may not follow. | Yes: the kernel decides the next step. |
| Wait for a person for days | It must be started again from its stored conversation. | Yes: a wait holds no session. |
| Keep the context outside the model | No: the conversation is the context. | Yes: each step starts from the record. |
| Be learned from by the Lab | A long text, which cannot be run again from a point. | Yes: steps that can be compared, and later replayed. |
| Leave the path for a side step | Yes, freely. | Only a side step that the workflow declares. |
| Take an unasked message | Yes, freely. | No. |
| Follow several changes at once | Yes, by starting other agents. | No: a run is at one step at a time. |
| Go on while a gate is open | Yes. | No: a run at a gate waits. |
| Go on after a failure | Yes. | No: an end is final. |

Each way is strong where the other is weak. The first five rows are what the Software Factory was started for. The last five are what makes a thread feel alive to a person.

## The test: the flow as one workflow

If a thread were one run, the flow would be its workflow. So the four phases of [Idea to Code](https://github.com/emil-jacero/idea-to-code) were written as one `workflow.json`, with their two gates of the owner, their loops and one side step for each phase. The check of the engine, `loom check`, was run on it. The check is static: it starts no run and calls no model.

The check passed. This is the workflow:

```mermaid
flowchart TB
    I["idea"] -->|done| PG{"plan gate"}
    I -->|ask| IQ{"a question"}
    IQ -->|answered| I
    PG -->|revise| I
    PG -->|approve| B["build one slice"]
    B -->|done| MS{"more slices?"}
    MS -->|more| B
    MS -->|finished| V["verify"]
    V -->|done| VD{"verdict"}
    VD -->|fix| V
    VD -->|pass| S["ship"]
    S -->|done| RG{"result gate"}
    RG -->|fix| V
    RG -->|approve| D["deliver"] --> E@{shape: fr-circ, label: " "}
    I <-.->|"side step"| IS["side"]
    B <-.-> BS["side"]
    V <-.-> VS["side"]
    S <-.-> SS["side"]
```

So the main path fits. What it took to make it fit says more.

- **13 steps for 4 phases.** The side step is written four times. A transition names a fixed target, and a side step must return to the place that it left. A workflow inside a workflow, which the engine plans for its second workflow, would take away the copies.
- **A question is not a gate.** The Idea phase asks the owner many questions, and the model writes the choices of each one during the run. The answers of a gate are written in the workflow. In the test, a gate with the single answer "answered" stands in. The outcome `ask` exists in the engine, but no step produces it yet.
- **Two gates wait for a person where a program should decide:** whether more slices are left, and whether verify passed. An agent step ends in one of five fixed outcomes, and none of them means "more" or "finished". A gate of today is answered by a person or by a caller.
- **A step that leaves for a side step ends.** It comes back as a new visit with a new conversation, and the visit counts against its cap. What it had in mind is gone unless it wrote it down. This is the rule "a step starts from the record" at work.

Six things could not be written at all:

1. A message of a person that no gate asked for.
2. Work that goes on while a gate is open.
3. Several changes at the same time, in several repos.
4. A branch that runs beside the thread and returns.
5. A checklist that the model writes and changes.
6. Going on after the run has ended. "A run that is `delivered` or `abandoned` never runs again. To try again, a person starts a new run."

Points 2 to 4 need more than one thing to happen at once, and the engine plans child runs for that. Points 1 and 6 are of another kind. No planned step kind brings them, because they are not about the path. They say that a thread is larger than a run.

## What Idea to Code shows

[Idea to Code](https://github.com/emil-jacero/idea-to-code) is the first way in real use: an agent of the usual kind, led through four phases by written skills. Its files were read at commit `6285c65`, and the facts below are from them.

**The words hold the path.** Each phase is a list of numbered stages in the text of a skill. No program moves the agent from one stage to the next. The hooks of the plugin capture and remind, and they never block. Of its own owner gate the flow says: "It is soft: no hook and no script applies it" ([owner gate](https://github.com/emil-jacero/idea-to-code/blob/6285c65f/skills/owner-gate/SKILL.md)).

**The record is already outside the conversation.** Every run has a folder outside the repo with an append-only log. "No state is stored beside the log. Every print and every check replays" ([context system](https://github.com/emil-jacero/idea-to-code/blob/6285c65f/docs/design/context-system.md)). After its conversation was shortened, a session is told: "The summary is a lossy copy; the files are the record."

**One piece of work is many sessions.** The Idea phase is one session. Each slice gets a fresh test writer and a fresh code writer, each with a written brief. Verify runs in a fresh session on purpose, so that it reads the work without the context that wrote it. A further role, the chief of staff, is one session that "names the kind of each request, answers small things itself and starts one named worker session for the rest".

So the unit of work in Idea to Code is not a session. It is the run folder and its log. Sessions come and go around it.

**Rules that stand only in words are not kept.** The changes of Idea to Code keep their evidence, and the same thing is recorded again and again.

| What happened | What was done |
| --- | --- |
| The agent used an old review page although the skills named the new one: 13 calls in 8 sessions. "One approval was lost." | A check script and tests now refuse the old way. |
| The agent wrote the question ledger by hand: "54 direct Edit, Write or sed calls on a ledger". | A tool now writes the log. |
| "Questions go around the tool." One question "sat in the chat for 99 minutes". | A message tool now sends the questions and checks them. |
| A shortened conversation "can drop the name of the session, its Inbox thread, its Board card, its run folder and its next action". | Three hooks now save and restore that state. |
| "Rules that fade": "a round is sent without its record, and a checklist loses steps". | The message tool now builds the checklist from the log. |
| "Session 2 skipped the fresh-base check, and still reported a fresh base." | Recorded as a finding of a trial. |
| An approval "is bound to no commit". | A file now holds the commit of each approval, and a script checks it. |

One of these changes tested how to bring a rule to an agent, and its advice was: "Prefer checks over rules. The checkers are cheap, exact and caught every break without a model."

Two things speak for the first way, and they belong here too.

- **It works today.** Idea to Code runs on an agent that exists, with no engine below it. A side step, a question with choices of the moment, and a step back to an earlier level are all easy there.
- **A brief works.** Where the brief of a writer named a file of evidence, 28 of 32 writers read it. Where it named none, 3 of 167 agents did. A fresh agent with a small, chosen context does what the brief says.

The history of Idea to Code has one direction. Step by step, it moves the record and the rules out of the conversation and into files and programs. It walks from the first way toward the second.

## One real thread, counted

How often does a person say something that no question asked for? One real thread was counted: the thread of the Plannotator Inbox in which the design of Loom was discussed. It holds 119 messages, 58 of them from the person. The newest 63 were read, as one line each.

| Of the 29 messages of the person | Count |
| --- | --- |
| An answer on the card of a question, and nothing more | 6 |
| An answer on a card, with comments on a file | 3 |
| Free words: a new subject, a change of direction, a tangent, a correction, an addition or a question to the agent | 20 |

Two thirds of what the person sent was unasked. Several of the long messages held many things at once: answers, new wishes and comments on a file.

This is one thread, and it was design talk, the most open kind of work. A thread that builds a planned change will have fewer unasked messages. But the count says that they are no rare case to add at the end.

The same thread shows one more thing. It ended when its session was handed over to a new one. The new session read no conversation. It read a handoff note, a memory of earlier decisions, and the repos. The work went on. What carried it was the record.

## Real build threads, sorted into the moves

The list of moves in this note is a guess. It is given below, under [An unasked message opens a gate](#an-unasked-message-opens-a-gate). This test tried it on real messages.

[Idea to Code](https://github.com/emil-jacero/idea-to-code) keeps the Inbox thread of each of its runs. Twelve threads of real work were read, from seven repos, written between 2026-12-07 and 2026-12-21. Two threads of trial runs were left out. The twelve threads hold 221 messages of the person.

### Asked or unasked

| Of the 221 messages of the person | Count |
| --- | --- |
| Asked: an answer on a card, a verdict on a review, an action marked as done, or the result of a command that the agent asked for. A note that only gives a reason counts here too. | 144 |
| Unasked: free words, a note that holds more than a reason, an answer outside the choices, or a comment on a text | 77 |

One message in three was unasked. In the design thread it was two in three, so a thread that builds a planned change is the calmer kind, as expected. The threads differ a lot: one long thread holds 42 of the 77, and without it the share is 35 of 130, about one in four.

### The unasked messages by move

Each of the 77 got the move that fits its main part. A second move was noted when the message held a second, different thing.

| Move | As the main move | As a second move |
| --- | --- | --- |
| 1. Answer in words, from the record | 27 | 3 |
| 2. Hand it to a gate or a question that is open | 5 | 1 |
| 3. Keep it as feedback on an artifact | 2 | 1 |
| 4. Send a run back, with the message as a new input | 13 | 3 |
| 5. Start a side run | 8 | 1 |
| 6. Start a run, or stop one | 12 | 1 |
| 7. Write a decision, a note or debt | 6 | 2 |
| 8. Ask the person what they mean | 0 | 0 |
| No move fits | 4 | 0 |

Of the 77, 58 fit their move as it was written. 15 fit only when the move was stretched. 4 fit no move.

Move 8 could not be tested. The reader saw the whole thread and what happened next, so the reader always knew what a message meant. A turn that reads the record at that moment may not.

A second reader sorted the same 77 messages, without seeing the first sort. It is a fresh run of the same model. It got each message with the end of the agent's message before it, and the list of moves. The two readers chose the same main move for 59 of the 77. For 66 they had at least one move in common. Both found that no move fits the same four messages, which all make a thread wait for another thread or put it in an order with others. The second reader added two more: an order for a small act outside the path, and a wish for how a parked thread should say that it is parked. Where the readers differ, it is mostly between moves 4, 6 and 7: whether new words are an input to a step, the start of new work, or a note for later. So the borders between those three moves are not sharp.

One thing makes this check weaker than it looks. The second reader got moves 2 and 4 in the wider wording that the first reader had already come to, which is the wording of the list after the test below.

### What the sort shows

- **The list mostly holds.** Three in four of the unasked messages fit a move as written, and every move that could be tested was used.
- **A question about a question is the most common kind.** In 13 of the 77, the person asks what an open question means, why it is asked, or for an example of each choice before answering. An answer in words is half of what follows. The other half is that the question is often asked again, in new words. The first list has no move for that. This meets an open subject of the Software Factory, the context of a question.
- **The thread itself is a subject.** 12 messages are about the thread: park it, resume it, close it, or let it wait until another thread is released. Four of them fit no move. To wait for another thread is a kind of gate, but an event answers it, not a person.
- **"What is the status?" came six times.** Four of them were the same words in one thread. Move 1 holds them. But each one is a sign that the person could not see where the work stood. A thread that shows its state would not get them.
- **Most new input goes to the step that runs.** Move 4 said "back to an earlier step". In the threads, a new wish or an instruction mostly went to the step that was at work. The move had to be read wider, and it is written wider below.
- **A person gives orders, and gives leave.** Five messages order a small act that the path did not plan. Three give leave for an act, such as a merge or a release, in a few words. Leave is no move. It is authority that a person hands over, and the record should hold who gave it, for which act, and until when. An agent of the usual kind holds the credential and decides alone whether the words covered the act.
- **An answer can fall outside the choices.** Three answers were typed because no choice fit. The closed answers of the gate did not hold, and the step that asked had to work again with the words.
- **One message, several things.** 12 messages needed two moves, and one needed four. So the unit is a part of a message. The gate "what does this lead to?" has to answer with a list of moves, or a message has to be split first.
- **Rare, but real.** Once the person said that a loop had to end with the next round, after seven rounds. Once the person took an order back a minute later. Both were forced into a move.
- **A program decides little here.** A program can tell the 144 asked messages by their form, which is two thirds of everything the person wrote. Of the 77 unasked ones it can tell three, the comments on a text. For all the others a model has to choose the move. "A program decides first" holds for the thread as a whole. For the gate of the unasked messages, a model is the main decider.

### The list of moves after the test

1. Answer in words, from the record. Nothing else changes.
2. Hand it to a gate or a question that is open, because it is an answer after all. This also holds a report that something happened which the thread waited for.
3. Keep it as feedback on an artifact.
4. Give it to a step as a new input: the step that runs, or an earlier one.
5. Start a side run: research, explore or experiment.
6. Start a run, or stop one.
7. Write a decision, a note or debt into the record.
8. Ask an open question again, in new words or with more to look at. *New.*
9. Change the state of the thread: park it, resume it, let it wait for an event, or close it. *New.*
10. Ask the person what they mean.

The list grew from eight moves to ten on its first test. The two new moves are for the two largest groups that the first list held badly, 25 of the 77 messages together, so they are no rare cases. But this note says itself that the list must stay short, and one test cannot tell whether it stops growing here.

### What this test cannot say

- **Two readers, one model.** Both sorts were made by the same model, and no person checked them. The first reader could also read what came after each message.
- **One person, one tool.** All messages come from one person. The forms of the Inbox, such as cards, notes and comments, shape what a person writes.
- **An agent of the usual kind ran the threads.** Some messages exist because of how that agent worked: it went silent, or it asked a question that was hard to read. Another kind of thread would get other messages.
- **Two weeks, and one long thread.** The twelve threads are from two weeks, and one of them holds more than half of the unasked messages.
- **It is no test of the decider.** It says that a short list can hold what follows a message. It does not say that a model picks the right move from the record. That is the test with model calls, which is still open.

## What other systems do

Twelve systems were read in their own documents, in December 2026. The table holds what matters here.

| System | The unit that a person follows | Who decides the next action | A wait for a person |
| --- | --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/workflows) | A session: one conversation, kept as a file. In its Projects, one coordinator conversation starts worker sessions, and it calls them threads. | A model, turn by turn. In a dynamic workflow, a script that the model wrote. | The stored conversation is started again. A workflow takes "No mid-run user input". |
| Codex, Amp, Cursor, Devin, GitHub Copilot, OpenHands | A session, a thread, a task or a conversation: one conversation, bound to one workspace | A model in a loop. Most add a coordinator conversation above worker units, and several add a script that holds the fan-out. | Stored state. The machine and its running programs often do not survive. |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/sessions.md) | A session, kept as a tree of entries in one file | A model in a loop, with no sub-agents, on purpose | The file |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/interrupts) | A thread: a chain of stored states of a graph | Code: a declared graph, in which a node may be a whole agent | Only at a stop that the graph declares. No program has to stay alive. |
| [Temporal](https://docs.temporal.io/workflow-definition) | One execution of a workflow, with its history of events | Code, which must give the same result when it is run again | A message can come at any time, and it is handled only as the code foresaw |
| [Plannotator](https://github.com/backnotprop/plannotator) Inbox | A thread: a row of a list, with messages, questions, files and pull requests | Nothing. It runs no agent. | "Nothing holds an agent session open while you do" |

Six things stand out.

**The unit is almost always a conversation.** The names differ: session, thread, task. A thread that is a record would be unusual. But one maker now describes its own hosted agents this way. Anthropic defines a session as "the append-only log of everything that happened", under the heading "The session is not Claude's context window", and gives the reason: "Because the session log sits outside the harness, nothing in the harness needs to survive a crash" ([Managed Agents](https://www.anthropic.com/engineering/managed-agents)).

**The makers of the usual agents move the plan into code.** Claude Code says of its dynamic workflows: "A workflow moves the plan into code." Its own table asks who decides what runs next. For sub-agents the answer is "Claude, turn by turn", and for a workflow it is "The script". GitHub says of its version: "Everything is defined in code: the steps, when to involve agents, and how to use their results" ([GitHub](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/dynamic-workflows)). This is the engine's first principle, reached from the other side.

**Code that holds the path takes no unasked message.** A Claude Code workflow takes "No mid-run user input", and for a sign-off between stages its documents say to "run each stage as its own workflow". GitHub's version can "Ask you for input" and "Pause at a checkpoint", and both are things that the code asks for. LangGraph and Temporal take in a person only where the code foresaw it. So the gap that the test above found in the engine is not a gap of the engine. It comes with a path that is held in code.

**Above the scripts, the makers put a model again.** Six of the products have one long coordinator conversation that starts worker units and shows which of them wait for the person. Claude Code says that its coordinator "sees what threads report back, not every step they take", and that it "works from recent messages, recent threads, and project memory rather than its full history". Its limits are "instructions Claude keeps to, not enforced settings" ([Projects](https://code.claude.com/docs/en/claude-projects)). This is the chief of staff again, and the place where an unasked message lands.

**A branch that returns is rare.** In most systems a fork is a copy with no way back. A sub-agent returns a summary. Pi goes one step further: "When you leave a branch, Pi can summarize it and attach that summary to the branch you enter." The branch of the Software Factory, which returns to its thread, has little to copy from.

**Structure goes stale.** This speaks against too much of the second way. Anthropic writes that "every component in a harness encodes an assumption about what the model can't do on its own", and that such assumptions can stop being true as models get better. One example from the same text: "Opus 4.5 largely removed that behavior on its own, so I was able to drop context resets from this harness entirely" ([harness design](https://www.anthropic.com/engineering/harness-design-long-running-apps)).

Not found: a published comparison of one long task that was run both ways, and a report of a path held in code that failed because it could not leave the path. The evidence against a model as the driver is larger, and one reason may be that this is what most people run.

## What this means for Loom

This part is the view of this note. Nothing in it is decided.

### A thread is a record above runs

The findings point one way. A thread is not a run, because of the six things that a run cannot hold. A thread is not a conversation, because of the main principle and because of what Idea to Code recorded. What is left is the thing that both ways already share: the record.

```mermaid
flowchart TD
    P["Person"] -->|"an answer"| G["An open gate or question"]
    P -->|"an unasked message"| D{"What does it lead to?"}
    subgraph T["A thread: a record above runs"]
        R[("Journal, artifacts, checklist, decisions, debt")]
        D
    end
    D -->|"one move"| RUNS["Runs of workflows: a phase, a change, a side step"]
    G --> RUNS
    RUNS -->|"write"| R
    R -->|"each step and each turn starts from it"| RUNS
    R --> D
```

- **The thread holds the record,** and it outlives every run and every model call. Its parts are artifacts with revisions. (The design of 2026-12-26 leaves this open again: what is an artifact and what stands in a journal is not decided.)
- **The work on the path is done by runs.** A phase, a change in one repo and a side step are each a run of a workflow, or a run inside a run. The kernel holds the path, as it does today.
- **An answer goes to the gate that asked.** Nothing new is needed for it.
- **An unasked message is the new part.** Something must decide what it leads to.

### An unasked message opens a gate

The engine has a rule for every decision: it is a gate with closed answers. "A program decides first, then a classifier above a confidence threshold, then a person." It also says how a model may steer: "A model chooses a path only by answering a gate with one of its closed answers, as a person does."

An unasked message can be handled by that same rule. It opens a gate with the question "what does this lead to?", and the answers are a short, fixed list of moves. A first list, as a guess to be tested:

1. Answer in words, from the record. Nothing else changes.
2. Hand it to a gate or a question that is open, because it is an answer after all.
3. Keep it as feedback on an artifact.
4. Send a run back to an earlier step, with the message as a new input.
5. Start a side run: research, explore or experiment.
6. Start a run, or stop one that the message made pointless.
7. Write a decision, a note or debt into the record.
8. Ask the person what they mean.

This list was then tried on real messages, and it changed: see [Real build threads, sorted into the moves](#real-build-threads-sorted-into-the-moves).

A program decides where it can: a comment on a file is feedback, and a reply to a card is an answer. A model decides the rest, in one short turn that starts from the record, as every step does. A person decides when the model is not sure.

So the model can leave the path, as the first ideas ask. It leaves by choosing a move, and the choice is in the record. This is the place of the chief of staff of Idea to Code, with one difference: it is a turn that starts from the record each time, and not a session that lives on.

### Three places for an agent of the usual kind

"Use an agent such as Claude Code" can mean three things. The question at the top was about the first only.

| Place | What it would mean | Where it stands |
| --- | --- | --- |
| As the thread | One long conversation holds the path and the record | This note speaks against it. |
| As the turn that reads an unasked message | One short turn with tools, started from the record | Open. It is a small job, and a plain model call may do. |
| As the worker inside a step | A coding agent does the work of one step, behind the step envelope | Open, and already planned: the engine measures its own agent loop against a coding agent on the same bug in milestone 6. |

### What it costs

- **A turn that starts from the record may cost more, and answer worse.** A long conversation only grows at its end, so the provider can reuse what it has read before, at a low price. A context that is chosen anew for each turn loses that. And a fresh turn lacks the feel of a long talk. The first ideas already ask to measure cost and quality, and not tokens. This must be measured before it is believed.
- **The list of moves must stay short.** If it grows with each new case, the thread becomes a planner written in rules. The engine named this warning sign for itself, as a reason to look again at how it holds a workflow: "A fifth kind of step or a guard language".
- **A person may miss the one mind.** With an agent of the usual kind, a person talks to something that remembers the talk. Here each reply comes from a new call, and it is only as good as the record.
- **A rule in code can outlive its reason.** Each rule that holds the path stands for something that a model could not be trusted to do. Models change, and some of these rules will become dead weight. The record does not have this problem: whoever holds the path, the record is needed. So the record is the safe part of this picture, and who holds the path should stay easy to change.
- **The engine is not there yet.** A thread of this kind needs a program as a step, runs inside runs, a run that goes back to a step with a new input, a way to call the engine from outside, and news when a run changes. These are milestones 6, 7 and 10 of the engine. A question with choices of the moment has no milestone yet.
- **Until then, the first way is what works.** Idea to Code on an agent of the usual kind is the Software Factory of today. Each rule that it moves from words into a program is a step toward the thread of this note, and its log is close to the record that a thread needs.

## What is still open

- Whether the list of moves stops growing. The first test added two moves. The same sort on the threads of another person, or of another kind of work, would tell.
- Whether a model picks the right move from the record. The sort was made by readers who saw what the agent had written before each message, and the first reader also saw what came after.
- How a thread waits for something outside itself, such as the release of another thread, and who may end the wait.
- How leave that a person gives in words is kept: who gave it, for which act, and until when. This belongs to the question of identity, which is in the [list of deep dives](../deep-dives.md#42-identity-who-acts-for-whom-and-with-what-leave).
- Whether a turn from the record answers as well as a long conversation, and at what cost. A test with model calls: answer the same real messages both ways, and compare.
- Whether one thread is one run of a workflow of the whole flow with runs inside it, or a set of runs that the thread starts one by one.
- Whether a change is a child run. This meets the open point of the first ideas, whether a change is a branch.
- How a question with choices of the moment fits the engine: as a new kind of gate, or through the outcome `ask`.
- Where the record of a thread is kept. The engine has project artifacts, which several runs share through slots. They may be enough.
- Whether an unasked message is the same thing as an event that starts a run in the Integration Platform. If it is, a thread and an automation share one part.
- What a thread that is blocked in part looks like, when its runs are separate and only some of them wait.

## How this was made

- The engine was read in its own documents and code at commit `9307e00`: the principles, the schema of a workflow, the rule for the next step, the decision record on the workflow engine and the roadmap.
- The test workflow was written by hand against that schema, and checked with the `loom` command built from the same commit. Its five modules are empty stand-ins. It is in no repo.
- Idea to Code was read at commit `6285c65` by a research agent. Every sentence quoted here was then checked by hand against the files.
- Twelve other systems were read in their own documents on 2026-12-20, by a second research agent. The sentences quoted here from Claude Code, Anthropic, GitHub, Pi and Plannotator were then checked by hand against the pages. The row of the table that groups six products is as the agent reported it, and it is not checked. The full reading is in no repo.
- The thread was counted from the one-line listing of its newest 63 messages. The kinds were set by hand, from the first words of each message.
- The build threads were read on 2026-12-21, from the files that Idea to Code keeps for each run. A small program set aside the plain answers by their form. The other messages were read in full and sorted by hand, by the model that wrote this note. A second, fresh run of the same model then sorted the same 77 messages without seeing the first result. No message of the person is quoted. The tables of both sorts and the programs are in no repo.
