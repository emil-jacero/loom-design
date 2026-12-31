# The Map: storage, collecting, correctness and language

This is a research note, not a design. It says what a trial taught, and which sources stand behind the choices in the design of [the Map](../docs/map.md).

> How can Loom hold one picture of what is there now, in the infrastructure and in the software on it, so that an agent and a person can trust an answer?

## The short answer

- **One picture can be made.** The trial put the listings of many outside systems into one map in seconds, and joined them without guessing.
- **It joins on ids, never on names.** One system often keeps the id of a thing in another. A name says little: different apps carry the same name in different clusters.
- **The danger is an answer that is wrong and looks complete.** A listing can be cut off, refused, or silent about what it leaves out. So an answer has to carry what could not be seen.
- **A full look at intervals is the base.** Every source that was read warns that events alone get lost.
- **An ordinary database is enough.** The picture is a graph, and it needs no graph database. A company runs the same kind of graph on PostgreSQL, with queries in Cypher.
- **Cypher fits as the language, for reading only.** What no language gives has to stand around the query: the world, the time, and what was not seen.

## How the note was made

- **Tried** means that it was run in the trial.
- **Opened** means that the page was opened and the passage was read, on 2026-12-31.
- **Read about** means that only other people's words about it were seen. Nothing in the design rests on such a point alone.

## The trial

The trial read a real infrastructure that serves one person: some Kubernetes clusters, an account at a cloud, a private network, the networks of several sites, and DNS. It used logins that can only look. It changed nothing, and its programs and its data are not published. This part says what it taught, in general words.

### What worked

- **Reading everything is cheap.** A look at under two thousand things in about a hundred listings took some seconds. So looking at everything every few minutes is no burden at this size.
- **Keeping the past is cheap.** Most looks find little that is new. When only changes are kept, a week needs a small part of the space of whole copies.
- **The questions were answered.** Three questions were asked: how is an app reached from the internet, which DNS servers answer at which site, and what changed between two looks? The first and the third were answered in full. The second was answered by half, because the computer that looked could not reach every site.

### How things join

- **One system holds the id of a thing in the other.** A cluster keeps the id of the server and of the volume that the cloud gave it. Every such pair was found.
- **Two systems name the same address.** This works for public addresses. A private range is used again and again, so a private address counts only together with its place.
- **An address must be a thing of its own.** A DNS name points at an address, and something answers there. When the address was only a field, few names could be joined. As a thing, it joined three times as many.
- **A name joins nothing.** Many apps have the same name in several clusters, and they are different apps.
- **Some pairs are found by nothing.** The same machine can be seen in two networks with no source that says so. Then the Map holds two things, and that is the honest answer.
- **An id ends when a thing is made anew.** After a move to another cluster, only a person can say that this is still the same app.

### How a look can be wrong

| Way | Does the source say so? |
| --- | --- |
| The login may not read a kind of thing | Yes, it refuses |
| Only the first page of a list was read | Yes, for who looks: the page says that more follow |
| The source leaves something out, because this login may not see it | No |
| The collector does not know a kind of thing that is there | Only for who asks the source which kinds it has |
| The source itself is old: it still lists a machine that has been off for long | Partly, when it says when it last saw the machine |
| Two sources say different things | No, each is sure of itself |
| The look came from the wrong place, and a firewall lay between | No, silence looks the same as "nothing there" |

The third row is the worst one. Nothing in the answer shows it. It can only be noticed when a second source knows of the thing.

### What changed

- **One act of a person is many changes.** A new app showed up as about ten new things. An answer to "what changed?" is easy to read when it puts together what hangs together.
- **A look says what, and not who or why.** A changed firewall rule stood there with its time. The reason stood nowhere in the systems.
- **What comes and goes between two looks leaves no trace.**

## Storage

**The picture lies in an ordinary database, as things and links with the time from when to when each was seen.**

