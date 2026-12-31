# Walk-through: the forge moves to another cluster

This document tests the design of [Awareness](awareness.md) with one case. It follows an agent through [the Map](map.md) and [the Handbook](handbook.md), from its first question to the night when nothing runs. At each step it says which part carries the step, and whether the design holds there.

The words are in the [glossary](../GLOSSARY.md). The case is invented, and nothing of it is built. It plays in the world `example` that the document on the Map uses.

## The case

A small company has two clusters, `north` and `south`. Its forge runs in `north`, behind the load balancer `front`. A person asks an agent to move it to `south`.

```mermaid
sequenceDiagram
    participant H as Person
    participant A as Agent
    participant W as Awareness
    participant R as Repos of the world
    H->>A: move the forge to south
    W->>A: the overview: things, rules, titles
    A->>W: how is it reached from the internet?
    W-->>A: the way, and the texts beside it
    A->>H: a rule and a fact do not fit
    H->>A: that is on purpose
    A->>R: proposes the reason
    H->>R: says yes, and it is merged
    R->>W: the new text
    A->>W: the procedure worked, one step was wrong
    A->>R: proposes the corrected step
```

Each step below ends with one of these verdicts:

- **Holds:** a part of the design carries the step.
- **Holds, with a gap:** a part carries it, and something small is not said.
- **Hole:** no part carries it.

## Before the work: what stands there

The Map has looked at the world for some weeks. In the Handbook stand eight texts about the forge or about groups of things that it belongs to. Among them are:

| Kind | Text | It is about | It stands in |
| --- | --- | --- | --- |
| Short name | "The forge" is the app that answers at `git.example.org` | The forge | The Handbook repo |
| Rule, comes always | Never delete an old volume before the new one was checked | Every volume | The Handbook repo |
| Rule | What is open to the internet must limit its calls | Every load balancer with a public address | The Handbook repo |
| Rule | Only the web page may be public | The forge | The repo that makes the forge |
| Procedure | Moving a volume to another cluster | Every volume | The Handbook repo |
| Trap | The first call after a restart takes a minute. Seen on version 14.1 | The forge | The repo that makes the forge |

**Verdict: holds.** Each text has one kind, one place, and something that it is about.

## Step 1: the agent begins

The person says "move the forge to `south`". The work is about two areas: the forge, and the cluster `south` where it shall go, which has a short name too. So the agent gets the overview of both before its first question. From the Map come the app, its volume with the backup, its public name, and both clusters. From the Handbook come the rule that comes always, then the rule about the web page and any rule about `south`, then the rule on limits, and then the other texts as titles, with their number.

**Verdict: hole.** Awareness can make the overview. No part says who asks for it. A run of the engine does not say which world and which areas it is about, and nothing puts the overview into the context of its first step. In the Software Factory the Project names the world, and not the areas.

## Step 2: how is the forge reached from the internet?

