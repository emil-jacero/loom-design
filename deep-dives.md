# Deep dives

Every subject of Loom that somebody has to look into before it is designed or built stands here, and only here.

- **A new subject** goes to the end of its group and gets the next free number. A number is never given twice, so that a subject can be named by it.
- **A note:** when a subject gets a research note of its own, the note stands in `research/`, and the subject links to it.
- **Settled:** then the subject moves to the end of this file, keeps its number, and says where the result is.

## All subjects

**The Software Factory**

- [1. Context outside the agent](#1-context-outside-the-agent)
- [2. Tests of the frontend and the backend](#2-tests-of-the-frontend-and-the-backend)
- [3. The sandbox of Claude Code](#3-the-sandbox-of-claude-code)
- [4. The tools for the agent](#4-the-tools-for-the-agent)
- [5. Secrets](#5-secrets)
- [6. Several Claude accounts](#6-several-claude-accounts)
- [7. An editor in the browser, and the Project as files](#7-an-editor-in-the-browser-and-the-project-as-files)
- [8. Several people](#8-several-people)
- [9. Operations](#9-operations)
- [10. Other agents, and one of Loom's own](#10-other-agents-and-one-of-looms-own)
- [11. Better estimates](#11-better-estimates)
- [12. The definition of a workflow](#12-the-definition-of-a-workflow)
- [13. Repos of other people](#13-repos-of-other-people)
- [14. What agents may do in each repo](#14-what-agents-may-do-in-each-repo)
- [15. Agent Substrate](#15-agent-substrate)
- [16. The artifact system and a journal](#16-the-artifact-system-and-a-journal)
- [18. The guided review](#18-the-guided-review)
- [19. Questions and messages](#19-questions-and-messages)
- [20. Several agents decide](#20-several-agents-decide)
- [21. Kinds of gates in a thread](#21-kinds-of-gates-in-a-thread)
- [22. What a thread is](#22-what-a-thread-is)
- [23. What a chosen context costs](#23-what-a-chosen-context-costs)
- [24. How much each person of a project takes part](#24-how-much-each-person-of-a-project-takes-part)
- [25. A message as an artifact, or a message system of its own](#25-a-message-as-an-artifact-or-a-message-system-of-its-own)
- [26. A running site as an artifact](#26-a-running-site-as-an-artifact)
- [27. The size of a change, and how a feature is split into changes](#27-the-size-of-a-change-and-how-a-feature-is-split-into-changes)
- [28. The context of a question](#28-the-context-of-a-question)
- [29. A question that is open in two places](#29-a-question-that-is-open-in-two-places)
- [30. What a person sets for themselves](#30-what-a-person-sets-for-themselves)
- [31. How much works on a phone](#31-how-much-works-on-a-phone)
- [32. All artifacts of a Project on one screen](#32-all-artifacts-of-a-project-on-one-screen)
- [33. Rules of a person's own on the board](#33-rules-of-a-persons-own-on-the-board)
- [51. What the Design System does not hold yet](#51-what-the-design-system-does-not-hold-yet)

**The Integration Platform**

- [34. How an automation is built and kept](#34-how-an-automation-is-built-and-kept)
- [35. Plain Go or Dagger for the work outside a run](#35-plain-go-or-dagger-for-the-work-outside-a-run)
- [36. WebAssembly for what a workflow wrote](#36-webassembly-for-what-a-workflow-wrote)
- [37. Rust or Go for the Platform service](#37-rust-or-go-for-the-platform-service)
- [38. Serverless and functions as a service](#38-serverless-and-functions-as-a-service)
- [39. Extism in depth](#39-extism-in-depth)
- [40. The Pane framework and its templates](#40-the-pane-framework-and-its-templates)
- [41. How the view tools are built](#41-how-the-view-tools-are-built)

**The engine, the gateway and identity**

- [42. Identity: who acts, for whom, and with what leave](#42-identity-who-acts-for-whom-and-with-what-leave)
- [43. Secret references](#43-secret-references)
- [44. Egress gateway, as in Substrate](#44-egress-gateway-as-in-substrate)
- [45. agentgateway](#45-agentgateway)
- [46. Network limits in Dagger](#46-network-limits-in-dagger)
- [47. Network isolation around the Dagger engine, and an engine for each run](#47-network-isolation-around-the-dagger-engine-and-an-engine-for-each-run)
- [48. When code is a Dagger module and when a WebAssembly module](#48-when-code-is-a-dagger-module-and-when-a-webassembly-module)
- [49. Insight into the prompt cache, and other numbers of a model call](#49-insight-into-the-prompt-cache-and-other-numbers-of-a-model-call)
- [50. A workflow as a graph without loops](#50-a-workflow-as-a-graph-without-loops)

**Awareness**

- [52. Cypher over an ordinary database, also about the past](#52-cypher-over-an-ordinary-database-also-about-the-past)
- [53. Looking from several places](#53-looking-from-several-places)
- [54. Changing infrastructure through Loom](#54-changing-infrastructure-through-loom)
- [55. How an agent proposes a text of the Handbook](#55-how-an-agent-proposes-a-text-of-the-handbook)

**Messages**

- [56. The computer of a person](#56-the-computer-of-a-person)

**Settled**

- [17. Look and feel, and a Design System](#17-look-and-feel-and-a-design-system)

## The Software Factory

### 1. Context outside the agent

The owner's word for it is External Context, and it is marked as important (2026-12-26). Any session can be stopped at any point, and a fresh agent goes on with no loss. Loom, as the harness around Claude Code, keeps the status, the progress and the data that matter, so that a fresh agent finds quickly which files to read, what happened, what was decided and what is being done. Find out what exactly is kept and when, how a fresh agent proves that it understood, what the wait costs when each step is saved before the next one begins, and whether agents fill in the handoff well while they work.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code), [4](#4-the-tools-for-the-agent), [7](#7-an-editor-in-the-browser-and-the-project-as-files)
- **Added:** 2026-12-26

### 2. Tests of the frontend and the backend

The owner wants a comprehensive test suite, and says that it is very important. For the frontend, each element of a screen is described: what it does, how it behaves and how it looks. A suite then checks each feature against its description, with agents that use the page as a person does, so that a new feature does not break an old one. For the backend, each part is tested without a page, and each rule under "Never" has a test of its own. Find out how such a description is written and kept true, what a plain test can check and what needs an agent, and what one run costs.

- **Source:** [The complete mock](mocks/factory-complete/), whose parts have names that a test can use
- **Added:** 2026-12-26

### 3. The sandbox of Claude Code

Claude Code is the only agent at first. Find out how its sandbox is closed: what it may reach on the network, which files it sees, how its limits are kept out of its reach, and how much memory, disk and time it gets. Find out first how work runs in it that starts containers of its own, because many tests need that.

The trial of Agent Substrate did not try it either, with Dagger or with kind, and the tests of Loom's own repos need it. So it comes first.

- **Source:** [The Software Factory](docs/software-factory.md), [Agent Substrate](https://github.com/agent-substrate/substrate)
- **Hangs together with:** [4](#4-the-tools-for-the-agent), [5](#5-secrets), [6](#6-several-claude-accounts)
- **Added:** 2026-12-26

### 4. The tools for the agent

Which tools Loom builds and gives to the agent: to ask a question, to fill in the handoff, to write a document, to read the record of its thread and of other threads, and to start work. Find out how little each one can ask of the agent, and what Loom writes by itself.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [1](#1-context-outside-the-agent), [3](#3-the-sandbox-of-claude-code)
- **Added:** 2026-12-26

### 5. Secrets

How the secrets of a Project are stored, how they reach an agent without being seen by it, and how an agent uses them. Only the gateway holds logins. Find out how a secret gets into its store, how it is changed and taken back, which calls it may be added to, and in whose name Loom writes on GitHub.

- **Source:** [Secrets and the gateway](research/secrets-and-gateway.md), [Identity and the gateway](docs/identity-and-the-gateway.md)
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code), [6](#6-several-claude-accounts)
- **Added:** 2026-12-26

### 6. Several Claude accounts

A Project can hold several subscriptions of one person. Threads are spread over them, and a thread can move from one to another to keep going. Loom asks at about 90% of a limit. Find out how a person signs in to each account, how Loom sees how much of a limit is used, how it proposes the account for a thread, and how a move works when the agent is in the middle of a step. An account can be used by two Projects. Find out what one Project may then see of the other, what a question about the limit may say about it, and which number holds when each of them asks at another part of the limit.

Read on 2026-12-26: Claude Code can stay signed in to several accounts at once, each with a folder of its own. A product may run the unmodified Claude Code when each person signs in through Anthropic's own sign-in. It may not collect, store or pass on the login, so a login is not one of the secrets that Loom keeps. How much of a limit is used is known only after the first answer in a session. A login ends at some date and is renewed by hand, which matters for agents that run alone. No rule was found against one person with several accounts, and none that allows it in so many words. So ask Anthropic before it is built. A move between two real accounts is not tried yet, and Anthropic can refuse it.

- **Source:** [The Software Factory](docs/software-factory.md), under "Several Claude accounts", [Claude Code: legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), [authentication](https://code.claude.com/docs/en/authentication)
- **Hangs together with:** [5](#5-secrets)
- **Added:** 2026-12-26

### 7. An editor in the browser, and the Project as files

A person can browse, change and work in the Project with an editor in the browser, such as code-server. On a thread it shows the files of the agent live. On the Project it shows the default branch of each repo. The whole Project is there as a folder. Find out where the editor runs, how it is protected, what happens when the person and the agent change the same file, and how the folder is made and kept fresh.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [1](#1-context-outside-the-agent), [3](#3-the-sandbox-of-claude-code)
- **Added:** 2026-12-26

### 8. Several people

The next refinement of the design, on top of the one for a single person. Find out who sees and may do what in a Project, whose Claude account does the work, who is asked, and how reviews are divided.

- **Hangs together with:** [24](#24-how-much-each-person-of-a-project-takes-part)
- **Added:** 2026-12-26

### 9. Operations

The Software Factory should go on after the merge, through the running of the software. It has a lower priority and can be built later. Find out what an agent watches, what it may do by itself, and how something that went wrong becomes an item on the board.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Added:** 2026-12-26

### 10. Other agents, and one of Loom's own

Claude Code comes first, and other agents come later. Much later comes an agent of Loom's own, built on the Loom engine. Find out what Loom needs from any agent, so that a second one fits: how it is started, what it reports, how it asks, and how it is stopped and goes on.

- **Source:** [What a thread is](research/what-a-thread-is.md)
- **Hangs together with:** [1](#1-context-outside-the-agent), [3](#3-the-sandbox-of-claude-code)
- **Added:** 2026-12-26

### 11. Better estimates

Agents estimate their own time for each phase and the part of the person apart, and Loom measures both. Find out how good the estimates are, what makes one wrong, and how the numbers of finished threads help the next estimate. When the estimates of the phases are bad, the way of a thread shows its phases without minutes.

- **Source:** [The Software Factory](docs/software-factory.md), under "Items and the board" and "The way of a thread"
- **Added:** 2026-12-26

### 12. The definition of a workflow

A workflow is a folder that names its phases, and the chapters of a thread follow from them. Its form needs work of its own. Each phase must say what goes into its handoff, and it may ask to get less from the phase before. Loom comes with Towpath, bugfix and research. Find out the exact form, how a workflow says where it stops for the person, whether a thread also shows the steps inside a phase, how a new version meets threads that already run, and how a person writes and tries one of their own.

- **Source:** [The Software Factory](docs/software-factory.md), under "Workflows" and "The handoff"
- **Hangs together with:** [1](#1-context-outside-the-agent), [4](#4-the-tools-for-the-agent)
- **Added:** 2026-12-26

### 13. Repos of other people

A Project may bring in repos of other people, to explore and to read them. They are not changed. What stands in such a repo is not to be trusted: a text in it can try to give orders to an agent, and a script in it can do harm. Find out how a copy gets in, where it is kept apart from the repos and the secrets of the Project, and which tools an agent gets to read it.

Such a copy is only read, and nothing in it is run where the secrets of the Project are.

- **Source:** [The Software Factory](docs/software-factory.md), under "A Project"
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code), [4](#4-the-tools-for-the-agent), [7](#7-an-editor-in-the-browser-and-the-project-as-files)
- **Added:** 2026-12-26

### 14. What agents may do in each repo

At first, agents may change every repo of the Project. Find out which settings a single repo needs later, such as read only, and what a stricter setting does to a thread that is already at work there.

- **Source:** [The Software Factory](docs/software-factory.md), under "A Project"
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code)
- **Added:** 2026-12-26

### 15. Agent Substrate

The sandboxes and the gateway of the Software Factory come from Agent Substrate, which runs agents in sandboxes on Kubernetes and puts them to sleep while they wait. Find out what Loom must add: a supervisor that sees a dead sandbox and starts the work again, a proof that two Projects cannot reach each other, a way to go to a new version, and which of its two kinds of sandbox fits which work.

A trial showed that it does not start a dead sandbox again, and that what was not saved is gone. So a test must stop a sandbox under a working agent. Still to measure: builds in both kinds of sandbox, and waking up in the middle of a talk.

- **Source:** [Agent Substrate](https://github.com/agent-substrate/substrate), [Secrets and the gateway](research/secrets-and-gateway.md)
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code), [5](#5-secrets), [6](#6-several-claude-accounts), [7](#7-an-editor-in-the-browser-and-the-project-as-files)
- **Added:** 2026-12-26

### 16. The artifact system and a journal

The Software Factory has a store of its own, which inherits the artifact system of Loom and refines it. Find out which part the artifact system takes on, and what other system is built for messages, questions and decisions, maybe a journal. Nothing of this is decided. The experiment in number 25 belongs to it.

- **Source:** [Artifacts](docs/artifacts.md), [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [1](#1-context-outside-the-agent), [25](#25-a-message-as-an-artifact-or-a-message-system-of-its-own)
- **Added:** 2026-12-26

### 18. The guided review

The owner wants to take another pass on the guided review as a system (2026-12-27). The design says so far: it is a page that an agent builds, it has a framework of its own, its buttons follow the feedback, and it can be made for a profile. The mock shows one form of it, for a small change in code. Find out what a review shows first and how it stays short when the change is large, which parts the framework has and what each of them asks of the agent, how the person comments on a line, on a picture and on a running page, how a second round shows what became of each comment, and what a review of something that is no code looks like, such as a plan or a document.

- **Source:** [The Software Factory](docs/software-factory.md), under "Reviews", [the mock](mocks/factory-complete/)
- **Hangs together with:** [12](#12-the-definition-of-a-workflow), [16](#16-the-artifact-system-and-a-journal)
- **Added:** 2026-12-27

### 19. Questions and messages

How the person and the agent talk to each other, as one design: a question with several pictures or a table, what speaks for and against a choice, an answer in own words, and a message that asks for nothing. So far they have only the colours and the letters of the Design System, which marks both as not final. Find out also how Home shows a question that is taller than the screen. The first idea is its beginning, and a link to the rest.

- **Source:** [The Design System](design-system/), under "Question" and "Message"
- **Hangs together with:** [28](#28-the-context-of-a-question)
- **Added:** 2026-12-27

### 20. Several agents decide

Two ways, and each has an icon already. In a quorum, several agents vote. In an adversarial decision, one agent attacks an answer and another one defends it. Find out when an agent may use one of them, what it costs, who counts, and what the person sees of it.

- **Source:** [The Design System](design-system/), under "Icons"
- **Added:** 2026-12-27

### 21. Kinds of gates in a thread

A gate may block the whole thread, block only a part of it while the thread goes on, or block nothing because it only informs. The first thought: the agent sets the kind through a flag of the tool, and Loom enforces it. Loom must know the kind so that a gate that blocks a whole thread comes first in the inbox of the person, before the messages of threads that still go on. A guided review and a plain review of a document or a diff are forms of a gate. The [design](docs/software-factory.md) of 2026-12-26 has the two kinds that hold something up, as "Blocked by you" and "Needs you". Find out who may set the kind, what work may go on past an open gate, and what is done again when the answer changes the plan.

- **Source:** [Plannotator](https://github.com/backnotprop/plannotator), whose Inbox has questions that stop the work and questions that hold up a part of it
- **Added:** 2026-12-20

### 22. What a thread is

Whether a thread is an agent of the usual kind, such as Claude Code, Pi or Codex, which has the workflows as tools, or something narrower that is built from the engine and its workflows. The note found that it is neither: a thread is larger than one run of the engine, and it cannot be one long conversation when the context stays outside the model. So a thread is a record above runs. The owner took this as the working direction on 2026-12-21. In the design of 2026-12-26 the record stays, and the agents are sessions of Claude Code and not runs of the engine. A first test sorted the unasked messages of twelve real build threads into a short list of moves: three in four fit, and the list grew from eight moves to ten. Still to find out: whether the list stops growing, whether a model picks the right move from the record, what a turn that starts from the record costs against a long conversation, and whether one thread is one run or many.

- **Source:** [What a thread is](research/what-a-thread-is.md), [Idea to Code](https://github.com/emil-jacero/idea-to-code)
- **Added:** 2026-12-20

### 23. What a chosen context costs

The Software Factory keeps the context outside the agent, and a fresh agent begins each phase with a small, chosen part of it. Fewer tokens is not always a lower cost: with a prompt cache, a context that only grows is read at a fraction of the price, and a context that is chosen anew for each call is paid in full. Measure cost and the quality of the answers, not tokens, and find out how a chosen context can keep a start that stays the same.

- **Source:** [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- **Hangs together with:** [1](#1-context-outside-the-agent), [49](#49-insight-into-the-prompt-cache-and-other-numbers-of-a-model-call)
- **Added:** 2026-12-20

### 24. How much each person of a project takes part

In the Software Factory, each person of a project should choose how much they are involved, and in which areas. One person may want to take part in the plan, another in the architecture, a third in every decision about security. Find out how a person says this, how a review and a question find the right people through a profile, and what happens at a gate that several people follow.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [8](#8-several-people)
- **Added:** 2026-12-20

### 25. A message as an artifact, or a message system of its own

The first idea was that a message of an agent is an artifact with one revision. The design of 2026-12-26 leaves it open. Run an experiment that builds a small thread both ways, once on the artifact system and once on a message system of its own, and compare the speed of writing and reading messages and how complex each build is.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Hangs together with:** [16](#16-the-artifact-system-and-a-journal)
- **Added:** 2026-12-20

### 26. A running site as an artifact

A person should be able to give feedback on a running site, and not only on a mocked page. A running site is a form of artifact of its own: something must start it, in a container or a pod, keep it alive while people look at it, and stop it. Find out what starts it, how it stays the same as the revision it shows, and how a comment points at a part of it.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Added:** 2026-12-20

### 27. The size of a change, and how a feature is split into changes

At first, large work in the Software Factory is several threads with lines between them. Later one thread could follow several changes, and one repo could have more than one. Find out how large a change should be, what tells that a change is too large, and by what a feature is split: by repo, by part, by contract or by slice. Find out too how one thread handles a very large feature: whether it starts threads that each have changes of their own, or works in another way, and how much one thread can follow before it must be split itself.

- **Source:** [The Software Factory](docs/software-factory.md)
- **Added:** 2026-12-20

### 28. The context of a question

In the Software Factory, a question must bring what a person needs for an informed decision, to a person who has not followed the thread. Loom and the agent make that context together, as diagrams, other pictures and extra words above the question. Find out who chooses what to show, how much is enough and how much is too much, what the agent writes and what Loom draws, and how a person asks the thread for a clarification and gets the answer on the same card.

- **Source:** [The Software Factory](docs/software-factory.md), [the mock of the questions](mocks/factory-questions/)
- **Added:** 2026-12-20

### 29. A question that is open in two places

The same question can be open on the computer and on the phone. Find out what the second one shows when the first one has answered, and what happens to an answer that was picked there and not sent.

- **Source:** [The Software Factory](docs/software-factory.md), under "Open questions"
- **Hangs together with:** [19](#19-questions-and-messages), [31](#31-how-much-works-on-a-phone)
- **Added:** 2026-12-26

### 30. What a person sets for themselves

Some settings belong to a person and hold in every Project. When a review goes out and which theme Loom shows are the first two. Find out which others belong there, and what a Project may set instead.

- **Source:** [The Software Factory](docs/software-factory.md), under "Open questions"
- **Added:** 2026-12-26

### 31. How much works on a phone

The Inbox, "Waits for you" and the review are made for a phone. Reading a plan there and approving it is not designed, and neither is the board. In a narrow window the documents of a thread cannot be reached at all, and its account and branch only in the opened card. The timeline is one press away in the bar, but it says little there: at first only names and one empty day, and after sliding sideways bars without names. Find out what a person does on a phone, and what each screen shows for it.

- **Source:** [The Software Factory](docs/software-factory.md), under "Open questions", [the mock](mocks/factory-complete/)
- **Hangs together with:** [29](#29-a-question-that-is-open-in-two-places)
- **Added:** 2026-12-26

### 32. All artifacts of a Project on one screen

Today a document shows in its thread, and nowhere are all of them together. Find out what such a screen is for, and how a person finds one artifact among many. It hangs on the design of the store.

- **Source:** [The Software Factory](docs/software-factory.md), under "The first version"
- **Hangs together with:** [16](#16-the-artifact-system-and-a-journal)
- **Added:** 2026-12-26

### 33. Rules of a person's own on the board

A rule such as "when this happens, move the card". Find out which events and which acts a rule may name, and how a person sees that a rule moved something.

- **Source:** [The Software Factory](docs/software-factory.md), under "The first version"
- **Added:** 2026-12-26

### 51. What the Design System does not hold yet

The timeline, the handoff and the charts, but for a graph of one line, have their look only in the mock. They use the colours of the Design System, but a product that shows one of them finds no part for it there. The review and the editor are the same, and have subjects of their own. A notice says that the server does not answer, but no other part says what it does while something is being sent, or when that fails, and the mock has no such moment. Some rules are missing too. Find out which parts these screens need, what a button and a field show when the connection is gone, how small a thing may be that a finger presses, which spaces a part may use, and where the details of a card open when they would cover the card itself, as they do for a card at the right.

- **Source:** [The Design System](design-system/), [the mock](mocks/factory-complete/)
- **Hangs together with:** [7](#7-an-editor-in-the-browser-and-the-project-as-files), [18](#18-the-guided-review), [31](#31-how-much-works-on-a-phone)
- **Added:** 2026-12-27

## The Integration Platform

### 34. How an automation is built and kept

An automation starts a run of a workflow when a trigger fires, on a schedule or on an event. Find the options for where it is kept (an artifact with revisions, or a record of the part that runs it), how a run records what started it, and where a trigger keeps what it has seen and the events that wait.

- **Source:** [Automation and triggers](docs/automation.md), [the walk-through](docs/walkthrough-advisories.md)
- **Added:** 2026-12-18

### 35. Plain Go or Dagger for the work outside a run

A check by a trigger and a fetch by a live data source are not steps of a run. Compare building them in plain Go with building them as Dagger calls: the time and the compute of one call on a hosted Dagger engine, how much must be turned into Dagger modules, and how safely each runs something that a workflow wrote. Try both with one real feed and one live card.

- **Source:** [Automation and triggers](docs/automation.md), [the walk-through](docs/walkthrough-advisories.md)
- **Added:** 2026-12-18

### 36. WebAssembly for what a workflow wrote

Whether a check by a trigger and a fetch by a live data source can run as a WebAssembly module inside the Platform service. Find out how fast a module starts, how a run builds one and keeps it as an artifact, in which languages an agent can write one, how its time and memory are capped, and whether its one way out can be a call through the gateway. The note holds what was read and what was measured: a module in Rust or Go on wazero starts and makes its fetch in 1 to 7 ms. Still to find out: the same for a module in JavaScript or Python, and what the build costs inside Dagger.

- **Source:** [WebAssembly for what a workflow wrote](research/webassembly-for-workflow-code.md), [Platform service](docs/platform-service.md)
- **Added:** 2026-12-19

### 37. Rust or Go for the Platform service

The kernel of the engine is Go. The note found that the choice is tied to the runtime: Go with wazero means an interface of Loom's own, and Rust with Wasmtime means the standard one. Still to find out: what a second language costs when one person works alone and the Platform service may be a part of the same program as the engine.

- **Source:** [WebAssembly for what a workflow wrote](research/webassembly-for-workflow-code.md), [Platform service](docs/platform-service.md)
- **Added:** 2026-12-19

### 38. Serverless and functions as a service

Whether an existing system for functions, in Go, in Rust and above all in WebAssembly, can run the checks of the triggers and the fetches of the live data sources, in place of code of Loom's own. The note found that none meets all needs today. Still to find out: whether Spin, wasmCloud or workerd can take in a new function while it runs, and how wasmCloud's proposal for credentials turns out.

- **Source:** [Serverless and functions as a service](research/serverless-and-functions.md), [Platform service](docs/platform-service.md)
- **Added:** 2026-12-19

### 39. Extism in depth

Extism is the ready-made layer for plugins in WebAssembly. The note holds how it works and what an experiment found with plugins in Go, JavaScript and Python. Still to find out: how long the build of a plugin takes, and whether the Python kit is still kept.

- **Source:** [Extism in depth](research/extism.md)
- **Added:** 2026-12-20

### 40. The Pane framework and its templates

Which existing formats let an agent describe a card, a panel or a view from fixed building blocks without writing code, and what Loom can take from them.

- **Source:** [The Pane](docs/pane.md)
- **Added:** 2026-12-18

### 41. How the view tools are built

The platform offers the Pane framework to the agents of a workflow as tools. Compare Dagger tools with tools that the platform serves over MCP, which is the likely choice. Find out how a step reaches them, and who writes the artifact when an agent writes a template.

- **Source:** [The Pane](docs/pane.md)
- **Added:** 2026-12-19

## The engine, the gateway and identity

### 42. Identity: who acts, for whom, and with what leave

How Loom knows who makes a call, for whom it is made and what it may do. This is not only a subject of the egress gateway and the connectors. It also holds when agents talk to each other: a run that starts a run, a thread that hands work to a run, an agent of one person that calls the agent of another, and an agent that acts in the world for a person, with a commit, a pull request or a message. Find out what the identity of a launch is, how "for whom" is carried from a person down to a single call, how leave is given, narrowed and ended, what the record keeps, and how the same model works for one person on one computer and for a team. The note proposes that the kernel names every actor and keeps "for whom" as a chain in the record, that a step holds no credential, that a connector names the acts a grant can allow, and that Loom meets the outside through two doors only. The design is in [Identity and the gateway](docs/identity-and-the-gateway.md), which the owner took as the working direction on 2026-12-21.

- **Source:** [Identity](research/identity.md), [Secrets and the gateway](research/secrets-and-gateway.md), [What a thread is](research/what-a-thread-is.md), which found that a person gives leave in words
- **Added:** 2026-12-21

### 43. Secret references

How a workflow names a secret without holding its value, with Dagger's providers doing the reading. Try it with a real store such as Vault or 1Password.

- **Source:** [Secrets and the gateway](research/secrets-and-gateway.md)
- **Added:** 2026-12-18

### 44. Egress gateway, as in Substrate

Whether one gateway in the engine can add credentials to every outside call of a step, so that a step holds none.

- **Source:** [Secrets and the gateway](research/secrets-and-gateway.md), [Substrate](https://github.com/agent-substrate/substrate)
- **Added:** 2026-12-18

### 45. agentgateway

Whether it can take the place of the kernel's model proxy: Dagger's real requests through it, tool filtering, and credentials for ordinary HTTP calls.

- **Source:** [Secrets and the gateway](research/secrets-and-gateway.md), [agentgateway](https://github.com/agentgateway/agentgateway)
- **Added:** 2026-12-18

### 46. Network limits in Dagger

Whether a Dagger container can be stopped from reaching a host directly. Without this, a gateway cannot be enforced on one computer. An experiment on 2026-12-21 found that it can, in two ways: one firewall rule inside the engine, or an engine on a network with no way out. In both, a container still reached a door on the same computer. Dagger has no switch of its own for it, and a command in a container can also go around through Dagger's own API unless that is turned off. A second experiment gave the engine with no way out one door: images, packages and a real module of Loom then worked through it, and no name leaked. A deep dive then read Dagger's source and tried the whole: what a container is, what two runs share, what Dagger gives, and a way around each shortcoming. Still to find out: a model call on a closed engine, and whether the modules of Loom work on a hardened engine.

- **Source:** [Dagger: isolation and networking](research/dagger-isolation-and-networking.md), [Closing the network of a Dagger container](research/network-of-a-dagger-container.md), [Secrets and the gateway](research/secrets-and-gateway.md)
- **Added:** 2026-12-18

### 47. Network isolation around the Dagger engine, and an engine for each run

Dagger has no fence for the network of one container, and two runs on one engine share the network and the cache volumes. So the fence goes around the engine, and runs are kept apart by giving each run an engine of its own (owner, 2026-12-21). Design it: the closed network of an engine, how the gateway sits on it, how Loom starts, shapes and stops an engine, and what happens to it while a run waits at a gate. The parts were tried one by one, and the engine's roadmap plans an engine for each run in milestone 12. Find out what many engines cost on one computer in memory, disk and start time, and how a new engine gets a warm cache, because each engine keeps its own. Find out too whether one person on one computer needs an engine for each run, or only the closed network.

- **Source:** [Dagger: isolation and networking](research/dagger-isolation-and-networking.md), [Closing the network of a Dagger container](research/network-of-a-dagger-container.md), [Identity and the gateway](docs/identity-and-the-gateway.md)
- **Added:** 2026-12-21

### 48. When code is a Dagger module and when a WebAssembly module

The owner asked for a clear line (2026-12-21), and whether it is inside talk against outside talk. The answer so far, in the note on identity: a tool that needs a computer, with files, a shell, a compiler or git, is one Dagger module, and its ordinary client calls the outside door with a placeholder. A connector is a WebAssembly module at the door that names the act of each call. Code that needs only a way out, such as the check of a trigger, is a WebAssembly module too. An experiment built this for a git push on 2026-12-21, and it held: plain git in a Dagger container, a connector of 130 lines that tells a push from the removal of a branch, and a few milliseconds for a call. Still to find out: the same in front of a real forge, what the fetches of a build do when the network of a container is closed, and whether a small tool of a step should be a module.

- **Source:** [Identity](research/identity.md), [WebAssembly for what a workflow wrote](research/webassembly-for-workflow-code.md), [Extism in depth](research/extism.md)
- **Added:** 2026-12-21

### 49. Insight into the prompt cache, and other numbers of a model call

Whether a person can see, for the model calls of Loom, if a call hit the cache of the provider and how much of it, and how the engine gathers such numbers and keeps them in the journal for the view of Insight (owner, 2026-12-21). The note found that Anthropic and OpenAI both return the cached tokens with each answer, and can say why a call missed the cache. The journal already keeps the token numbers of Anthropic for each call. An experiment with no model showed that the proxy can also write down the time to the first word and what changed since the call before. The note proposes three new fields, which the owner put into milestone 5 of the engine on 2026-12-21, and to work out all sums when they are read. One small real run showed that the numbers arrive in the journal and fit together. Still to find out: which list of prices Loom uses, and what to do when a proxy behind Loom changes the requests.

- **Source:** [The numbers of a model call](research/model-call-numbers.md)
- **Hangs together with:** [23](#23-what-a-chosen-context-costs)
- **Added:** 2026-12-21

### 50. A workflow as a graph without loops

Whether a workflow of the engine can be described as a graph without loops, as Dagger describes work, when it must branch and loop. The note found that one run is already such a graph, that an unrolled description grows too large, and that no system that was read unrolls a loop before the run. The record of a run as a graph, with an identity for each step from what it took in, is now in milestone 7 of the engine's roadmap. Still to find out: whether the loops of a real software workflow fit into blocks, and whether a cap should start again on each round of an outer loop.

- **Source:** [A workflow as a graph without loops](research/workflow-as-a-graph.md)
- **Added:** 2026-12-20

## Awareness

### 52. Cypher over an ordinary database, also about the past

The Map is asked in Cypher, and kept in PostgreSQL or SQLite. The note found libraries that translate Cypher to SQL, and tried none of them. Find out whether one of them carries the questions of the Map, whether it refuses a name that is not declared, and whether it can be given only the rows that were true at a chosen time. Then the same query would ask about today and about last Tuesday. If it cannot, the past is asked through helpers only.

- **Source:** [The Map](research/the-map.md#not-settled), [the Map, the design](docs/map.md#open-questions)
- **Added:** 2026-12-31

### 53. Looking from several places

A collector sees only what can be reached from where it stands. For a site behind a firewall something of Loom has to stand inside. Find out what that is, how its calls reach the gateway, and what it may keep when the line to Loom is down.

- **Source:** [The Map](docs/map.md#open-questions)
- **Added:** 2026-12-31

### 54. Changing infrastructure through Loom

Awareness only reads. How an agent changes infrastructure, who gives leave for it, and how such a change is found again in the Map, has no design. The owner set it apart as a subject of its own (2026-12-31).

- **Source:** [Awareness](docs/awareness.md#not-in-this-design)
- **Added:** 2026-12-31

### 55. How an agent proposes a text of the Handbook

An agent comes upon a reason or a trap in the middle of other work. Two things are not designed. The first is its leave: a grant is set before the run, and nobody knows before in which repo the text belongs. The second is the yes: a gate belongs to a run, and the yes may come a day after the run has ended. Until then no other agent sees the proposal, so the same text may be proposed twice. Find out whether every workflow gets a wide grant, or hands the text to a part that has one, and which part merges after a late yes.

- **Source:** [The walk-through of the forge](docs/walkthrough-forge.md), steps 4 and 5
- **Hangs together with:** [42](#42-identity-who-acts-for-whom-and-with-what-leave)
- **Added:** 2026-12-31

## Messages

### 56. The computer of a person

An agent works in a sandbox and cannot reach the computer of the person. When something must run there, such as a command that reads a file which only the person has, the person runs it by hand or lets Loom run it on a connected computer. Find out what runs on that computer and how it is connected, what it may do and who checks that, what the person confirms there and what in the Inbox, how the output comes back without showing a secret, and what happens when the computer is off.

- **Source:** [Messages](docs/messages.md), under "What an agent can ask for"
- **Hangs together with:** [3](#3-the-sandbox-of-claude-code), [5](#5-secrets), [42](#42-identity-who-acts-for-whom-and-with-what-leave)
- **Added:** 2027-01-02

## Settled

### 17. Look and feel, and a Design System

One Design System for every product of Loom: four themes in light and dark, one style file, and a page that describes each part. The mock of the Software Factory wears it. The Inbox in two panes, a Home that shows first what needs the person, and the way of a thread came with it.

- **Settled:** 2026-12-27
- **Written in:** [The Design System](design-system/), [the Software Factory](docs/software-factory.md)

## Open questions in the documents

A smaller question stands in the document that it belongs to, under "Open questions". When one of them needs research, it gets a number here.

- [The Software Factory](docs/software-factory.md#open-questions)
- [Automation and triggers](docs/automation.md#open-questions)
- [The Platform service](docs/platform-service.md#open-questions)
- [The Pane](docs/pane.md#open-questions)
- [Artifacts](docs/artifacts.md#open-questions)
- [Messages](docs/messages.md#open-questions)
- [Awareness](docs/awareness.md#open-questions)
- [The Map](docs/map.md#open-questions)
- [The Handbook](docs/handbook.md#open-questions)
- [Identity and the gateway](docs/identity-and-the-gateway.md#open-questions)
- [What the Integration Platform asks of the engine](docs/engine-needs.md#open-questions)
- [The walk-through](docs/walkthrough-advisories.md#open-questions)
