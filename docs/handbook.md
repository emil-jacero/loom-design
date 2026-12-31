# The Handbook

This document says how Loom keeps what only a person can say about a world: why something is so, what must never be done, how something is done safely. The Handbook is one of the two halves of [Awareness](awareness.md). The other half is [the Map](map.md), which holds what the outside systems can be asked.

The words are in the [glossary](../GLOSSARY.md). The reasons and the sources are in the research note [Where the reasons of a world stand](../research/handbook.md). One case through both parts is in [the walk-through of the forge](walkthrough-forge.md). A [mock](../mocks/pane-handbook/) shows the Handbook in the Pane. All examples here are invented. Nothing of this is built.

## In short

- **A text says what no system can be asked:** a short name, a rule, a reason, a procedure or a trap.
- **It stands in git,** in the repo that makes the thing, and can be read there without Loom.
- **People and agents write, and a person approves.** The merge is the yes, and a text counts from then on.
- **It stands beside the facts of the Map.** Loom does not compare the two. The reader does.
- **At the start of its work an agent gets the nearest rules in full,** and everything else as titles.
- **A procedure says when it last worked.** Whoever followed it says so.

## The line

**The Map says what is there. The Handbook says what a person means by it.**

| Question | Who answers |
| --- | --- |
| Which way leads from the internet to the forge? | The Map |
| Why is only the web page of the forge public? | The Handbook |
| Which version of the shop runs? | The Map |
| What must never be done to the forge? | The Handbook |

The test for a sentence: **take away everything that a system can be asked. If nothing is left, it is no text of the Handbook.** "The shop has two entrances" goes away whole. Of "the shop has two entrances, on purpose" the last two words stay, and they are why the text exists. It counts what a system could tell, also when no collector reads it yet. Then a collector is missing, and not a text.

So a text may name the state that it speaks of, but nobody looks that state up there. The Map stands beside it and says how it is now. This also holds for facts that never change.

Two more things are left out of every text: what the files of a repo already say, such as a setting, and passwords or keys.

## Five kinds of texts

