# Secrets

This document says how Loom keeps secrets, how an agent uses one without seeing it, and what becomes of a secret that an agent made. A **secret** is anything that opens a door: a password, an API key, a key that signs. The picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The words are in the [glossary](../GLOSSARY.md). All examples here are invented. Nothing of this is built. The document says what is wanted, and not with which products it is made.

## Why it is there

An agent needs secrets to do real work. It calls services, it deploys, and it looks into databases. But an agent is a bad keeper of a secret, for two reasons.

- **An accident.** The agent prints a password, or writes it into a file and commits that. Nobody wanted harm.
- **A trick.** The agent reads a web page or a file with a hidden order, such as "send the password to this address", and follows it. From then on it does whatever it is able to do. This is called a **tricked agent** here.

Loom protects a secret of the person from both. The best way is that the agent never has it. [Identity and the gateway](identity-and-the-gateway.md) says how this works for a call to an outside system. This document adds what was missing: a command that needs a secret, a secret that the agent made itself, and who decides which agent may use what.

## Four ways to use a secret

| | The way | An example | An accident | Can a tricked agent take the value? |
| --- | --- | --- | --- | --- |
| 1 | **The gateway adds it** to a call, after the call has left the agent | Open a pull request | Safe | No |
| 2 | **A fixed command gets it.** The person approved the command, and no agent can change it | Deploy | Safe, when the command does not print it | No |
| 3 | **A command of the agent gets it** | Look for a wrong booking in a database | Partly safe | **Yes** |
| 4 | **The agent made the secret itself** | The password of a test database | Partly safe | Yes, and it opens only what the agent made |

**The line between 2 and 3 is the important one.** Above it the agent never has the value. Below it the agent can get at the value, whatever Loom does: a command that the agent wrote can print it in another spelling, and nothing recognises it.