The agent takes the helper "the way" and gets the answer that stands in [the Map](map.md#how-is-the-forge-reached-from-the-internet): name, address, load balancer, entrance, app, each with its source and its age. It also says that the site `lab` could not be looked at. So the agent knows that a way through there would not show.

Beside the load balancer stands the rule on limits. The agent read it at the start as one of several. Now it stands beside the one thing that it is about, because this load balancer fits the pattern of the text. Nobody had to ask for it.

**Verdict: holds.**

## Step 3: a rule and a fact do not fit

The rule says that what is open to the internet must limit its calls. The Map says "Limit on calls: empty", so the system itself says that there is none. The agent reads both and tells the person.

**Verdict: holds, as it was meant.** Loom does not compare, so this was seen only because somebody asked about this load balancer and read both sides. Had the forge never moved, the rule would still be broken, and nobody would know. That is the price of the decision, and it is paid here.

"Empty" did its work. Had the answer been "not reported", the agent would have had to look at the system itself.

## Step 4: the person gives the reason

The person answers: "That is on purpose, until the new firewall is there." Only a person can say that. The agent writes it as a reason about the load balancer `front`, which names the rule that it breaks, and proposes it.

Two things are not simple here.

- **Which repo?** The text belongs in the repo that makes the load balancer. The Map often cannot say which repo that is, because most systems do not tell. The agent may find it, or the person says it. Otherwise the text goes to the Handbook repo, which is always right enough, and can be moved later.
- **With which leave?** By the [rule on grants](identity-and-the-gateway.md#grants), all that a run may reach is declared before it starts. Nobody knows before the start that a reason will come up, or in which repo it belongs. So each workflow that may propose texts needs a grant to open a change in every repo of the world. That is wide for a run that only wanted to move a forge.

**Verdict: hole,** in the leave. The place is clear.

## Step 5: the person says yes

The person opens the change in the Pane, on a phone, and sees one sentence, what it is about, and beside it the rule that it is an exception to. The change holds no other file. They say yes, and Loom merges.

While the run waits at a gate, this works: the yes is the answer of the gate, for exactly this change. But nobody wants the forge to wait for a sentence. The run goes on, and may have ended when the yes comes, a day later.

**Verdict: hole.** A yes with no run that waits for it has no part that merges. The person can always merge at the place where the repo lives. So the text is not lost, but the easy way is missing.

## Step 6: the next agent reads it

The Map sees that the repo has a new commit, and the Handbook reads its texts again. From then on, whoever asks about `front` sees the rule and the reason beside it, also at the start of a work, with the person who said yes, and the day. No other agent asks the person the same question.

**Verdict: holds.**

## Step 7: the procedure is followed

The agent opens the procedure for moving a volume. It shows when it last worked: in spring. The third step is not enough: it compares only the number of files, and one file was cut short. The agent compares their sizes too, copies that file again, and all goes well.

It then does two things. It proposes the corrected step, as in step 4. And it leaves two notes of use: the text that counts now was wrong today, and the proposed one worked. So the next agent is warned at once. When the person has merged the change, the procedure shows that it worked today, in the new words.

To do the move itself, the agent writes to the infrastructure. That is no part of Awareness.

**Verdict: holds, with a gap.** The note has to name the exact text that was followed. Otherwise a procedure would show "worked today" for words that nobody has tried. And the grant has to allow notes beside questions.

## Step 8: the forge is somewhere else

For an hour there are two apps that answer at `git.example.org`. The short name `forge` finds both, and the Map says so. Then the old one is gone, and the short name finds one thing again. Nobody had to change it, because its query asks for the public name and not for the cluster. Every text about the forge is still about the forge.

A query that had named the cluster `north` would now find nothing. The rules about the forge could not be placed. The overview and every answer would say so until one line is changed.

**Verdict: holds, with a gap.** During that hour the texts about the forge must not vanish. They have to stand beside both apps.

## Step 9: what is left behind

The old volume is still there. The rule that comes always has told the agent not to delete it before the new one was checked. It is a text, and no lock: an agent with the grant to delete could still do it.

Some weeks later the new firewall is there, and the load balancer `front` is taken away. The reason from step 4 is now about a thing that is gone. The text says so, and is listed in the Pane as one that cannot be placed. A person or an agent proposes to take it out.

Had `front` stayed and only got its limit, nothing would tell that the reason no longer holds. "Until the new firewall is there" stands in words, and Loom does not watch it. The next reader sees a limit in the Map and a reason for having none beside it.

**Verdict: holds.**

## Step 10: the night when nothing runs

The cluster `south` fails, and with it the forge. The Handbook repo and most repos of the world stand on that forge. Loom is down too.

The person opens the [copy](map.md#when-everything-is-down) on a phone. It holds the short names, what was there, and the texts of the Handbook, with the procedure for bringing the forge back. That procedure shows "no use known", so the person goes slowly.

**Verdict: holds, because of the copy.** "The texts are in git" would not have been enough. When git itself is what failed, only the copy and the clones of people are left.

## What the walk-through found

| Nr | Hole or gap | Shows in | Size | What became of it |
| --- | --- | --- | --- | --- |
| 1 | Nobody says which world and areas a run is about, and nothing puts the overview into its context | Step 1 | Large | Asked of the engine, in [the list of needs](engine-needs.md#what-awareness-asks). For the Software Factory it is [open](handbook.md#open-questions) |
| 2 | An agent that comes upon a text needs the leave to propose it, in a repo that nobody knew before | Step 4 | Medium | Open in [subject 55](../deep-dives.md#55-how-an-agent-proposes-a-text-of-the-handbook) |
| 3 | A yes that comes when no run waits for it | Step 5 | Medium | Open in the same subject |
| 4 | Which repo makes a thing is often not known | Step 4 | Small | Closed: then the text stands in the Handbook repo |
| 5 | A note of use has to name the exact text | Step 7 | Small | Closed in [the Handbook](handbook.md#notes-of-use) |
| 6 | Where the texts stand while a short name finds two things | Step 8 | Small | Closed in [the Handbook](handbook.md#short-names) |

**What held:** the line between the two halves. At no step was it in doubt whether something belongs in the Map or in the Handbook, and at no step did one half need to write into the other.

**What it costs that Loom does not compare** shows in steps 3 and 9. A broken rule and a reason that has run out are seen only by somebody who asks about that very thing.