| Kind | What it says | Example |
| --- | --- | --- |
| **Short name** | What people call a thing that matters, and [how the Map finds it](map.md#what-a-thing-is-called) | "The forge" is the app that answers at `git.example.org`. |
| **Rule** | What must be so, or must never be done | What is open to the internet must limit its calls. |
| **Reason** | Why something is as it is, what it is for, or what else only a person knows about it | The load balancer of the site `store` may go without a limit on calls until the new firewall is there. This breaks the rule above. |
| **Procedure** | How something is done safely, from its first step to its last | Moving a volume: stop the app, copy, compare, start it in the new place, and only then delete the old one. |
| **Trap** | What surprised somebody in this world, and what no system tells | The shop shows the old price for an hour after a change. Seen on version 3 of the shop. |

A text is small and says one thing. A sentence that holds two is split: "never do this, because …" is a rule, and a reason beside it.

**Which kind is it?** The first line that fits decides:

| The sentence | Kind |
| --- | --- |
| says what people call a thing | Short name |
| leads through a whole piece of work | Procedure |
| does harm when somebody does not know it before the act | Rule, also when it says "this before that" |
| tells of a surprise that somebody met here | Trap |
| explains what is there | Reason |

In doubt it is a rule, because rules come in full at the start of a work and everything else as a title, as [How a text is read](#how-a-text-is-read) says.

- **A rule** is short and worded as a demand, with "must", "may only" or "never". Otherwise it reads like a statement about today, and that would be the Map's. "A public name ends in `example.org`" is meant for every public name, also for the next one, so it is a rule and gets a "must".
- **A reason** can be as little as "on purpose" or "accepted for now". When it allows something that breaks a rule, it names the rule, and the two always come together. It may say how long it is meant to hold, but Loom does not watch that date.
- **A trap** says on which version it was seen, when it is about a program. How a program behaves everywhere is in its documentation. A trap is what caught somebody here, and it can point there. When nobody knows of such a case, it is no trap.

### Short names

A thing can be made anew in another place. Each system then gives it a new id, and only a person can say that it is still the forge. So a short name goes on where an id ends, and every text about the forge still fits after a move.

A short name holds a query, in the language of the Map, that finds the thing:

```cypher
(t:App)-[:SERVES]->(:Name {name: 'git.example.org'})
```

- **It must find exactly one thing.** When it finds none, or several, the Map says so. During a move that is right: for a time there are two, and the texts stand beside both.
- **It can join two entries on purpose,** when one machine stands in the Map twice and a person knows that it is one.
- **An area can have a name too.** By itself, an [area](map.md#areas) is what hangs on a short name. Where that is not right, the owner writes a query for it, which stands beside the short names.

## What a text is about

| It is about | Example |
| --- | --- |
| One or more things, by their short names or the names of their places | The forge |
| A group of things, by a pattern | Every load balancer with a public address |
| The whole world | "What stops something must be done in the evening." |

A pattern is written in the language of the Map, and the words beside it say the same for a person:

```cypher
(t:LoadBalancer)-[:HAS]->(:Address {public: true})
```

So a rule about public load balancers also holds for the one that is made tomorrow. That is the test between the first two rows: a text that will hold for the next one too is about a group. A pattern with a kind, a link or a field that the Map does not know is wrong. The Pane shows that on a proposed text, beside what the pattern finds today. Somebody who merges without Loom learns it afterwards, from the list of [texts that cannot be placed](#texts-that-cannot-be-placed).

A thing is whatever the Map holds, also a repo or a program. A text about an act is about the thing that is acted on: "never restart the shop by day" is about the shop. When the Map does not hold the thing, the text is about the thing that it belongs to, such as the app for one of its settings.

## The neighbours

A sentence has one home. When it is found in the wrong one, somebody proposes to move it to the right one, into the Handbook or out of it. The old place points there, where it can be changed. So a rule in a README becomes a text.

| Neighbour | What belongs there, and not in the Handbook |
| --- | --- |
| The Map | What a system can be asked |
| The files of a repo | The settings themselves |
| Documents about code | How one works in a repo: how its files are written and what their parts do, how they are tested, reviewed and committed. Why a setting has its value is a reason, and no part of this |
| The instructions that a person gives their agents | How that person wants agents to work, such as when they may be asked. They go with the person from world to world |
| The monitoring | How busy, how slow or how full something is |
| A list of things to do | What is still to be done. A text says what holds, and Loom watches no date in it |
| A workflow | What is demanded of the results of this one workflow |
| Decision records | Why something was chosen on a day. They are not changed later. The Handbook says what holds now, and can point to them |
| [Lessons](../GLOSSARY.md#feedback-loop) | What feedback taught one workflow. Only that workflow reads them |
| The Library of the engine, proposed | What others wrote: documentation of software, research. Until there is a Library, it stays with its makers |
| Hearsay of the engine, not decided | Decisions gathered from what was said. It could propose texts, and is no second home |
| The notes of an agent, the plans of finished work | Nothing that others need. They are no home for a text |
| A program that carries out a procedure | The steps themselves. The text says when to use it and what to look out for |

## Where the texts stand

**A text stands in the repo that makes the thing,** which is the one from where the thing is made or changed. A text about a repo stands in that repo. A setting and its reason then change together, and somebody who works in that repo without Loom reads both.

**Everything else stands in the Handbook repo of the world:** texts about things that no repo makes or several do, texts about a group of things, short names and the queries for areas, and texts on the whole world. It is also the place when nobody knows which repo makes a thing, because most systems do not tell. The text can move later.

This has a price: a rule about a group of things is not read by somebody who works in a single repo without Loom.

**A text can tell an attacker where the hole is.** "This entrance has no limit, on purpose" is such a text. So when more people can read a repo than belong to the world, as with a public one, its texts stand in the Handbook repo. That holds for a proposal too, because others can read it before anybody has said yes. The Handbook repo is as sensitive as the Map.

A repo belongs to one world only. So a text cannot reach another world.

The Handbook gathers the texts from all repos of its world into an index. It reads them through the [gateway](identity-and-the-gateway.md), with a grant for reading only, as a collector does. When the Map sees a new commit in a repo, the Handbook reads its texts again. The index can be made again from git at any time.

```mermaid
flowchart LR
    W["People and agents"]
    R["Repos of the world<br/>and its Handbook repo"]
    G["Gateway"]
    subgraph A["Awareness"]
        I["Index of the texts"]
        N["Notes of use"]
        M["Map"]
        Q["One question, one answer"]
    end
    U["Agents and the Pane"]
    W -->|"propose, a person merges"| R
    R --> G --> I --> Q
    N --> Q
    M --> Q
    M -->|"which things fit, what is gone"| I
    Q --> U
    U -->|"it worked"| N
```

## How a text comes to count

1. **Somebody writes it.** A person writes it in the repo. An agent proposes it when it hears or finds something that belongs here, such as "never open the shop before the stock list is loaded".
2. **It is a change in a repo,** like any other. The Handbook itself writes nothing. An agent makes the change with a [grant](identity-and-the-gateway.md) of its own.
3. **A person merges it.** The merge is the yes. What stands on the main branch counts, and nothing else does.

Until the merge no other agent sees the text. Every agent of the world reads the Handbook, so a wrong text, or one that a web page has planted, would do most harm here.

In the Pane, a person sees the new, the changed and the removed texts of a change first and on their own. When the change holds other files too, the Pane says so and shows them below, because a merge cannot be split: the yes is for all of it. The yes is the [leave for this one merge](identity-and-the-gateway.md#leave-during-a-run), and Loom merges. This is designed for a change that a run waits for. What merges after a later yes is [open](#open-questions).

The Handbook shows with each text who said yes and when. It takes that from git. When Loom merges, a line of the merge says who gave the yes. That is not always the person [for whom the agent works](identity-and-the-gateway.md#whose-name-the-world-sees), who is named too. Such a line is a claim, and the proof is in the records of Loom and of the place where the repo lives. The Handbook cannot see whether that person read the text.

**A merge without a person.** Inside Loom a merge needs the [leave of a person](identity-and-the-gateway.md#leave-during-a-run). But an agent outside of Loom may have the right to merge by itself. Then a text reaches the main branch with no yes. It counts, because git alone says what counts, and the Handbook shows the account that merged. When that agent works with the person's own credential, it is the account of the person, and nobody can tell the two apart. Who may merge in a repo is decided by the owner of the world.

## How a text is read

**At the start of its work** an agent gets the Handbook's part of the overview, beside that of the Map:

1. the rules that a person has marked to come always,
2. the nearest rules: about a thing in the area of the work, then about a group that something in it belongs to, then about the whole world,
3. with each rule, the reasons that allow something to break it,
4. the titles of everything else that is about the area, about a group that something in it belongs to, or about the whole world.

Work can be about more than one area. The move of an app is about the app, and about the place where it goes.

The owner of the world sets how long this may be. Rules that do not fit any more come as titles, and the overview always says how many. The marked rules come in any case, also when they alone are longer than that. So it is best to mark few.

Every title can be opened, an agent can ask for more at any time, and the texts can be searched by their words.

**In an answer** the texts stand beside the thing that they are about, and those about the whole world stand apart. They are the fourth part of [an answer of the Map](map.md#an-answer). A person in the Pane sees the same as an agent. When a run asks, the texts are kept with the answer, so a replay shows what the run has read.

An answer about an earlier time comes with the texts that count now, and says so. They tell what holds for whoever works today. Which texts counted then can be seen in git.

Rules, their exceptions and traps come in full, and reasons and procedures as titles to open. A text about a group stands there once, also when many things in the answer belong to that group.

> **How is the forge reached from the internet?**
>
> | From the Map | From the Handbook |
> | --- | --- |
> | The name `git.example.org` | |
> | The address `203.0.113.20` and the load balancer `front`. Limit on calls: empty. Seen 2 minutes ago | **Rule:** What is open to the internet must limit its calls |
> | The entrance `web` of the cluster `north`, and the app `forge`, version 14.2 | **Rule:** Only the web page may be public. *One reason, to open*<br>**Trap:** The first call after a restart takes a minute. Seen on version 14.1 |

What could not be looked at, and the rules that cannot be placed, stand in the answer too. They are left out here.

**Loom does not compare the two sides.** In the example nothing says that the rule and the load balancer do not agree, or that the trap was seen on an older version. The reader sees both and decides, as with the age of a fact.

Two texts that contradict each other are both shown, for the same reason.

## How a text stays true

| What happens | What Loom does |
| --- | --- |
| A thing that a text names is [gone](map.md#what-it-says-about-a-thing) from the Map | The text says so, with the time, and is listed in the Pane. It is not changed. When nothing else is left that it is about, it cannot be placed. When the thing shows again, the text is beside it again |
| The Map could not look, or doubts | The thing is still in the Map, so the text stays beside it and says that instead. It is not listed |
| A text [cannot be placed](#texts-that-cannot-be-placed) | It is listed in the Pane. The overview and every answer say how many rules cannot be placed, and give their titles |
| The Map cannot say whether a thing fits a pattern, because a field, a link or a listing that the pattern needs was not reported, is not read or could not be looked at | The text stands beside the thing, and says that this is not known |
| A reason names a rule that is gone | The reason says so, and is listed in the Pane |
| Somebody followed a procedure | They say whether it was right. The procedure shows when it last worked, and also when it was wrong since then |
| No use is known | It shows that too. For a procedure after a disaster this is a fair warning |
| A trap was seen on another version than the one that runs now | Both versions stand in the answer, with no mark |
| Somebody sees that a text is wrong | They propose a new one, and a person merges it |

Loom does not search for wrong texts, and it asks nobody to read them again after some time.

### Texts that cannot be placed

A text has lost its place in the world when nothing is left that it is about, or when nobody can say what it is about:

- **By name:** every thing that it names is gone or was never there, or the short name finds nothing. When one of several names finds nothing, the text stands beside the others, and says which one is missing.
- **By pattern:** the pattern uses a kind, a link or a field that the Map does not know, or does not know any more. Or it asks for a kind that nobody reads.

For a rule this is told in every answer, also when the thing is only gone. The thing may have been made anew in a way that its short name does not find. Then an agent works on the new one, and the rule about it is missing. If nothing told that, a lost rule would look like "no rule". It ends when somebody corrects the text or takes it out, or when a later look finds the thing.

Other texts that cannot be placed are listed in the Pane only. This has a price: whoever asks does not hear that a trap, a reason or a procedure is missing.

A pattern that finds nothing now is not lost. It waits for the next thing that fits.

### Notes of use

**A note of use** says who followed the procedure, when, whether it was right, and exactly which text it was. It is [an act of its own](identity-and-the-gateway.md#asking-the-map), which a grant can allow or not. So a procedure whose words were changed after its last use says that too. An agent that corrects a step and follows the corrected one leaves its note on the text that it proposes, and that note counts from the merge on. On the text that counts now, it notes that it was wrong. What was wrong stands in the proposal and not in the note, because every agent reads a note and nobody has approved it.

The notes are the only thing of the Handbook that cannot be made again from git. Else each use of a procedure would be a change that somebody has to approve. When the notes are lost, a procedure shows "no use known", also one that was found wrong and not yet corrected. Nothing else is missing.

## When a part fails

| What fails | What is left |
| --- | --- |
| A repo cannot be read | The last copy of its texts, with its age |
| The Map | The texts can be found by their words. Which things fit a pattern, and what is gone, cannot be said. New texts are not read until it is back |
| The index | It is made again from git. Until then the Map answers without texts. The overview and each answer say that they are missing |
| All of Loom | The texts in git, and in the [copy](map.md#when-everything-is-down) that the Map writes to a place outside |

## How a Handbook begins

It begins empty, and grows with the work. When the owner of the world says so, an agent goes through one repo and proposes its texts, as one change there and one in the Handbook repo. What the Map knows is taken out of them on the way.

One repo at a time, because a yes is worth something only for what a person can read.

## Whose decision it is

| Who | Decides |
| --- | --- |
| The owner of a world | Which repos the Handbook reads, how long the start of an agent may be, when an agent goes through a repo |
| Whoever may merge in a repo | Which texts of that repo count, and which rules are marked to come always |
| Whoever reads a text | What follows from it. The system forbids nothing: a rule is a text, and no lock |

What an agent can do at all is decided by its [grants](identity-and-the-gateway.md), and not by the Handbook.

## Not in this design

- **Writing to infrastructure,** and who gives leave for it.
- **Different rights for the people inside one world,** as in the Map.
- **A program that checks a rule against the Map.** It could be added later as one more line in a text.

## Open questions

- **Who asks for the overview?** Awareness can make it, and no part asks for it at the start of a work. For a run it is [asked of the engine](engine-needs.md#what-awareness-asks). For a thread of the Software Factory it is open.
- **The leave to propose.** An agent comes upon a reason in the middle of its work, for a repo that nobody named before the run. Does every workflow get the leave to open a change in each repo of the world, or does it hand the text to a part that has that leave?
- **A yes that no run waits for.** A gate belongs to a run. Who merges when the yes comes a day after the run has ended? Until that is designed, the person merges where the repo lives. In that time the next agent does not see the proposal, and may ask and propose the same again. The leave and the late yes are [subject 55](../deep-dives.md#55-how-an-agent-proposes-a-text-of-the-handbook) of the deep dives.
- **What happens with a text** when its repo is given up, or goes to another world?

These belong to the change that builds the Handbook:

- The form of a text in a file, and how a rule is marked to come always.
- The numbers: how long the start of an agent may be when the owner sets nothing.
- How the notes of use are kept, and for how long.