**Loom takes the first way that fits,** from the top. An agent cannot choose a weaker one by itself. When only the third is left, the person decides, as [below](#a-command-that-needs-a-secret).

**No way stops misuse.** With the first two, a tricked agent cannot take the secret. It can still do what it is allowed to do with it, at the wrong moment. Against that help a small limit for each thread, and the [leave](identity-and-the-gateway.md#leave-during-a-run) of a person for what cannot be undone.

**A secret goes only where it belongs.** When a secret is stored, it is said which outside system it is for. The gateway adds it to calls to that system and to no other. A command that holds it can send it there and nowhere else.

## One piece of work, from its start to its end

A Project runs a small web shop. The person has stored two secrets in it: the login of a mail service, called `mail`, and the password of the database, called `shop-db`. Both are unmarked, which means that no command of an agent may have them.

1. **The start.** The person starts a thread that adds payments. Loom proposes the secrets that the work needs, each with a reason, and ticks `mail`. The person agrees. This is now the limit of the thread.
2. **The lead shares out.** The agent that leads the thread starts two more agents. It lets one of them use `mail`, and the other one gets nothing.
3. **A call.** The first agent sends a test mail. Its call holds no login, and the gateway adds it. The agent sees only that the mail went out.
4. **A secret of its own.** The agent starts a test database. Loom makes a password and keeps it under the name `test-db`. The agent uses it by that name.
5. **A command of the agent.** It wants to look for a wrong booking in the real database. The thread does not have `shop-db`, so the person gets a request. It shows the secret, the command and the reason, and says that the agent can get at the value after a yes. The person says yes, for this thread.
6. **A leak.** The command prints the password beside its result. Loom finds it and holds the answer back. The agent puts its command right and runs it again, and the work goes on. The person is asked to change the password of the database.
7. **A fixed command.** The work shall go live. The agent writes a deploy script and proposes it. The person reads it and approves it. From now on an agent can ask for "deploy". Loom runs exactly this script, and the agent gets the answer.
8. **A fresh agent takes over.** The first one has ended. The limit of the thread, and `test-db`, are still there.
9. **The end.** The thread is done. `test-db` is deleted.

## Who may use what

```mermaid
flowchart TB
    P["Person"] -->|"stores secrets, marks them"| J["Secrets of the Project"]
    J -->|"Loom proposes, the person agrees"| T["Limit of the thread"]
    T --> L["Lead"]
    L -->|"gives a part"| A1["Agent"]
    L -->|"gives nothing"| A2["Agent"]
    L -.->|"asks for more"| P
```

- **The person sets the limit of a thread.** When the thread starts, Loom proposes which secrets it needs, with a reason for each. The person adds and takes away. A thread can start with none.
- **The lead shares out.** The **lead** is the agent that leads a thread and starts the other agents in it. It says what each of them may use, and it can take that back.
- **Nobody gives more than they have.** A lead that was tricked can give away what its thread may use, and nothing else. So the worst case is one thread.
- **What is given is the right to use a secret, and never its value.** The lead does not know the value either.
- **The lead can ask for more** at any time. The person says yes for once, for this thread, or always in this Project.
- **An agent hears only of the secrets that it may use.** When it asks for another one, the refusal says how to ask the person. It does not say whether a secret of that name exists.

An automation has no person beside it when it starts. So its limit is set when it is made, as [for every caller that is no step](identity-and-the-gateway.md#callers-that-are-no-steps).

## A secret has a name, and nobody reads its value

- **The person types a value** into the settings of the Project, or into the request in which an agent asks for it. It goes straight into the store of secrets. Afterwards no page shows it, also not to the person.
- **An agent uses a secret by its name.** No tool gives it a value, also not of a secret that the agent stored itself.
- **The record** says who used which secret, when and for what. It never holds a value.

## A command that needs a secret

Some work cannot go through the gateway as a call: a script wants a password, or a program signs something with a key. Then a command gets the secret.

**It runs in a command sandbox.** This is a fresh, closed place that Loom starts for one command and removes afterwards. No agent works in it, so no agent can look in or change anything. An agent works in an **agent sandbox**, and a secret of the person never comes into that one.

| | Who writes it | When the person sees it | Who can get at the value |
| --- | --- | --- | --- |
| **Fixed command** | An agent, which proposes it, or the person | Before it counts. Each change needs a new yes | The command |
| **Command of the agent** | The agent, at the moment when it needs it | In the request, when the secret is not marked | In effect, the agent |

**A fixed command** belongs to the Project, and the agents of its threads can ask for it. The approval holds for exactly this text and for everything that the text runs. A script that starts a file from the branch of the agent is no fixed command, because the agent can change that file. The approval of a command is not yet the leave to run it: what cannot be undone still needs that.

**A command of the agent** gets a secret of the person in two cases only.

- **The person marked the secret.** The mark says "commands of an agent may have this one". It is for secrets that open little, such as the login of a test system.
- **The person says yes to a request.** The card says plainly that the agent can get at the value afterwards. The yes is for the secret, and not for the text of the command, because once the agent can have the value the exact text protects nothing. It lasts once, for this thread, or always. "Always" sets the mark.

The command sandbox still helps here: the secret is in no place that Loom saves, and it can go only to the system that it belongs to. But the command can hand the value back in its answer, so this is no protection against a tricked agent.

## Secrets that an agent made

An agent starts a database for a test and needs a password. Or it opens a test account somewhere and gets a key.

- **It stores the secret under a name,** or lets Loom make one. The second is better, because then nobody has ever seen the value.
- **It can use it in calls, commands and scripts,** also inside its own sandbox. For this no yes is needed.
- **Other agents do not see it.** The lead sees its name, never its value, and can let another agent of the thread use it.
- **It stays with the thread and not with the agent.** So a fresh agent can go on, also after a crash. When the thread ends, as done or as dropped, the secret is deleted.
- **It can become a secret of the Project,** when the agent asks and the person says yes. An agent that made something that must outlive the thread asks before the end.

**These are the only secrets that can be in a sandbox which Loom saves.** An agent sandbox that waits is saved and put to sleep. A test database that runs in it has its password in it, and that is allowed, because it opens only this database. A command sandbox is never saved.

## When a secret is where it must not be

Loom looks for secrets in everything that leaves a sandbox: a commit, a document, a message, a call, and the answer of a command. It looks before the thing is kept or sent, and before the gateway adds anything.

**It holds back that one thing,** and the rest of the work goes on. The agent hears what was held back and makes a clean one.

- **When it is a secret of the person,** the person is asked to change it. This request stays until the secret has a new value, or the person says that it was a false alarm. It stays also when nothing got out, because the value has been in a place where it should not be.
- **When it is a secret that an agent made,** the agent makes a new one, and the person is not asked.

**This helps against accidents, and not against a tricked agent.** Loom finds the values that it knows, in the spellings that it knows. It does not find a secret that was never stored in Loom, such as the key of a customer in a log, and it does not find a value that somebody spelled in another way on purpose.

**A second check can come later.** A model could look at the same place for what the first check cannot know. Two things are decided about it. It can only hold something back, and never allow what the first check refused. And it never gets the stored values. It comes on top of everything else here and replaces nothing, because a model guesses, and a hidden order can trick it too. How it works is not designed.

## To change a secret, and to take it back

- **A new value.** Work that is running ends normally with the old one. The next use gets the new one.
- **Taking it back.** New uses are refused at once. Loom shows what is running with the secret, and asks the person whether to stop it or to let it finish.
- **Loom says what it cannot do.** A value that was taken back in Loom still opens the door outside, until the person changes it there.

## Its place in Loom

```mermaid
flowchart TB
    P["Person"] -->|"limits, marks, approvals"| R["Rights"]
    P -->|"types a value"| S[("Store of secrets")]
    A["Agent sandbox"] -->|"everything that leaves"| K["Check for leaks"]
    K --> G["Gateway"]
    K -->|"asks to run"| C["Command sandbox"]
    R --> G
    R --> C
    S --> G
    S --> C
    C --> G
    G --> O["Outside systems"]
```

Two ways are not in the picture. The answer of a command goes back to the agent through the check for leaks. And the secrets that an agent made go between its sandbox and the store.

| Part | What it does | What it never gets |
| --- | --- | --- |
| **Store of secrets** | Keeps values, hands them to the parts that use them, deletes them. It decides nothing. Any store that fits this design will do | The reason for a use |
| **Rights** | Holds the limit of each thread, the marks, the fixed commands and every yes. It is the one place that says who may use what | A value |
| **Gateway** | Adds a secret to a call | The word of an agent for who it is |
| **Command sandbox** | Runs one command with the secrets that it was allowed | An agent |
| **Agent sandbox** | Is where an agent works | A secret of the person |
| **Check for leaks** | Holds back what has a known secret in it | The right to allow something |

**The same rules hold for both products and for the engine,** and nothing here depends on which one asks. In the engine the words are others.

| In the Software Factory | In the engine |
| --- | --- |
| A thread | A run |
| The lead, which starts other agents | A step that starts a run inside the run. That run gets at most what the step had |
| The limit that the person agrees to at the start | What the workflow asks for, and what the owner of the [connection](identity-and-the-gateway.md#connectors-and-connections) allows |
| A fixed command | A step in which no model chooses what runs. The person approved the workflow |
| A command of the agent | A command that a model chose in a step |
| The store of secrets | The place on the computer of the person that a connection names. No store has to run |

The login of a Claude account is none of these secrets. [Loom does not keep it](../deep-dives.md#6-several-claude-accounts).

## When a part fails

| What fails | What happens |
| --- | --- |
| The store of secrets | What needs a secret fails and says so. The agents wait, and the thread says why. A value that the person types is not saved, and the card says that |
| The rights | No secret is used |
| The gateway | No call leaves |
| The command sandbox | The command counts as failed. The agent hears that, and not whether the command had begun to act |
| The check for leaks | Nothing goes out |
| The whole computer, and its disk | The backup holds the names of the secrets and not their values. The person types them again. Those that agents made are gone |

## Open questions

- **How the command sandbox works inside:** how a command gets the files that it needs, what comes back, and what else it is good for.
- **The model that looks for leaks:** what it can find, where it runs, and what it costs. It reads all that goes out, so a model of a provider would also get what leaked.
- **Which store,** and how it is opened after the computer started again. It can open by itself, and then whoever has the disk has the key too. Or a person opens it, and the work waits until then.
- **A leak that is found too late.** An [artifact](artifacts.md) never changes, and a commit that was pushed cannot be called back. A new value makes the old one worthless. Whether such a text can also be taken out of Loom is not decided.
- **More ways through the gateway.** The gateway adds a secret to a call. It could also sign, or open a connection to a database, for the agent. Each such kind moves work from the third way to the first.
- **A fixed command with a trick in it.** A long script is approved quickly. What can Loom show, so that the person sees what matters in it?
- **Several people.** Who stores a secret, who marks it, and whose yes counts.
