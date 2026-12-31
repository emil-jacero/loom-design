# Loom design

This repo holds the high-level design of Loom as a whole: the products beside the Loom engine, and how the parts fit together. It is for people who want to understand the vision.

The design of the engine itself stays in [loom-engine](https://github.com/emil-jacero/loom-engine), in its `docs/` folder. This repo never repeats it. It names the engine doc and builds on it.

## Layout

| Folder | What it holds |
| --- | --- |
| `docs/` | Design documents, one file for each subject. |
| `research/` | Research notes: what was found about a subject, and what to find out and try before it is designed. |
| `deep-dives.md` | The one list of every subject that somebody has to look into before it is designed or built. Each has a number. |
| `diagrams/` | Diagrams. `platform-architecture.html` holds all of them in one page: the overview, and one diagram for each part behind the tabs at the top. A click on a part in the overview opens its diagram. The exported pictures are `platform-architecture.png` and the files in `components/`. |
| `mocks/` | Mock sites and screens. Each mock has a folder of its own, with an `index.html`. A file `card.json` beside it says what stands on the page of the mocks. |
| `design-system/` | How every product of Loom looks and behaves. `loom.css` holds the look, `mermaid.js` gives a Mermaid diagram the same look, `state.js` draws the circle that says how a part of the work stands, `index.html` shows each part live and describes it, and `icons/` and `fonts/` hold the icons and the letters, each with its licence. |
| `site/` | The front page and the styles of the site, and the script that builds the site. |

The words of the design are defined in [GLOSSARY.md](GLOSSARY.md). The words of the engine stay in the glossary of loom-engine.

## The site

The design is published at [emil-jacero.github.io/loom-design](https://emil-jacero.github.io/loom-design/). It has a front page and five parts, each with a page of its own: the architecture, the roadmap, the mocks, the Design System and the documents. Each change on `main` to what the site shows publishes it again. The site is also built once a day, because the roadmap page reads the roadmap of the engine.

To build the site on your own computer:

```
python3 -m venv .venv
.venv/bin/pip install -r site/requirements.txt
.venv/bin/python site/build.py _site
```

Then serve the folder, for example with `python3 -m http.server --directory _site`, and open the address it prints.

The build reads `docs/roadmap.md` of loom-engine. It looks for a clone of loom-engine in the folder beside this repo. For a clone in another place, set `LOOM_ENGINE` to its folder.

- **A new document** is a new markdown file in `docs/` or `research/`. It gets its page and its line in the list by itself. A link between two documents is written for the repo, and the build turns it into a link on the site.
- **A new mock** is a new folder in `mocks/`. Its `card.json` names the product that it belongs to and gives it a card, or a card for each area. A mock with `"card": false` keeps its page and has no card, as the two older mocks of the Software Factory.
- **A change of the look** is made in `design-system/loom.css`. A mock is one file that loads nothing, so it holds a copy: `python3 site/design_system.py --copy` writes it. The build stops when a copy differs, when a text gets too pale to read, or when `mermaid.js` or `state.js` asks for a colour that `loom.css` does not have. `python3 site/test_design_system.py` tries the parts in a real browser, and leaves those tests out where there is no Chromium. The build does not run it.
- **A change of how diagrams look** is made in `design-system/loom.css` and `design-system/mermaid.js`. The circle of a state is drawn by `design-system/state.js`, and `index.html` holds it written out many times: after a change of its shapes these are written anew by hand, and a test names each one that was left behind. Two more test files hold the look. All three are run by hand, because the build runs no tests: `.venv/bin/python site/test_diagram_colours.py` tests the colours, and `.venv/bin/python site/test_diagrams.py` draws the diagrams in a browser. The second one needs Chromium, and it finds the one that Playwright installs. For another one, set `CHROMIUM` to its program.
- **A new diagram tab** needs no change to the site.
- **The roadmap page** is made from two files. [`docs/roadmap.md`](docs/roadmap.md) here names the stages and the parts of Loom, and says what each stage brings to each part. `docs/roadmap.md` of loom-engine gives each milestone: its `Status:` line and its short form. To close a milestone, change its `Status:` line there. The page follows within a day.

## Rules

- A document shows the design itself. Options, rejected alternatives and open questions go to a section named "Open questions" at its end, or to a task file.
- A file that is a dated copy carries its date in its name, such as `platform-overview-2026-12-16.png`.

## Licence

Apache License 2.0. See [`LICENSE`](LICENSE).
