# The Map

This document says how Loom knows what is there now: the infrastructure of a world, the software on it, and how the parts hang together. The Map collects this from the outside systems, and shows each fact with its source and its age. It is one of the two parts of [Awareness](awareness.md). The other part is the Handbook, which holds what only a person can say.

The words are in the [glossary](../GLOSSARY.md). What a trial taught, and the sources behind the choices, are in the research note [the Map](../research/the-map.md). A [mock](../mocks/pane-map/) shows the Map in the Pane, with the same examples. All examples here are invented. Nothing of this is built.

## In short

- **Only collectors bring facts into the Map.** Nobody types one in. What a person has to say about a thing stands in the Handbook. A person can do one thing here: end a [doubt](#when-the-map-doubts).
- **Every fact says from where it is and when it was last seen.** The Map shows the age, and gives no rule for what a reader does with it.
- **An answer says what could not be seen.** "There is none" and "I could not look" are never the same answer.
- **The Map is asked in Cypher, for reading only,** by agents and by people, and both get the same answer.
- **The past is kept.** One can ask how something was, and what changed.
- **The owner of a world decides** what is collected, what is shown, how often the Map looks and how long the past is kept. The design sets no limit of its own.

```mermaid
flowchart LR
    O["Outside systems"] -->|"reads only"| G["Gateway"]
    G --> C["Collectors<br/>one for each kind of system"]
    C --> S[("Map<br/>one database for each world:<br/>things, links, their past")]
    S --> Q["Questions in Cypher,<br/>and helpers"]
    H["Handbook<br/>short names, texts"] --> Q
    Q --> A["Agents,<br/>and people in the Pane"]
    S -->|"through the gateway"| K["Copy outside:<br/>text, and the database"]
    A -.->|"look now"| C
```

## What the Map holds

**Things and links.** A thing is anything that an outside system can be asked about: a server, a cluster, an app, a volume, a load balancer, a repo, a certificate. A link says how two things hang together, such as "runs on" or "sends to". Things and links have fields, such as the version of an app or the limit of a load balancer.

**Every kind is declared.** Each thing has a kind, such as `App`. Each collector declares the kinds, the links and the fields that it gives. A name that nobody declared does not exist in the Map, and a question that uses one is refused. The one field that comes from elsewhere is the [short name](#what-a-thing-is-called).

**The world is a thing too,** so that a text of the Handbook can be about the whole of it.

### What a thing is called

Everything has the name of its place: its kind, where it is, and what it is called there. "The app `forge` in the cluster `north`" is such a name. It is never wrong and nobody has to give it. It ends when the thing is made anew somewhere else.

What matters to a person gets a **short name** as well, such as `forge`. A short name stands in the Handbook, with a query that finds the thing.

- **The query must find exactly one thing,** unless the short name says that it joins several. When it finds none, or more than it should, the Map says so. While something moves, both places can fit for a while. Then a question with this name finds both, with the notice that there are two.
- **A short name can join entries on purpose.** One machine can stand in the Map twice, because two systems show it and neither says that it is the same. A person who knows that can write a short name for both.
- **A thing can have several short names.** People call it what they call it.
- **After a move the short name goes on.** Its query still fits, or a person changes it. The Map keeps which thing the name found at which time, so the past of both places is then the past of the forge.
- **Loom never guesses.** A new thing that looks like one that is gone is a new thing, until a person says otherwise.

In a question, the thing that a short name finds has the field `called`. No collector gives that field: the Map takes it from the Handbook.

### How things are joined

Two things from two systems are linked for one of two reasons:

1. **One system holds the id of the thing in the other.** A cluster knows which volume of the cloud it uses.
2. **Both point at the same address in the same network.** An address is a thing of its own, and so is a name in DNS. The name points at the address, and a load balancer has it. That is where the two meet.

**An address counts together with the network in which it is unique.** The same private address can be in use at every site. Sites that share one network share its addresses.

**Things are never joined because their names are alike.** Two apps with one name in two clusters are two apps.

A link can lead to something that no collector shows: a name that points at an address which nobody has. The Map keeps this loose end and shows it. It is often the only sign that a system left something out.

## How the Map is filled

### Collectors

A **collector** knows one kind of outside system, and turns what the system shows into things and links.

| A collector declares | Why |
| --- | --- |
| The kind of system that it reads | So that it can be given a connection, or several, such as one for each cluster |
| The kinds, links and fields that it gives | So that a question can be checked before it is asked |
| The kinds that it knows of and does not read | So that a hole is known as a hole |
| For each kind of link, and for each of its two directions, whether an [area](#areas) goes on across it | So that an area ends somewhere |

- **A collector takes chosen fields only.** It never stores all that a system gives, because passwords can stand anywhere in it. That a secret exists can be a fact in the Map. Its value never is.
- **A collector is not a connector.** The [connector](identity-and-the-gateway.md#connectors-and-connections) stands at the gateway and says which act a call is. The collector makes the calls, and understands the replies.
- **A workflow can write a collector,** and a person approves it before it is used, as with a [live data source](artifacts.md).
- **It runs in the same way** as the check of a trigger and the fetch of a live data source: code that holds no credential and has one way out, the gateway.

### A look

A **look** is one time that a collector reads its system. It reads one listing after another, such as "all apps of the cluster `north`". For each listing it says:

- when it was read, and from which place in the network,
- which version of the collector read it,
- and whether the listing was **complete**, **cut short**, **refused** or **not answered**. When a system does not tell whether more follows, the collector says that it cannot know.

A collector never calls a listing complete when a part of it failed. The next look repairs what an earlier one missed.

- **By itself, the Map looks at everything every few minutes.** The owner can set another time for each system. What came and went between two looks is not known.
- **Before the first look** at a new system, everything in it counts as "could not look", so an empty answer is not taken for "there is none".
- **When asked, it looks now.** An agent that needs to be sure asks for a look at one thing or one area. The new facts are there for everybody. Several who ask for the same at the same time get the one look.
- **A system that reports its own changes can make the Map faster.** The full look stays, because such reports get lost.

### The way through the gateway

Every read goes through the [gateway](identity-and-the-gateway.md), like every other call that leaves Loom.

- **The collector is the actor.** It works for the person who set it up. A look that somebody asked for also names who asked.
- **Its grant holds acts of reading only,** set when the collector is given a connection, and approved by a person. The gateway refuses every other act.
- **It holds no credential,** and nothing in the Map holds one. A few systems want each call signed with a secret by the caller itself. A collector gets no such secret. It can read them only when the gateway itself can sign the call, and that is [still open](identity-and-the-gateway.md#what-this-design-does-not-solve).
- **The replies are not kept.** For a step of a run, the gateway keeps each reply as a [capture](artifacts.md). For a collector it records the call, and the Map keeps the chosen fields. Else every password in a reply would be kept after all.

### A new kind of system

A new kind of outside system needs a collector, and a connection with a connector. Nothing else changes: no part of the Map, of the questions, of the answers or of the Pane.

**An example from outside infrastructure.** A company wants its customers in the Map, to see who is hit when a server fails.

- The new collector reads the system in which the sales people keep their customers. It declares the kinds `Customer` and `Contract`, the link `HAS_SHOP_AT`, and the fields `name` and `since`. It also declares that it knows of contact persons and does not read them.
- A customer has a shop at `shop.example.com`. That is a name in DNS, and such a name is a thing in the Map already. So the link lands on it, and the customer hangs together with the app and the server behind that name.
- A person asks which customers a server serves. Nobody wrote a line of code for that question:

```cypher
MATCH (c:Customer)-[:HAS_SHOP_AT]->(:Name)
      <-[:SERVES]-(:App)-[:RUNS_ON]->(:Server {name: 'server-3'})
RETURN c
```

## How the Map knows that it is right

### What it says about a thing

| The Map says | When |
| --- | --- |
| **There,** with the time | The last look showed it |
| **Could not look,** since when | The last look at its listing failed or was cut short, or there was none yet. The last known state, when there is one, stands there and grows old |
| **Doubted,** since when | The look seemed complete and did not show it, and the Map has a reason not to believe that |
| **Gone,** since when | A complete look did not show it, and there is no reason for doubt, or a person ended the doubt |

Only "gone" says that the thing is no longer there. It can still be wrong, most of all when a system leaves out a few things and does not say so. That looks the same as a few things that went.

### What it says about a field

| The Map says | When |
| --- | --- |
| A value | The system gave it |
| **Empty** | The system says that there is none |
| **Not reported** | The system said nothing about it |
| **Not read** | The collector knows of the field and does not read it |

So "this load balancer has no limit" is said only when the system says it.

Where a system tells how old its own knowledge is, both times are shown: when the Map saw the fact, and when the system did. A system can still list a machine that was sold long ago.

### When the Map doubts

- **A system suddenly shows much less than before.** A login that lost a right looks just like that. The things stay, marked as doubted. The mark ends when a later look shows them again, or when a person says that they are gone. They say it in the Pane, and the Map keeps who said so, and when. It can be taken back, and a later look that shows the things again takes it back by itself. How much is "much less" is set by the owner.
- **A system does not tell whether its list was complete.** What is missing then is doubted, and not gone.

**When two systems contradict each other, both stand in the answer,** each with its source and its age. The Map picks no winner, because each system is sure of itself.

### In which ways a look can be wrong

The [trial](../research/the-map.md#how-a-look-can-be-wrong) met most of these ways. The others were added by thinking about it.

| What goes wrong | How it is noticed |
| --- | --- |
| The login may not read a listing | The system refuses. The answer says "could not look" |
| Only the first page was read | The system says that more follows, and the listing counts as cut short |
| The system leaves out much and does not say so, all at once | The Map doubts, because much less is shown than before |
| The system leaves out a few things and does not say so, all at once | It is less than what the owner calls "much less", so the Map says "gone", and that is wrong. A loose end shows when another system still points at one of them. **Otherwise it is not noticed** |
| The system leaves something out and does not say so, from the beginning | Only when another system points at it: then there is a loose end. **Otherwise it is not noticed** |
| There is a kind of thing that the collector does not know | When a system can list its kinds, the collector asks for them, and those that nobody reads are listed. **Otherwise it is not noticed** |
| The system's own knowledge is old | Its own time stands beside that of the Map, when it gives one. **Otherwise it is not noticed** |
| Two systems differ | Both are shown |
| The look came from a place that cannot reach the thing | The place stands in the answer. The Map says "no answer from here", and never "it is dead" |
| A new version of a collector reads more, or reads differently | The look names the version. What changed for that reason is shown as a change of the collector, and not of the world |
| A collector understands a reply wrongly | **It is not noticed,** unless a second system knows the same fact. A person who sees it gives feedback on the collector |

### What the Map doubts

A list in the Pane shows all of this in one place: what is doubted, loose ends, systems that contradict each other, kinds that nobody reads, listings that could not be read, and short names that find nothing or too much. It also says when no place for the [copy](#when-everything-is-down) is named, and when the last copy failed. A person opens it when they like. The Map sends no message for each new line. Whether a line can start an automation, which then tells somebody, is an open question of the [triggers](automation.md#open-questions).

## How the Map is asked

### A question

A question has three parts.

1. **The world.** The one who asks picks it, out of those that they may ask about. The grant of a step names one. It is never a part of the query, so no query can reach another world.
2. **The time:** now, an earlier time, or all that lies between two times. It stands beside the query, so the same query asks about today and about last Tuesday.
3. **A query in Cypher,** or a helper with its blanks filled in.

```cypher
MATCH way = (p:Address {public: true})<-[:HAS]-()-[:SENDS_TO*]->(a:App {called: 'forge'})
OPTIONAL MATCH (a)-[:SERVES]->(n:Name)-[:POINTS_AT]->(p)
RETURN n, way
```

**A question is refused** when it would change something, or when it names a kind, a link or a field that is not declared. The refusal names what is near: "There is no kind `Loadbalancers`. Did you mean `LoadBalancer`?" So a slip in a name is an error, and never an empty answer that looks like "there is none". The helper "what can be asked" lists all the names. When a question names a kind that a collector knows of and does not read, the refusal says that. A field like that is no reason to refuse: the answer says "not read".

The Map can catch a wrong name. It cannot catch a wrong thought. The query above asks how the forge is reached from the internet, and it begins at the public addresses. Begun at the names in DNS it would look just as good. But an app that is open to the internet and has no name would then be missing, and the answer would be "there is none". That is why the usual questions come as helpers.

The query also follows every link that says who passes a call on to whom. A load balancer does that, and so does a server, when an app listens at the address of the server itself. So a server has the link `SENDS_TO` to such an app, beside the link that says what runs on it. When a system shows that an app runs on a server with a public address, and does not say whether it listens there, the way is not known. The third part of the answer then names that server and that app, with the helper and without it.

### Helpers

A **helper** is a question with a name and with blanks. It shows the query behind it, so that the reader can change it and ask again.

| Helper | It answers |
| --- | --- |
| The way | How does one get from here to there? From the internet, it begins at every public address, and shows the names that lead there |
| What hangs on it | What belongs to this thing, and what needs it? |
| What changed | What is new, gone or different between two times, in the world or in an area? |
| What is doubted | What does the Map not trust, in the world or in an area? |
| What can be asked | Which kinds, links and fields are declared in this world, which of them nobody reads, and which short names there are? |
| Look now | It makes the collectors look, and shows the new facts |

The last two have no query behind them.

"What changed" takes one query, and follows its answer from the first time to the second, through every look between them. So it also shows what came and went again. It puts together what hangs together, because one act of a person is often ten changes in the Map. It says what changed and between which two looks. It does not know who did it, or why.

### An answer

An answer has four parts.

| Part | What it holds |
| --- | --- |
| **1. What was found** | The things and the links |
| **2. Source and age** | For each fact: the system that gave it, when it was last seen, and from which place in the network was looked |
| **3. What is missing or doubted** | Every listing that the question touches and that could not be read, with the time since when. Everything in it that is doubted. Every loose end that it meets, and every short name in it that finds nothing or too much. Every place where a link that the question follows can be missing, because the system does not say whether it is there. Every field that the question asks for and that was not reported or not read, when something is left out because of it, and how many things and links that are |
| **4. The texts of the Handbook** | Each one beside the thing or the group of things that it is about. Those about the whole world stand apart. The rules that the Handbook [cannot place](handbook.md#texts-that-cannot-be-placed), with their number and titles, and where it does not know whether a text fits. When the Handbook cannot give its texts, it says so |

**An empty first part means "there is none" only when the third part is empty too.** Otherwise it means "none was seen". What the Handbook cannot place does not count here, because it says nothing about what is there. A question touches a listing when something that it asks for could stand in it. Also "there is none" is only as good as the looks: [some holes](#in-which-ways-a-look-can-be-wrong) are not noticed.

Loom does not compare the texts with the facts. They stand beside each other, and the reader draws the conclusion.

People and agents ask in the same way and get the same four parts. The Pane draws them, and an agent reads them as text. When a step of a run asks the Map, its question goes through the gateway like any other, and the answer is kept as a [capture](artifacts.md) with the run. So a run can be replayed against what it saw, also after the Map has changed.

### Areas

An **area** is the part of a world that some work is about. An agent gets the area of its work at the start, and can ask for everything else in the world. An area is a place to begin, and no wall.

- **By itself, an area is what hangs on a short name.** The Map follows the links from there. For each kind of link, its collector has declared whether the area goes on, ends with the next thing, or stops before it.
- **The owner can write a query for an area instead,** where that takes in too much or too little, or where there is no one thing to begin with, as in "all print servers". The query stands in the Handbook beside the short names.

| From the forge | Its area |
| --- | --- |
| its volume, and the backup of it | goes on |
| its public name, because the cluster says for which name it sends to the forge, and the address behind that name | goes on |
| the cluster that it is in, and the server that it runs on | ends with them. Not everything else there belongs to the forge |
| the load balancer that it shares with other apps | ends with the load balancer |

The direction counts. From the forge to its public name and on to the address the area goes on. Back from the address it does not, or every other app behind the same address would belong to the forge.

So the links decide where an area ends, and not a number of steps. On one server everything hangs together after a few steps.

## The past

Each state of a thing and of a link is kept with the time from when to when it was seen like that. A look that finds nothing new adds nothing but its own time.

- **A question about an earlier time** gets the answer that the Map would have given then, with what could not be seen then. The texts beside it are [those that count now](handbook.md#how-a-text-is-read).
- **A change lies between two looks,** and the Map gives both times: "between 14:05 and 14:10".
- **Nothing is deleted unless the owner sets a time.** Then the states that ended before that time go. What is there now always stays.
- **What is no longer collected keeps its past.** From then on the field says "not read".

## Whose decision it is

| The owner of a world sets | When nothing is set |
| --- | --- |
| Which systems, kinds and fields are collected | What each collector offers |
| How often the Map looks | Everything, every few minutes |
| What is collected about people, and what of it is shown | That their devices exist and what they may reach, and not when they were there. So a list of what is connected right now gives only the devices with a fixed address, and no past of being there or away |
| How long the past is kept | Without end |
| When less is "much less" | A value that is chosen when the Map is built |
| Who may ask, who may ask for a look, and who may end a doubt | Everyone who works in the world |
| Where the copies lie, and how often they are made | A person has to name a place |

The Map can collect everything that a system shows, also about people. When were they at home, and when did their phone last connect? Such facts, with a past, are a record of a life. The Map does not forbid them. It leaves them out until the owner of the world asks for them.

**Worlds are closed to each other.** Each has a database of its own. A mistake in a query cannot cross it, and a customer who leaves can be removed whole.

## Where it is kept

- **PostgreSQL holds the Map,** and SQLite does the same for one person. Things, links and their past are ordinary rows, and Cypher is translated for them. Libraries for that exist, and [none of them was tried](#open-questions).
- **The language is promised, and the database is not.** Nobody who asks can tell which one is below.
- **A way that takes too long** is first asked in many small steps. Where that is not enough, a graph database can stand beside it, as a copy that can be made again at any time.

| | One person | A company with teams |
| --- | --- | --- |
| Database | SQLite, one file for each world | PostgreSQL, a database for each world |
| Worlds | One or a few | One for each customer or part of the company. Who may ask is set for each |
| Collectors | In the same program | Several at a time, so that a slow system holds up no other |
| Who asks | Whoever runs the command | A person who signed in, or an agent with a grant for that world |
| The copy | On another computer of the person | Where the owner of each world wants it |

What each person inside one world may see is not designed. There is room for it at the question, where the world is already taken from the grant.

## When everything is down

The worst hour is when the infrastructure is down, and Loom with it. So the Map writes a **copy** to a place outside, in two forms. The copy leaves through the gateway like every other call, with a grant for that one place.

- **Text.** Files that open on a phone with nothing installed, in the order of the short names, with one part for all the rest. The texts of the Handbook stand beside what they are about, and those about the whole world come first. A procedure says there when it last worked.
- **The database.** It is one file, also when PostgreSQL holds the Map, so nothing else has to run. The `loom` command answers questions from it, in Cypher and with the helpers, also about the past. The texts, the short names and the notes of use of the Handbook are in it.

Each copy says when it was made. It holds no password and no key, but it is a plan of the whole world. It is as sensitive as the Map itself, and the owner chooses its place with that in mind.

| What fails | What is left |
| --- | --- |
| One outside system, or its collector | Its facts grow old, and the answer says so. Everything else goes on |
| The gateway | All facts grow old, and say so. People in the Pane still get answers. A step or an agent whose question passes through it does not |
| The Handbook | Answers without texts, and each one says so. Short names still work with the last queries that were read |
| The Map | The copy. An agent can also read an outside system itself, through the gateway, when it has a grant |
| All of Loom | The copy |

## Three questions, walked through

The world `example` belongs to a small company. It has two clusters, `north` and `south`, an account at a cloud, and three sites: `office`, `store` and `lab`. It is Monday, 09:30.

### How is the forge reached from the internet?

An agent will move the forge to another cluster. It takes the helper "the way", from the internet to `forge`. The helper shows the query that stands [above](#a-question), and the answer is this:

| What was found | Source | Last seen |
| --- | --- | --- |
| Name `git.example.org` | DNS | 09:28 |
| Address `203.0.113.20`, public | DNS and the cloud, both | 09:28 |
| Load balancer `front`, open on port 443. Limit on calls: empty | The cloud | 09:28 |
| Entrance `web` of the cluster `north`, which lets calls from outside in to its apps | The cluster `north` | 09:29 |
| App `forge`, version 14.2 | The cluster `north` | 09:29 |

Every look was made from the cluster `north`.

**Missing or doubted:** the site `lab` could not be looked at since Friday, 18:05. A way that leads through it would not show here.

**From the Handbook:** beside the load balancer, "What is open to the internet must limit its calls." Beside the forge, "Only the web page may be public", with a reason to open, and a trap: "The first call after a restart takes a minute. Seen on version 14.1." And one rule cannot be placed: "A volume with data of customers must be encrypted."

**How it came together:** DNS holds the first two, and the cloud the second and the third. The cluster holds the last two, and the id of the third. DNS and the cloud meet at the address. The load balancer of the cloud and the entrance of the cluster are joined because the cluster holds the id of the load balancer. No name was compared.

The agent sees a rule and a fact that do not fit together. Loom does not say so. Then it changes the query, and asks for all that is open on `front`:

```cypher
MATCH (b:LoadBalancer {name: 'front'})-[:SENDS_TO*]->(a:App)
RETURN b.open_ports, a
```

### Where does each site print?

A person wants to take an old print server away, and asks which one each site uses, and which of them answer. The network system of each site knows where its devices print, and a collector for print servers asks each one whether it answers. How it reaches them is one of the [open questions](#open-questions). No helper fits, so the person writes the query:

```cypher
MATCH (s:Site)-[:PRINTS_AT]->(a:Address)
OPTIONAL MATCH (a)<-[:HAS]-(p:PrintServer)
RETURN s.name, a.name, p.name, p.answers
```

| Site | Address | Print server | Does it answer? |
| --- | --- | --- | --- |
| `office` | `192.0.2.10`, seen 09:27 | `print-1` | Yes, asked from the cluster `north`, 09:28 |
| `store` | `192.0.2.40`, seen 09:27 | None is known | Not known |
| `lab` | `192.0.2.20`, seen on Friday at 18:02 | `print-2` | No answer, asked from the cluster `north`, 09:28 |

**Missing or doubted:**

- The site `lab` could not be looked at since Friday, 18:05. Nothing reaches it from the place of the collector.
- A loose end: the site `store` prints at `192.0.2.40`, and no system shows who has this address.

So the question is answered for one site of three, and the answer says so. The Map does not say that `print-2` is dead. It says from where it asked. Somebody who believed it dead and took it away might stop the lab. To close the hole, the owner gives the collector a second place to look from, inside the lab.

The second line of the query begins with `OPTIONAL`. Without that word the site `store` would not be in the table at all. The loose end would still stand in the third part of the answer, because the question follows the link that leads nowhere.

### What changed since Friday?

The person asks for the helper "what changed", between Friday 18:00 and now, in the whole world.

| What changed | Between |
| --- | --- |
| The volume of the forge, `forge-data`, grew from 200 to 300 GB | Saturday, 11:00 and 11:05 |
| The server `build-7` was there in one look, and then gone again | It came on Sunday between 03:10 and 03:15, and went between 03:15 and 03:20 |
| The app `survey` in the cluster `south` is gone. With it went its volume, its name in DNS and three more things | Sunday, 16:40 and 16:45 |

**Missing or doubted:**

- The site `lab` could not be looked at for most of this time. What changed there is not known.
- Six storage buckets are doubted since Monday, 08:00. The cloud showed 14 before, and 8 since then.
- The loose end of the site `store` is still there.

The six buckets are not in the list of what changed, because the Map does not believe yet that they are gone. A login that lost a right would look the same.

Six things that went are one line, because they hang together. The Map knows that the volume grew. It does not know who made it larger, or why. When a text of the Handbook gives the reason, it stands beside the line.

The server `build-7` was not there on Friday, and it is not there now. Two answers, one from each end, would be the same, so the helper reads every look between them. The server also shows the limit of looking at intervals: had it lived for two minutes, it could have left no trace.

## Not in this design

- **Writing to infrastructure.** The Map only reads. Who may change something, and with whose leave, is a design of its own.
- **Metrics and logs.** The Map says that a thing exists, how it is set and what it hangs on. How busy it is stays with the monitoring, and a field can point there.
- **What an agent should do** with an old or a doubted fact.

## Open questions

- **The translation of Cypher.** Does a library carry the questions of the Map in PostgreSQL and in SQLite, and does it refuse a name that is not declared? The queries here were tried in another database that speaks Cypher.
- **The past in Cypher.** Can the translation be given only the rows that were true at the chosen time? Nobody was found who does it, and it was not tried. If it does not work, the past is asked through helpers only.
- **The edge of doubt.** Is one number for each system enough to tell "much less" from an ordinary clean-up? What is lost below the edge is called "gone".
- **Things that live for a minute.** A cluster makes and ends many of them. Should their past be cleaned sooner than that of others?
- **Systems that are asked in other ways.** The gateway passes on web calls. A print server, or a switch, may be asked differently. How does a collector reach it?
- **Several places to look from.** What runs at a site that Loom does not reach, and how does it get its way through the gateway?
- **A kind that two collectors give.** Two kinds of clouds both have load balancers. Who keeps the fields of such a kind in common?