- **A graph can be asked in PostgreSQL.** [DAWGS](https://github.com/SpecterOps/DAWGS) is a library in Go, under the MIT licence, that runs "graph queries on vanilla PostgreSQL without database plugins" and translates Cypher to SQL (opened). BloodHound, which maps the ways an attacker can take through an organisation, uses it. Its makers write that PostgreSQL has "significant advantages over Neo4j as a backend database, particularly in terms of query performance and speed" ([BloodHound](https://bloodhound.specterops.io/get-started/custom-installation), opened). That is the word of the makers, and no measurement of ours.
- **Not all of Cypher is translated.** DAWGS lists what it refuses, for example taking one item out of a list ([query semantics](https://github.com/SpecterOps/DAWGS/blob/main/docs/query-semantics.md), opened). It refuses with an error and does not give a wrong answer.
- **Long ways are the weak point, and a graph database does not simply cure them.** One paper followed causes through the events of computers. PostgreSQL needed 22 seconds on average with plain recursive SQL. Neo4j needed 229 seconds with Cypher, and that is without the largest cases, which it could not load within 30 minutes. In one of those, 225,000 things with 23 million links, PostgreSQL needed 113 seconds. The same way asked in many small steps took 93 milliseconds ([Tsegai and others](https://arxiv.org/abs/2211.05403), opened). In a map of infrastructure a thing has far fewer links: in the trial it was about one.
- **PostgreSQL 19 came without graph queries of its own.** They were taken out on 2026-09-07, before the release, because of "multiple design issues which are too late to address in this release cycle" ([Command Prompt](https://www.commandprompt.com/blog/two-features-just-left-postgresql-19/), opened). So the translation has to come from a library.
- **How long others keep the past.** Google keeps the history of an asset "for up to 35 days" ([Cloud Asset Inventory](https://docs.cloud.google.com/asset-inventory/docs/asset-inventory-overview), opened). AWS Config keeps it for 7 years when nobody sets a time, and lets the owner choose from 30 days on ([AWS](https://docs.aws.amazon.com/config/latest/developerguide/delete-config-data-with-retention-period.html), opened).

### Databases that speak Cypher

The state of each project was read on GitHub on 2026-12-31.

| Database | Written in | Licence | What speaks against it as the store |
| --- | --- | --- | --- |
| PostgreSQL, with a translation | C | Its own, free | Only a part of Cypher |
| SQLite, with [cypher-sql-go](https://github.com/vmikhailov/cypher-sql-go) | C, and Go | MIT for the translation | The library is three months old and has one author. Not tried |
| [LadybugDB](https://github.com/LadybugDB/ladybug) | C++ | MIT | Tried, and right. It is one file for one program, and it is young: it goes on with Kuzu since October 2025 |
| [Apache AGE](https://github.com/apache/age) | C | Apache 2.0 | An extension, which a hosted PostgreSQL has to allow |
| [Memgraph](https://github.com/memgraph/memgraph) | C++ | [BSL 1.1](https://github.com/memgraph/memgraph/blob/master/licenses/BSL.txt) | It may not be passed on inside a product. [Several databases](https://memgraph.com/docs/database-management/multi-tenancy) in one server, and [failover](https://memgraph.com/docs/clustering/high-availability), need the paid licence |
| [FalkorDB](https://github.com/FalkorDB/FalkorDB) | Rust | [SSPL or AGPL](https://docs.falkordb.com/references/license), at one's choice | Both ask who offers it over a network to give out source code, in different cases |
| [NebulaGraph](https://github.com/vesoft-inc/nebula) | C++ | Apache 2.0 | The last release is of May 2024 |
| [Neo4j](https://github.com/neo4j/neo4j) | Java | GPL 3.0 for the free edition | A second server beside the ordinary database |

Everything in this table was opened. The licences were read by a program and by no lawyer.

**What follows:** the ordinary database holds the picture, its past and its backup in one place. A graph database can stand beside it as a copy that can be made again at any time. The first cure for a way that takes too long is to ask it in small steps. The copy is the second.

## Collecting

**A full look at intervals is the base. Reports from a system can make it faster, and they never replace it.**

- **Kubernetes keeps its changes for minutes.** Clusters "preserve changes in the last 5 minutes by default". A program that was away for longer gets the answer `410 Gone`, and has to clear what it holds and list everything again ([API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/), opened).
- **Google warns of its own events.** "There might be temporary drops, lag, or out-of-order deliveries." It also says that its inventory "isn't designed for real time querying", and that for live data one should ask the service itself ([the same page](https://docs.cloud.google.com/asset-inventory/docs/asset-inventory-overview), opened). So a picture needs a way to look again now.
- **Asking live is not always live.** Steampipe asks the systems at the moment of the question, and still keeps an answer for 300 seconds by default ([caching](https://steampipe.io/docs/guides/caching), opened). So each fact needs its age, also when it was just asked for.

There are three forms of such tools: ask live, as [Steampipe](https://steampipe.io/docs/guides/caching) does; copy into tables, as CloudQuery does (read about); and copy into a graph, as [Cartography](https://github.com/cartography-cncf/cartography) does (opened). The Map is of the third form, and "look now" takes the good part of the first.

## Correctness

**An answer is right when it says what it rests on, and what it could not see.**

- **Half a list must not delete.** Cartography marks all that a look saw, and removes what bears an old mark. Its guide for writers says what goes wrong when a list is cut short: "an error stops sync before cleanup, while a partial list lets cleanup delete every node on the pages that were never read" ([writing modules](https://docs.cartography.dev/dev/writing-intel-modules.html), opened). So "gone" may only follow a complete look.
- **An empty answer has two meanings.** In the trial, wrong names in a query gave an empty answer with no error in SQL over one table. The names were refused as soon as the kinds were declared. Neo4j answers too, and gives a [warning](https://neo4j.com/docs/status-codes/current/notifications/all-notifications/) that the label is not in the database (opened).
- **What identifies a thing must not change.** OpenTelemetry splits the attributes of a thing in the same way: those that identify it "MUST not change during the lifetime of the entity", and those that describe it may. It asks for the smallest set that is enough ([entities](https://opentelemetry.io/docs/specs/otel/entities/data-model/), opened; its status is "Development").
- **Two sources that differ are shown, and a person decides.** NetBox Assurance lays the value in its records beside the value that was found, field by field, and nothing is written until a person says so ([detect drift](https://netboxlabs.com/docs/learn/guides/detect-network-drift/), opened). The Map does the first half: it shows both.

Nothing was found that measures how an old picture changes the work of an agent.

## The language

The same questions were asked in two languages in the trial.

| | SQL, all things in one table | SQL, a table for each kind | Cypher, kinds declared |
| --- | --- | --- | --- |
| A way through eight links | Right at the second try. The first gave an empty answer and no error | Not tried | Right at the first try |
| A kind that does not exist | Empty, no error | Refused | Refused |
| A link that does not exist | Empty, no error | Not tried | Refused |
| A field that does not exist | Empty, no error | Refused | Refused |

That is one writer and a handful of questions, and no measurement. It shows two things. Declared kinds catch a wrong name, in either language. No language catches a wrong thought.

- **For Cypher:** the query looks like the picture. It is used for the same sort of data by Cartography, and by [Cyphernetes](https://github.com/AvitalTamir/cyphernetes) for Kubernetes (both opened). The ISO standard GQL took over much of it, and Neo4j expects "only minimal differences" between the two ([GQL conformance](https://neo4j.com/docs/cypher-manual/current/appendix/gql-conformance/), opened).
- **Against Cypher:** models know SQL better. In a benchmark on health records, with models of 2024 that got the schema and no example, the best one was right in 47 % of the questions in SQL, 34 % in Cypher and 3 % in SPARQL ([SM3-Text-to-Query](https://arxiv.org/abs/2411.05521), opened). The models are old by now, so only the order counts. Helpers make up for a part of it.
- **What a language loses when it is cut down:** the SQL of AWS Config has no `JOIN`, and does not find deleted things ([limitations](https://docs.aws.amazon.com/config/latest/developerguide/querying-AWS-resources.html), opened).
- **Queries can be shared.** Azure Resource Graph can use a saved query inside another one, as a preview ([query language](https://learn.microsoft.com/en-us/azure/governance/resource-graph/concepts/query-language), opened). It also sets the scope of a query beside the query and not in it (opened).

**What no language gives, and what stands around the query:** the world, the time, what was not seen, and the refusal of names that are not declared.

## Not settled

- **Asking about the past in Cypher over a translation.** The idea is to give the translation only the rows that were true at the chosen time. Nobody was found who does it, and it was not tried.
- **The translation itself.** Neither DAWGS nor cypher-sql-go was run.
- **The edge of doubt.** "Shows much less than before" has no sharp edge, and no source gave one.
- **Very large worlds.** Nothing of that size was tried here.
