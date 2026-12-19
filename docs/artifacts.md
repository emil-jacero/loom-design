# Artifacts

This document says what an artifact is in Loom, what is not an artifact, and what follows from that for the Pane and for feedback. The Pane is the screen where people and agents meet. The picture of this part is in [the artifacts diagram](../diagrams/components/artifacts.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

The engine already stores artifacts. Its own rules are in [loom-engine](https://github.com/emil-jacero/loom-engine): principle 9 in `docs/principles.md`, and ADR 0011 in `docs/adr/`. This document builds on them and does not repeat them.

## What an artifact is

Everything a workflow produces is an artifact, whether it is produced in the middle of a run or at its end.

An artifact has a name and a list of revisions. A revision is content that is fixed: Loom stores it under a digest of its bytes, so Loom can always check that it is unchanged. A change to an artifact is a new revision, and the old revision stays as it was.

A reference to something that can change is not an artifact. A URL, a branch name and a tag are examples: what is behind them today may be different tomorrow.

## Who keeps artifacts

The engine keeps the artifacts. The Integration Platform reads them and writes new ones through the engine, and keeps no artifact store of its own. A run and the artifacts it wrote are then in one record.

## Outside data

Much of what a workflow works with lives outside Loom: a web page, a pull request, a feed. Loom handles it in two ways.

| Kind | What it is | Is it an artifact? |
| --- | --- | --- |
| Capture | A copy of outside data as it was at one moment. It holds the bytes that were read, where they came from, and when they were read. | Yes |
| Live data | Outside data as it is right now, shown on the Pane. | No |

When a run reads outside data, what it read is kept as a capture. The outside data may change later, but the capture does not, so the run can be checked and replayed against what it saw.

Live data is never stored as an artifact. A card on the Pane that shows live data is marked as live.

## Feedback

A person can give feedback on any artifact that a workflow produced, and on nothing else.

Live data takes no feedback, because it can change after the feedback is given. When a live card looks wrong, the feedback goes to its live data source, the part that fetches the data. A workflow wrote that live data source, so it is an artifact.

One limit follows. When a person answers a question at a gate, the answer is recorded against the artifact the question is about. If a live card was on the screen at that moment, Loom does not record what it showed.

## Things that are artifacts

| Thing | Why it is an artifact |
| --- | --- |
| A report, a file, a table | A workflow produced it. |
| A capture | It was kept when a run read outside data. |
| A live data source | A workflow wrote it. |
| The layout of a view | A workflow or a person arranged it. A layout has revisions, so a person can go back to an earlier one. |
| A template | See below. |

## Templates

A card on the Pane is drawn by a template, such as a report, a table or a question. The platform ships a set of templates. A workflow fills cards with data and arranges them in views.

A workflow can also write a new template. A template is a description made from the platform's own building blocks, and it holds no code of its own. It is an artifact, and a person approves it at a gate before any view can use it.

A workflow never writes interface code that runs on the Pane. People answer gates on the Pane, so what it draws must come from parts that a person has checked.

## Open questions

- Does the engine stay the keeper of artifacts when the platform is designed in detail?
- The roadmap of the engine lists a URL as a kind of artifact storage in milestone 4. That does not agree with this document.
- A live data source keeps working after the run that wrote it has ended. The [Platform service](platform-service.md) fetches for it. With which credentials, and under which limit on cost?
- Who may see which live data source, and what does a live card show when its live data source is down?
- How is an effect outside Loom recorded, such as a sent message or an opened pull request?
- What stays of an artifact when its bytes must be deleted?
- Which building blocks does a template have?
- Do panels and views have templates too, as cards do?
