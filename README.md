# Loom design

This repo holds the high-level design of the platform as a whole: what is built on the Loom engine, and how the parts fit together. It is for people who want to understand the vision.

The design of the engine itself stays in [loom-engine](https://github.com/emil-jacero/loom-engine), in its `docs/` folder. This repo never repeats it. It names the engine doc and builds on it.

## Layout

| Folder | What it holds |
| --- | --- |
| `docs/` | Design documents, one file for each subject. |
| `research/` | Research notes: what was found about a subject, and what to find out and try before it is designed. `topics.md` is the running list of subjects to look into. |
| `diagrams/` | Diagrams. `platform-architecture.html` holds all of them in one page: the overview, and one diagram for each part behind the tabs at the top. A click on a part in the overview opens its diagram. The exported pictures are `platform-architecture.png` and the files in `components/`. |
| `mocks/` | Mock sites and screens. Each mock has a folder of its own, with an `index.html`. A file `card.json` beside it gives the mock its card on the front page of the site. |
| `site/` | The front page of the site, and the script that builds the site. |

The words of the design are defined in [GLOSSARY.md](GLOSSARY.md). The words of the engine stay in the glossary of loom-engine.

## The site

The design is published at [emil-jacero.github.io/loom-design](https://emil-jacero.github.io/loom-design/): a front page, the diagram page and the mocks. Each change on `main` to `site/`, `diagrams/` or `mocks/` publishes it again.

To build the site on your own computer, run `python3 site/build.py _site` and open `_site/index.html`. The script needs only Python.

- **A new mock** is a new folder in `mocks/`. It gets its card on the front page by itself.
- **A new document or a new diagram tab** needs one new line in `site/front.html`.

## Rules

- A document shows the design itself. Options, rejected alternatives and open questions go to a section named "Open questions" at its end, or to a task file.
- A file that is a dated copy carries its date in its name, such as `platform-overview-2026-12-16.png`.
