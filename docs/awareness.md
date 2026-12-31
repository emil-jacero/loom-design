# Awareness

This document says how the agents and the people of Loom know the world that they work in. **Awareness** is the part of Loom that holds this knowledge, and it has two halves: the Map says what is there, and the Handbook says why it is so and how to handle it. The picture of this part is in [the Awareness diagram](../diagrams/components/awareness.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The words are in the [glossary](../GLOSSARY.md). Each half has a document of its own: [the Map](map.md) and [the Handbook](handbook.md). One case through both is in [the walk-through of the forge](walkthrough-forge.md). All examples here are invented. Nothing of this is built.

## Why it is there

An agent that works on infrastructure starts blind. It does not know which clusters there are, what runs on them, or what it must never touch. So it begins with a survey by hand, each agent for itself, and the survey is lost when its work is done. Written documents help little, because they say what was true on the day when somebody wrote them.

With Awareness the agent asks once, and gets what is there now beside what a person has to say about it.

## The two halves

**Who knows a fact decides where it belongs.** What a system can be asked is in the Map. What only a person can say is in the Handbook.

| | The Map | The Handbook |
| --- | --- | --- |
| It says | What is there, how it is set, and what hangs together | Why it is so, what must never be done, how something is done safely, what surprised somebody |
| It is filled by | [Collectors](map.md#collectors), and nobody else | People, and agents whose text a person approves |
| It is kept in | A database, with its past | Texts in git |
| It is wrong when | A collector could not see something | The world changes and nobody corrects the text |
| It shows | The age of every fact | Who approved a text, and when |

How fast a fact changes does not matter. A port that has been the same for years is still collected, so no text about it can go wrong.

| The sentence | Its place |
| --- | --- |
| The forge, an app that holds the code of the company, runs in the cluster `north`, in version 14.2. | The Map |
| The shop must never be changed on a Saturday, because most customers come then. | The Handbook: a rule, and a reason beside it. When it was last changed is the Map's |
| The load balancer has no limit on calls. | The Map |
| What is open to the internet must limit its calls. | The Handbook |
| What people here mean by "the forge". | The Handbook: a [short name](map.md#what-a-thing-is-called), with a query that finds the thing |

Not every sentence that only a person can say belongs in the Handbook. How one works in a repo stands in that repo, and what feedback taught a workflow is a lesson. [The neighbours of the Handbook](handbook.md#the-neighbours) lists them all.

What belongs in neither: a password or a key, and what goes on in a run or a thread, which stands in their own records.

## One question, one answer

```mermaid
flowchart LR
    O["Outside systems:<br/>clusters, clouds,<br/>networks, repos"]
    G["Gateway"]
    P["People"]
    subgraph A["Awareness"]
        C["Collectors"]
        M[("Map<br/>what is there")]
        H["Handbook<br/>why, and how"]
        Q["One question,<br/>one answer"]
    end
    U["Agents of every product,<br/>and people in the Pane"]
    O -->|"reads only"| G --> C --> M --> Q
    P -->|"write and approve"| H --> Q
    Q --> U
```

Nobody has to ask the two halves apart. An answer holds the facts from the Map, and beside each thing the texts of the Handbook that are about it. Its four parts are described in [the Map](map.md#an-answer).

- **People and agents get the same answer to the same question.** A person who opens it in the Pane sees what the agent saw.
- **Loom does not compare the two halves.** A rule says that every public load balancer limits its calls, and the Map shows one with no limit. Both stand in the answer, one beside the other. The reader draws the conclusion.
- **The age is shown, and nothing follows from it.** Awareness states no rule for what an agent does with an old fact. Whoever reads the answer can ask for a look now.

**At the start of its work** an agent gets an overview of its area: what is there, from the Map, and what it has to know, from the Handbook: the [nearest rules](handbook.md#how-a-text-is-read) in full, and the rest as titles. After that it asks.

## Worlds and areas

A **world** is all the infrastructure and software that belong together, such as the network of a home, a company or one of its customers. Each world is closed to the others: it has a database of its own and texts of its own. Who may ask about it is set for each world.

An **area** is the part of a world that some work is about, such as the forge and all that hangs on it. It is a place to begin, and everything else in the same world can be asked for.

So a wall stands around a world, and none around an area. An agent that repairs the forge can follow a trail into the network. It can never end up at another customer.

## Its place in Loom

**Awareness is a part of its own,** beside the engine and the products. The Software Factory is not built on the engine and needs it too, so it can belong to neither.

| Who | What it has to do with Awareness |
| --- | --- |
| A step of a run | Asks through the [gateway](identity-and-the-gateway.md), with a [grant](identity-and-the-gateway.md#grants), which says what it may do, for one world. The answer is kept as a [capture](artifacts.md) of the run |
| An agent of [the Software Factory](software-factory.md) | Asks through the gateway of its own sandbox, for the world that its Project names |
| [The Pane](pane.md) | Shows people the answers, the areas and what the Map doubts |
| The gateway | Lets the collectors read the outside systems and the Handbook its repos, and lets the copy of the Map out to its one place. It is the one part of Loom that Awareness needs |

**Awareness changes nothing in the world.** It has no act that changes an outside system. The one thing that it writes there is its own [copy](map.md#when-everything-is-down), at the place that the owner named. No password and no key stands in it.

**What it does not hold, an agent reads itself.** Such as the log of an app: the agent reads it at the system, through the gateway, with a grant for reading.

**One person and a company** use the same design. For one person, Awareness is a part of the same program as the engine, with a world or two. In a company it runs by itself, for many worlds, and each world has an owner. What the owner decides is listed in [the Map](map.md#whose-decision-it-is).

## When a part fails

| What fails | What is left |
| --- | --- |
| One collector | Its facts grow old, and say so |
| The gateway, or the engine that it stands in | The whole Map grows old, and says so. People in the Pane still get answers. A step or an agent whose question passes through it does not |
| The Map | The [copy](map.md#when-everything-is-down), and the texts of the Handbook |
| The Handbook | The facts, without the texts beside them. Each answer says that they are missing |
| All of Loom | The copy of the Map, and the texts in git |

## Not in this design

- **Writing to infrastructure,** and who gives leave for it. That is a design of its own.
- **What an agent should do** with an old fact, or with a rule and a fact that do not fit.
- **Metrics and logs.** They stay with the monitoring, and the Map can point there.
- **Different rights for the people inside one world.** There is room for them, and no design.
- **When it is built.** The [roadmap](roadmap.md) says that it is being designed.

## Open questions

- **Who may make a world,** and who is its owner when a team works in it?
- **Several worlds in one piece of work.** Somebody who serves two customers may ask about both. Can one run hold a grant for two worlds, and does a wall between them then still mean something?
- **What the overview shows.** How much of an area does an agent get at the start, before it asks?
- The questions about the Map stand in [its own document](map.md#open-questions).
