# Artifacts

This document says what an artifact is in Loom, what is not an artifact, and what follows from that for the Pane and for feedback. The Pane is the screen where people and agents meet. The picture of this part is in [the artifacts diagram](../diagrams/components/artifacts.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The engine already stores artifacts. Its own rules are in [loom-engine](https://github.com/emil-jacero/loom-engine): principle 9 in `docs/principles.md`, and ADR 0011 in `docs/adr/`. This document builds on them and does not repeat them.

## What an artifact is

Everything a workflow produces is an artifact, whether it is produced in the middle of a run or at its end.

An artifact has a name and a list of revisions. A revision is content that is fixed: Loom stores it under a digest of its bytes, so Loom can always check that it is unchanged. A change to an artifact is a new revision, and the old revision stays as it was.

A reference to something that can change is not an artifact. A URL, a branch name and a tag are examples: what is behind them today may be different tomorrow.

## Forms of an artifact

The **form** of an artifact is what it is made of. It can be text, but also something to look at or to listen to. The form is not the kind: the kind says what the artifact is about, such as the score of an advisory, and such a score can have the form of a table.

These are the forms that Loom is to support (owner, 2026-12-22):

| Form | Such as |
| --- | --- |
| Text | A Markdown file, code |
| Text document | A Word file |
| Code change | The lines that a commit takes away and adds |
| Table | A list of scores, a CSV file |
| Spreadsheet | An Excel file, with sheets and formulas |
| Paged document | A PDF, slides |
| Picture | A screenshot, a drawing |
| Diagram | A drawing of a system, as a picture or written in Mermaid |
| Page | A mocked site, a running site |
| Video | A recording of a screen |
| Music and other sound | A song, speech |
| Terminal recording | The commands of a test and what they printed |
| 3D model | A part to print |
| Set of files | A site with its pictures |

Each form takes feedback in its own way, because a comment must point at one part of it: a line, a cell, a moment. How that works for each form is in [the Software Factory](software-factory.md), under "Feedback on each form of artifact".

## Who keeps artifacts

The engine keeps the artifacts. The Integration Platform reads them and writes new ones through the engine, and keeps no artifact store of its own. A run and the artifacts it wrote are then in one record.

[The Software Factory](software-factory.md) is another case. It runs on Kubernetes and holds several Projects, which the engine cannot do yet, and its agents do not run on the engine. So it has a store of its own, which inherits the system of this document and refines it.

## Outside data

Much of what a workflow works with lives outside Loom: a web page, a pull request, a feed. Loom handles it in three ways.

| Kind | What it is | Is it an artifact? |
| --- | --- | --- |
| Capture | A copy of outside data as it was at one moment. It holds the bytes that were read, where they came from, and when they were read. | Yes |
| Live data | Outside data as it is right now, shown on the Pane. | No |
| A fact of the Map | What an outside system said about a thing at the last [look](map.md#a-look), such as the version of an app. It is kept with its age and its past, in [Awareness](awareness.md). | No |

When a run reads outside data, what it read is kept as a capture. The outside data may change later, but the capture does not, so the run can be checked and replayed against what it saw.

Live data is never stored as an artifact. A card on the Pane that shows live data is marked as live.

A fact of the Map is stored, and it is no artifact either: nobody wrote it, and the next look can change it. When a run asks the Map, the answer that it got is kept as a capture. So the run can be replayed, whatever the Map says later.

| | Capture | Live data | Fact of the Map |
| --- | --- | --- | --- |
| Kept | Yes, for good | No | Yes, until the owner of the world has it cleaned |
| Changes | Never | All the time | With each look, and the state before is kept |
| It answers | What did this run read? | What is it now? | What is there, how does it hang together, and what changed? |

## Feedback

A person can give feedback on any artifact that a workflow produced, and on nothing else.

Live data takes no feedback, because it can change after the feedback is given. When a live card looks wrong, the feedback goes to its live data source, the part that fetches the data. A workflow wrote that live data source, so it is an artifact. The same holds for a fact of the Map: the feedback goes to the collector that read it.

One limit follows. When a person answers a question at a gate, the answer is recorded against the artifact the question is about. If a live card was on the screen at that moment, Loom does not record what it showed.

## Things that are artifacts

| Thing | Why it is an artifact |
| --- | --- |
| A report, a file, a table | A workflow produced it. |
| A capture | It was kept when a run read outside data. |
| A live data source, a collector | A workflow wrote it. |
| The layout of a view | A workflow or a person arranged it. A layout has revisions, so a person can go back to an earlier one. |
| A template | See below. |

## Templates

A card, a panel and a view are drawn by a template. A template is an artifact: a workflow creates and maintains it, and a person approves it at a gate before a view can use it. It holds no code. What a template is, and how a workflow writes one, is in [the Pane](pane.md).

## Open questions

- Does the engine stay the keeper of artifacts when the platform is designed in detail?
- The roadmap of the engine lists a URL as a storage kind in milestone 4, and asks what a revision holds when the thing changes outside Loom. This document's answer is the capture. See [what the Integration Platform asks of the engine](engine-needs.md).
- A live data source keeps working after the run that wrote it has ended. The [Platform service](platform-service.md) fetches for it. With which credentials, and under which limit on cost?
- One collector can come with Loom, and no workflow wrote it. Is it an artifact too, so that feedback on it has a place?
- Who may see which live data source, and what does a live card show when its live data source is down?
- How is an effect outside Loom recorded, such as a sent message or an opened pull request?
- What stays of an artifact when its bytes must be deleted? Video makes this more urgent, because each revision keeps all its bytes.
- How does feedback on a video or on sound reach an agent? The [Claude models](https://platform.claude.com/docs/en/about-claude/models/overview) take in text and pictures, and no video or sound. Pictures from the video, the words that are spoken, or measurements of the sound could stand in for it.
- Is a set of files one artifact, or many with one that lists them? The engine keeps one file for each revision today.
