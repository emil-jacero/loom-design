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
| `site/` | The front page and the styles of the site, and the script that builds the site. |

The words of the design are defined in [GLOSSARY.md](GLOSSARY.md). The words of the engine stay in the glossary of loom-engine.

## The site

The design is published at [emil-jacero.github.io/loom-design](https://emil-jacero.github.io/loom-design/). It has a front page and three parts, each with a page of its own: the architecture, the mocks and the documents. Each change on `main` to what the site shows publishes it again.

To build the site on your own computer:

```
python3 -m venv .venv
.venv/bin/pip install -r site/requirements.txt
.venv/bin/python site/build.py _site
```

Then serve the folder, for example with `python3 -m http.server --directory _site`, and open the address it prints.

- **A new document** is a new markdown file in `docs/` or `research/`. It gets its page and its line in the list by itself. A link between two documents is written for the repo, and the build turns it into a link on the site.
- **A new mock** is a new folder in `mocks/`. It gets its card by itself.
- **A new diagram tab** needs no change to the site.

## Rules

- A document shows the design itself. Options, rejected alternatives and open questions go to a section named "Open questions" at its end, or to a task file.
- A file that is a dated copy carries its date in its name, such as `platform-overview-2026-12-16.png`.
