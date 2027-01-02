# Messages

This document says how the agents of Loom talk to a person: what they can ask, where the person sees it, and what becomes of the answer. **Messages** is the part of Loom that carries this, and the **Inbox** is its screen. The picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The words are in the [glossary](../GLOSSARY.md). All examples here are invented. Nothing of this is built. Messages between agents are not part of it.

## Why it is there

An agent works fast, and then stands still because of a question that nobody saw. Or it does not ask, and guesses. Or it asks about so much that the person stops reading. So three things must be clear at a glance: what needs the person, what stands still because of it, and what can wait.

Agents ask in two products. In [the Software Factory](software-factory.md) they work on threads. In the Integration Platform an [automation](automation.md) can stop at a gate and ask. The two products are built apart for now, because they are so different, and they are to become one later. The Inbox is the first part that they share. The person has one place to look, and a question looks the same wherever it comes from.

## What an agent can ask for

An agent asks with a **request**. There are eight kinds.

| Kind | What the person sees | What the person can press | What the agent gets back |
| --- | --- | --- | --- |
| **Answer** | A question, with choices, with fields such as a number or a text, or open for free words | One choice or several, values for the fields, or own words | The picks, the values and the words |
| **Pick between designs** | Two or more pictures or pages side by side | One of them | Which one |
| **Review** | What is to be reviewed, at one revision, and a way to open it | "Approve", "Give feedback", or "Approve with feedback", as [the Software Factory](software-factory.md#reviews) says | The verdict and the feedback |
| **Merge** | The repo, the change at one version, and how the checks of this version stand | "Merge it", which acts at once, or "Not yet" | That it is merged, or what is missing |
| **Work by hand** | The steps, one by one | "Done", with how it went, or "I cannot do this" | How it went |
| **Command** | The exact command, and where it can run | Run it on a connected computer, or run it by hand | What the command printed |
| **Secret** | The name of the secret, what it is for, and where the person finds it | A field for the value, and "Save" | That the secret is there, and never its value |
| **Leave** | The exact act that the agent wants to do | Yes, for one of three [lengths](#leave), or no | Whether it may, and for how long |

**Loom draws every request.** The agent hands over the parts, and never the look. So a person learns one form, and it also works on a phone. For something that no form can show, the agent adds a page that the person opens from the card.

Loom itself can ask too. An example is the question what happens when a [Claude account](software-factory.md#several-claude-accounts) is near its limit.

## Blocked by you, and Waits for you

Every request is of one of two sorts. The agent says which.

| Sort | What it means |
| --- | --- |
| **Blocked by you** | The agent stands still until the person answers |
| **Waits for you** | The agent goes on for now. The request says before what it is needed, such as "Needed before Verify" |

- **Meanwhile the agent does not guess.** It works on what does not hang on the answer.
- **The second sort turns into the first by itself,** when nothing is left that the agent can do without the answer.
- **A gate of an automation is always "Blocked by you",** because its run waits there.

## The Inbox

![The Inbox, with the threads on the left and the requests of the opened one on the right](../mocks/inbox/pictures/inbox.png)

The [mock](../mocks/inbox/) shows the Inbox with each kind of request. It has two modes.

- **"Needs you"** holds every request that is open, from all Projects and automations. It carries the number of those that the person can answer now, which is also beside the word "Inbox" in the navigation.
- **"For you"** holds what the person may want to see: [news and notes](#news-and-notes), and threads that stand still for a reason that the person cannot change, such as an agent, something outside, or a fresh start after a crash. It has no number. When the cause is an error, Loom asks the person what to do, and that request stands in "Needs you" and counts.

![The mode "For you", with news, notes, and a thread that stands still](../mocks/inbox/pictures/for-you.png)

In both, the threads stand on the left and the opened one on the right. A run of an automation stands there like a thread. Threads that are blocked come first. On a phone the list fills the screen, and a press opens one thread.

**Only "Blocked by you" reaches the person when Loom is not open,** as a notification. A request that "Waits for you" sends one only when it turns into "Blocked by you".

A thread has the same list for itself, under the same name "Needs you".

## A card

A request is drawn as a card. All cards are built alike.

- **At the top** stands whether the agent stands still or goes on, and since when. A card that asks for a [permission](#what-gives-the-agent-a-permission) says so above that, in a colour that nothing else has.
- **Then the question, and what one needs to know to answer it:** what is so today, and why it matters. The person has not seen the plan or the reports of the agent. So this is in plain words, and names things and never an id. Pictures stand here too, above the choices, so that the person sees them first.
- **Then the choices.** Each says what it leads to. Where the person picks one, each choice has a letter: A, B, C. So one can name it in a note. Where the person can pick several, each has a box to tick instead. Pictures stand beside each other, and the person can open them in large. The pros and cons of each choice stay folded until the person opens them.
- **A recommendation is optional.** An agent can ask without one, for example when it is about the taste of the person. With one, the choice is marked, or several are, and the reason is folded too. Then "Accept recommendation" stands at the lower right as a quick answer. It picks what is recommended and sends this one card at once, with the note.
- **At the lower end one field for words.** With a pick, the words are a note. Without a pick, they are an answer in the person's own words.
- **Beside it "Ask back".** It sends the words as a question to the agent. What was picked on the card and not sent is taken back, because a person who asks has not decided yet. The card then waits for the agent and is not counted, and the person can still answer it. The explanation is added to the card above the choices. Then the card is counted again, and one that is "Blocked by you" sends a notification again.
- **And "Skip".** The agent works out the rest by itself, and a note can go along.

### What gives the agent a permission

Four kinds give the agent something that it may not do by itself: a leave, a review, a merge and a command. Their card has a frame and a band of their own, with the words "Asks for your permission", or "Asks for your approval" on a review. So nobody takes one for a plain question.

![A card that asks for a permission, with its own frame and band, and below it a plain request](../mocks/inbox/pictures/permission.png)

**Words alone are never a yes, and a skip is never a yes.** These four need the press that says so. With only words, their card stays open: the words can go to the agent as a question back, and not as an answer. They never carry a recommendation, because an agent would recommend a yes to what it wants to do itself. When the person skips such a card, the agent does not have the leave, the approval or the merge, and the command does not run. It looks for a way without it, or asks again with something new.

### When an automation asks

Behind a request of a thread stands an agent. A run that waits at a gate has none, and it goes on only with an answer that its workflow names. So its card differs in four points:

- **The workflow says what a skip means,** such as "no order this week". The card shows these words beside "Skip". It can never mean a yes. When the workflow names nothing, the card has no "Skip".
- **"Ask back" starts a fresh agent.** It reads what the run did and explains. It changes nothing in the run.
- **Words are a note, and never the answer.** The person picks one of the answers of the workflow.
- **A missing part does not hold the card back.** Nobody is there to add it, and the run would wait without anybody knowing. So the card comes and says what is missing.

## What becomes of an answer

**Answers are sent together.** The person picks first, and one press sends all answers of all threads. Until then each can be changed, and the person sees the same picks on every device. Five things do not wait for that press. "Ask back" and "Skip" go out at once, because with them the person is done with the card for now. "Accept recommendation" does too, because it is there to be quick. A secret is saved at once, because its value would else be kept as a draft. And "Merge it" acts at once, because a merge has a press of its own. For reviews the person can set the same, as [the Software Factory](software-factory.md#reviews) says.

**What is sent is never changed.** A person who changes their mind answers the same card again. The old answer holds until the new one is sent. Then the new one replaces it, both stay readable, and the agent hears of it. With each answer the record keeps who gave it and when. A skip can be changed in the same way, and so can "Not yet" on a merge. What the agent has to do again is its work to find out. Four things are not answered again, because what follows from the answer has happened: a merge that is done, a command that has run, a secret that is saved, and a gate that is closed.

**A merge holds for the version on the card.** When the agent changes its work after that, "Merge it" merges nothing. The card says so, and the agent asks again with the new version. So nothing goes out that the person was not shown.

**Between two devices, the first answer counts.** The same card can be open on the computer and on the phone. When one has sent its answer, the other shows that answer. An answer that the other one sends without having seen it does not count as a change of mind: the card shows both, and the person can then replace the first, as far as it can still be replaced.

**An agent can take a request back or replace it,** and gives a reason. It then leaves the Inbox, and the thread keeps it with the reason.

**The answer goes to the thread, or to the run, and not to the agent.** An agent can end while its question is open. The fresh agent that takes over sees the question as open, and gets the answer.

## One question, from the agent to the answer and back

An agent works on a booking system for a laundry room. Two tenants press "Book" for the same hour. The agent wants to know what the second one sees.

```mermaid
sequenceDiagram
    participant A as Agent
    participant M as Messages
    participant P as Person
    A->>M: a request, "Blocked by you"
    M->>A: refused: it does not say what the first choice leads to
    A->>M: the request again, with that part
    M->>P: a notification, and a card in "Needs you"
    P->>M: asks back: who is the second tenant?
    M->>A: the question of the person
    A->>M: the one who presses a moment later
    M->>P: the explanation, added to the card
    P->>M: picks "The next free hour", adds a note, and sends
    M->>A: the pick and the note
    Note over A,P: An hour later
    P->>M: answers the same card again: "Only that the hour is taken"
    M->>A: the new answer, and which one it replaces
```

## What a request must have

Messages checks each request before the person sees it. When a part is missing, the request goes back to the agent, which hears what is missing. Only the request of a gate comes all the same, as [above](#when-an-automation-asks).

A request belongs to a thread or to a run. One that Loom itself asks can belong to something else, such as a Claude account.

- **Every request** has its kind, its sort, what it belongs to, a title, what is so today, and why it matters.
- **One that waits** also says before what it is needed.
- **Every choice** says what it leads to, and a recommendation has a reason. A request without a recommendation lacks nothing.
- **Each kind has parts of its own:** a review its revision, a merge its repo, the exact version and the checks of this version, work by hand its steps, a command its exact words and the places where it can run, a secret its name and what it is for, and a leave the exact act.

**Messages sees that a part is there, and not whether it is any good.** A part that is there and says nothing reaches the person. For that there is "Ask back".

Messages sets no limit on how much an agent asks. Who owns a Project or an automation says in its rules what an agent asks about and what it decides.

## Leave

A leave lasts for one of three lengths:

- **Once.** The agent asks again the next time.
- **For this thread,** or for this run.
- **Always in this Project.** It then stands in the settings of the Project, where the person sees it and can take it back.

The leave covers the act that stands on the card, and nothing that is like it. It is kept as a [grant](identity-and-the-gateway.md#leave-during-a-run), and the gateway checks it. So no model judges whether the words of a person covered an act.

## Secrets

The value of a secret goes from the field straight into the store of secrets. It is in no message, no draft and no record. A value that was typed and not saved is gone when the person leaves the card or skips it. The record says that a secret with this name was given, by whom and when. How secrets are stored and how an agent uses one that it never sees is a [subject of its own](../deep-dives.md#5-secrets).

## News and notes

Both stand in "For you". Neither waits for the person.

- **News** tells what happened and asks for nothing, such as "The calendar is ready". It has a title, a text and perhaps pictures. What the person has not opened yet has a mark.
- **A note** is a small improvement that came up on the way and was not made. The person can choose: fix it now, later in this thread, or keep it as debt. The choice holds at once, because no answer hangs on it. [The Software Factory](software-factory.md#notes-on-the-way) says where notes come from. A note that is still open when its thread ends becomes debt by itself.

## Its place in Loom

```mermaid
flowchart LR
    F["Software Factory<br/>agents in threads"] --> M["Messages<br/>checks, keeps,<br/>hands back"]
    E["Engine<br/>gates of runs"] <--> P["Integration Platform"]
    P --> M
    M <--> I["Inbox<br/>Needs you, For you"]
    M -->|"only Blocked by you"| N["Notification"]
    M -.->|"points to"| A["Artifacts"]
    I -->|"the value of a secret"| S["Store of secrets"]
```

**Messages is a part of its own,** beside the engine and the products. Both products send into it, and neither should hang on the other. It knows nothing of boards, phases or workflows, and nothing in it depends on which product sends. So it stays as it is when the two become one.

**A message is no artifact.** A question is open, then answered, and perhaps answered anew. An [artifact](artifacts.md) never changes. So messages, answers and decisions stand in a record, in the order in which they happened, and nothing in it is overwritten. What a message shows, such as a picture, a plan or a page, is an artifact. The message points to one revision of it.

Each thing is kept in one place, and that place is right when another one shows something else.

| Thing | Where it is kept |
| --- | --- |
| A request, its answers, news and notes | The record of Messages |
| A gate of a run, and the answer that it got | The engine. The Integration Platform makes a request of it and passes the answer on. When the gate closes in another way, the request closes too |
| What a message shows | The artifact, at the revision that the message names |
| The value of a secret | The store of secrets |
| A leave | The grant that the gateway checks. The answer in the record says where it came from |
| The status of a thread | The Software Factory, which works it out from the open requests and from what its agents do |
| What was picked and not sent | Messages, for this person, until it is sent |

**What an agent of Loom can do** is ask, explain, replace a request, take one back, tell news, and leave a note. It cannot answer a request, and it cannot mark something as read. A program outside Loom can answer a gate when a person gave it that right, as [the way in](identity-and-the-gateway.md#the-way-in) says. The request then closes. What a person skipped or asked back reaches it as exactly that, and never as an empty answer.

**No agent says who it is.** The product that runs the agent tells Messages which thread or run is asking. An agent of the Software Factory reads the messages of its own Project and of no other.

## When a part fails

| What fails | What happens |
| --- | --- |
| Messages | No agent can ask. A request counts as asked only when the record has it. Until then the agent is told that it was not sent, and tries again. An agent that is blocked stands still |
| The connection of the person | The answer stays on the screen, marked as not sent |
| The notification | The request is in the Inbox all the same |
| The engine | An answer to a gate waits in Messages, and is marked as not handed over yet |
| The store of secrets | The card says that nothing was saved, and the request stays open |
| The connected computer | The card says so. The person can run the command by hand |

## Open questions

- **How the computer of a person is connected,** so that it can run a command. This is a [deep dive](../deep-dives.md#56-the-computer-of-a-person).
- **How a notification reaches the person:** on the phone, on the computer, or through another service.
- **Several people.** Who gets a request when more than one person works on a Project, and what the others see of it.
- **"Always" for an automation.** A leave can hold for a whole Project. Whether it can hold for one automation is not decided.
- **Where Messages runs,** when a person uses only one of the two products, and on one computer.
- **How long news stays** in "For you".
- **Who notices that an agent can do nothing more,** so that "Waits for you" turns into "Blocked by you": the agent, or Loom?
- **A change of mind that comes too late.** What is done is not answered again, such as a merge or a gate that is closed. Does the card then offer something else, such as a new run, or work that takes the merge back?
- **A secret that lands in a note or in what a command printed.** The record overwrites nothing. How is such a value taken out of it, and out of the backup?
- **A thread that is dropped** while requests are open. What becomes of them?
- **How to notice empty words.** A second agent that does not know the work could read each question first. It costs more and takes longer, and it can be added without changing anything else.
