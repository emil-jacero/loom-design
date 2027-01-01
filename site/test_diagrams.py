#!/usr/bin/env python3
"""Tests how diagrams look, in a real browser.

    .venv/bin/python site/test_diagrams.py

It builds the site into a folder that is thrown away, and opens the page of the Design System, the documents, and a
page that draws in a tree of its own (shadow root) with the policy of Towpath. test_diagrams.js looks at the drawings
there, and says what it saw. What is right is decided here. test_diagrams_light.json keeps how five kinds looked in light before, and
test_diagrams_before.json how everything looked that the ten looks of single shapes leave alone (TheTenLooks).

It needs what site/build.py needs, the network for Mermaid, and a Chromium: the one that CHROMIUM names, or the one on
the path, or the one that Playwright keeps. Without one the tests fail, because then nothing was looked at.
"""
import base64, contextlib, datetime, functools, html, http.server, io, json, math, os, pathlib, queue, re, shutil, subprocess, sys, tempfile, threading, unittest, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build, design_system
# The states that a box can have. An error and what is not known are no marks of a diagram.
from test_design_system import IN_A_DIAGRAM as STATES

HERE = pathlib.Path(__file__).resolve().parent
VERSION = '13.0.0'
MERMAID = 'https://cdn.jsdelivr.net/npm/mermaid@%s/dist/mermaid.min.js' % VERSION
CHECKSUM = 'sha384-TxQHtmX41zT7+Usuq2Lc2q3Scx8O5jnvSSzQp9Gc4i6ikEsihcZ8gi3eLehP3b5F'
# What Towpath sends with its page, to the letter.
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
          "connect-src 'self'; frame-src 'self' https://vm.net:8443; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")
THEMES = ('great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite')
# Those that there were when test_diagrams_light.json and test_diagrams_before.json were written.
THEMES_BEFORE = THEMES[:4]
# P is plain, B is what the diagram is about, N and K are outside of it.
FLOWCHART = '''flowchart TB
  N["Neighbour"]:::out -->|"asks to swap"| P
  subgraph H["The house"]
    P["Page of the house"] --> B["Bookings"]:::main
    B -->|"both agree"| C[("Calendar")]
  end
  C -.->|"a note"| K["Caretaker"]:::out
'''
MARKS = ('main', 'work', 'you', 'planned', 'out')
# The two that came with the circle.
AT_REST = ('stopped', 'done')
# A card of a map, and what it is made of. A link or a button can be pressed.
CARDS = {'card': 'div', 'link': 'a href="#"', 'button': 'button type="button"'}
COLOURS = ('blue', 'green', 'violet', 'olive', 'pink')
# How wide a wide drawing by hand is at most, in px. Where a figure has less room, its tall form shows.
WIDE = 760

# Parents that put two diagrams beside each other, with an element around each and without.
BESIDE = ('grid of two', 'grid of two, wrapped', 'row')

# One text of each kind that Mermaid draws in the look of Loom. No box has a mark. Every commit has a name, because Mermaid
# makes up another one each time.
KINDS = {
    'flowchart': '''flowchart LR
  A["Page"] --> B{"Free?"}
  subgraph H["The house"]
    B -->|"yes"| C[("Bookings")]
    B -.->|"no"| D(("Wait"))
  end
''',
    'sequence': '''sequenceDiagram
  autonumber
  participant A as Anna
  actor E as Erik
  A->>+E: asks to swap
  alt he agrees
    E-->>-A: yes
  else he does not
    E-->>A: no
  end
  loop each day
    A->>A: looks
  end
  Note over A,E: both see it
''',
    'state': '''stateDiagram-v2
  [*] --> asked
  state asked {
    one --> two : a day later
    --
    three --> four
  }
  state if <<choice>>
  asked --> if
  if --> swapped : yes
  if --> kept : no
  note right of kept : the old hour stays
  swapped --> [*]
''',
    'pie': '''pie title Hours
  "Laundry" : 30
  "Bikes" : 25
  "Sauna" : 20
  "Guests" : 15
  "Garden" : 10
''',
    'gantt': '''gantt
  title The work
  dateFormat YYYY-MM-DD
  section Build
  Finished :done, a, 2026-01-01, 5d
  At work :active, b, after a, 5d
  Must hold :crit, c, after b, 5d
  Later : d, after c, 5d
  section Ship
  Out :milestone, m, after d, 0d
''',
    'class': '''classDiagram
  class Booking {
    +hour
    +swap()
  }
  Booking --> Person : belongs to
  Laundry --|> Room
  note for Person "lives here"
''',
    'er': '''erDiagram
  PERSON ||--o{ BOOKING : has
  BOOKING {
    int hour
    string room
    string note
  }
''',
    'mindmap': '''mindmap
  root((House))
    Laundry
      Hours
    Bikes
      Repair
    Sauna
    Guests
    Garden
''',
    'journey': '''journey
  title A swap
  section Ask
    Open the page: 5: Anna
    Pick an hour: 3: Anna, Erik
  section Answer
    Wait: 1: Anna
    Agree: 4: Erik, Maja
''',
    'git': '''gitGraph
  commit id: "one"
  branch swap
  commit id: "two" type: HIGHLIGHT
  commit id: "three" type: REVERSE
  branch trial
  commit id: "four"
  checkout main
  merge swap id: "five" tag: "v1"
  cherry-pick id: "four"
''',
}
# What Mermaid calls each kind in the drawing.
CALLED = {'state': 'stateDiagram', 'class': 'classDiagram', 'git': 'gitGraph'}
# The kinds where at least two things have to be told apart, so they take the set of colours.
WITH_THE_SET = ('pie', 'mindmap', 'journey', 'git')
THINGS = ['Thing %d' % n for n in range(1, 14)]
# More things than the set has colours.
MANY = {
    'pie': 'pie\n' + ''.join('  "%s" : %d\n' % (t, 40 - n) for n, t in enumerate(THINGS)),
    'mindmap': 'mindmap\n  root((All))\n' + ''.join('    %s\n' % t for t in THINGS),
    'journey': 'journey\n' + ''.join('  section S%d\n    Do %d: 3: %s\n' % (n, n, t) for n, t in enumerate(THINGS)),
    'git': 'gitGraph\n  commit id: "start"\n' + ''.join('  branch b%d\n  commit id: "c%d"\n' % (n, n) for n in range(1, 10)),
}
# Every mark that a text gives to a box. The name of each box is its mark, with a capital letter. Each class and each table has a second line.
EACH = ('main', 'out', *STATES, *COLOURS)
MARKED = {
    'flowchart': 'flowchart LR\n' + ''.join('  %s["%s"]:::%s\n' % (m.title(), m, m) for m in EACH) + '  Plain["plain"] --> Main\n',
    'store': 'flowchart LR\n' + ''.join('  %s[("%s")]:::%s\n' % (m.title(), m, m) for m in EACH) + '  Plain[("plain")] --> Main\n',
    'decision': 'flowchart LR\n' + ''.join('  %s{"%s"}:::%s\n' % (m.title(), m, m) for m in EACH) + '  Plain{"plain"} --> Main\n',
    'state': 'stateDiagram-v2\n' + ''.join('  Plain --> %s:::%s\n' % (m.title(), m) for m in EACH),
    'class': 'classDiagram\n  class Plain\n' + ''.join('  class %s:::%s\n' % (m.title(), m) for m in EACH) + ''.join('  %s : +hour\n' % m.title() for m in ('plain', *EACH)),
    'er': 'erDiagram\n' + ''.join('  Plain ||--o{ %s:::%s : has\n' % (m.title(), m) for m in EACH) + ''.join('  %s {\n    int hour\n    string room\n  }\n' % m.title() for m in ('plain', *EACH)),
}
# A group with each colour of the set. The name of each group is its colour, with a capital letter.
GROUPS = {
    'flowchart': 'flowchart LR\n' + ''.join('  subgraph %s["The %s one"]\n    in%s["In it"]\n  end\n  class %s %s\n' % (c.title(), c, c, c.title(), c) for c in COLOURS),
    'state': 'stateDiagram-v2\n' + ''.join('  state %s {\n    a%s --> b%s\n  }\n  class %s %s\n' % (c.title(), c, c, c.title(), c) for c in COLOURS),
}
# Colours that a text names for one box, line, group or section: (its name in the drawing, what, the colour). 'words' is for all of its words.
ONE, TWO, THREE = ('#102030', '#405060', '#f0f1f2'), ('#112233', '#445566', '#ddeeff'), ('#223344', '#556677', '#eeddcc')
def named(*boxes):
    return {(box, part, c) for box, colours in boxes for part, c in zip(('fill', 'stroke', 'words'), colours)}
OWN = {
    'flowchart': ('''flowchart TB
  subgraph H["The house"]
    A["One"] --> B["Two"]
  end
  B --> C["Three"]:::mine
  style A fill:#102030,stroke:#405060,color:#f0f1f2
  style H fill:#708090,stroke:#a0b0c0,color:#0f0e0d
  linkStyle 0 stroke:#d0e0f0
  classDef mine fill:red,stroke:#654321
''', {*named(('A', ONE), ('H', ('#708090', '#a0b0c0', '#0f0e0d')), ('C', ('#ff0000', '#654321'))), ('*', 'stroke', '#d0e0f0')}),
    'flowchart, on boxes with a mark': ('''flowchart TB
  A["One"]:::main --> B[("Two")]:::blue
  B --> C{"Three"}:::you
  C --> D["Four"]:::planned
  D --> E["Five"]:::out
  E --> F["Six"]:::main
  F --> G["Seven"]:::green
  style A fill:#102030,stroke:#405060,color:#f0f1f2
  style B fill:#112233,stroke:#445566,color:#ddeeff
  style C fill:#223344,stroke:#556677,color:#eeddcc
  style D fill:#102030,stroke:#405060,color:#f0f1f2
  style E fill:#112233,stroke:#445566,color:#ddeeff
  style F fill:#708090
  style G color:#0f0e0d
''', {*named(('A', ONE), ('B', TWO), ('C', THREE), ('D', ONE), ('E', TWO)), ('F', 'fill', '#708090'), ('G', 'words', '#0f0e0d')}),
    'flowchart, classes called like a mark': ('''flowchart TB
  A["One"]:::main --> B["Two"]:::blue
  B --> C["Three"]:::out
  C --> D["Four"]:::planned
  classDef main fill:#102030,stroke:#405060,color:#f0f1f2
  classDef blue fill:#112233,stroke:#445566,color:#ddeeff
  classDef out fill:#223344,stroke:#556677,color:#eeddcc
  classDef planned fill:#102030,stroke:#405060,color:#f0f1f2
''', named(('A', ONE), ('B', TWO), ('C', THREE), ('D', ONE))),
    'flowchart, on groups with a mark': ('''flowchart TB
  subgraph H["The house"]
    A["One"]
  end
  subgraph G["The garden"]
    B["Two"]
  end
  class H blue
  class G mine
  style H fill:#102030,stroke:#405060,color:#f0f1f2
  classDef mine fill:#112233,stroke:#445566,color:#ddeeff
''', named(('H', ONE), ('G', TWO))),
    'flowchart, on a stack, a data store and a window': ('''flowchart TB
  A@{shape: docs, label: "One"} --> B@{shape: datastore, label: "Two"}
  B --> C@{shape: browser, label: "Three"}
  C --> D@{shape: docs, label: "Four"}
  D --> E(["Five"])
  class A main
  class B blue
  class C you
  class E planned
  style A fill:#102030,stroke:#405060,color:#f0f1f2
  style B fill:#112233,stroke:#445566,color:#ddeeff
  style C fill:#708090
  style D fill:#223344,stroke:#556677,color:#eeddcc
  style E fill:#102030,stroke:#405060,color:#f0f1f2
''', {*named(('A', ONE), ('B', TWO), ('D', THREE), ('E', ONE)), ('C', 'fill', '#708090')}),
    'flowchart, on boxes with a state': ('''flowchart TB
  A["One"]:::work --> B["Two"]:::stopped
  B --> C["Three"]:::done
  C --> D["Four"]:::done
  style A fill:#102030,stroke:#405060,color:#f0f1f2
  style B fill:#112233,stroke:#445566,color:#ddeeff
  classDef mine fill:#223344,stroke:#556677,color:#eeddcc
  class C mine
  style D stroke:#405060
''', {*named(('A', ONE), ('B', TWO), ('C', THREE)), ('D', 'stroke', '#405060')}),
    'flowchart, starts with a colour': ('''flowchart TB
  A@{shape: sm-circ, label: " "} --> X["Ask"]
  B@{shape: sm-circ, label: " "} --> X
  class B mine
  style A fill:#102030,stroke:#405060
  classDef mine fill:#112233,stroke:#445566
''', named(('A', ONE[:2]), ('B', TWO[:2]))),
    'sequence': ('''sequenceDiagram
  box rgb(16,32,48) The house
    participant A
    participant B
  end
  rect rgb(64,80,96)
    A->>B: asks
  end
''', {('*', 'fill', '#102030'), ('*', 'fill', '#405060')}),
    'state': ('''stateDiagram-v2
  classDef mine fill:#102030,stroke:#405060,color:#f0f1f2
  classDef main fill:#112233,stroke:#445566,color:#ddeeff
  classDef blue fill:#223344,stroke:#556677,color:#eeddcc
  a --> b:::mine
  b --> c:::main
  state Big {
    d --> e
  }
  class Big blue
''', named(('b', ONE), ('c', TWO), ('Big', THREE))),
    'class': ('''classDiagram
  class Booking:::main {
    +hour
  }
  class Person:::blue {
    +name
  }
  class Room
  style Booking fill:#102030,stroke:#405060,color:#f0f1f2
  classDef blue fill:#112233,stroke:#445566,color:#ddeeff
  style Room fill:#223344,stroke:#556677,color:#eeddcc
''', named(('Booking', ONE), ('Person', TWO), ('Room', THREE))),
    'er': ('''erDiagram
  BOOKING:::main {
    int hour
  }
  PERSON:::blue {
    string name
  }
  ROOM {
    int size
  }
  style BOOKING fill:#102030,stroke:#405060,color:#f0f1f2
  classDef blue fill:#112233,stroke:#445566,color:#ddeeff
  style ROOM fill:#223344,stroke:#556677,color:#eeddcc
''', named(('BOOKING', ONE), ('PERSON', TWO), ('ROOM', THREE))),
}
# Colours for the whole diagram, which do not show. The names are those that Mermaid gives to its colours.
FOR_THE_WHOLE = '%%{init: ' + json.dumps({'themeVariables': dict.fromkeys(
    ('mainBkg', 'primaryColor', 'nodeBorder', 'lineColor', 'textColor', 'actorBkg', 'stateBkg', 'taskBkgColor', 'doneTaskBkgColor', 'critBkgColor',
     'rowOdd', 'rowEven', 'faceColor', 'fillType0', 'cScale0', 'cScale1', 'pie1', 'pie2', 'git0', 'git1', 'gitBranchLabel0'), '#ff0000')}) + '}%%\n'
# The advice of each chapter. In the page ":::main" stands in <code>, without the marks of a text around it.
ADVICE = {
    'diagram': ('Words smaller than 12.5 px are hard to read, on a phone above all.',
                'A drawing by hand that is at most 310 px wide needs no second one for a phone.'),
    'mermaid': ('A flowchart from top to bottom fits a phone better than one from left to right.',
                'A colour of your own does not follow the theme. Look at it in light and in dark, or take a mark such as :::main instead.',
                'Ask with a few words, because a diamond grows with them.'),
}
# Everything else for the whole diagram that Mermaid takes in its init line.
FOR_THE_WHOLE_TOO = {name: '%%{init: ' + json.dumps(what) + '}%%\n' for name, what in {
    'theme dark': {'theme': 'dark'}, 'theme forest': {'theme': 'forest'}, 'themeCSS': {'themeCSS': 'rect,path,circle,text{fill:#ff0000 !important;stroke:#ff0000 !important}'},
    'look handDrawn': {'look': 'handDrawn'}, 'darkMode': {'darkMode': True}}.items()}
DAY = lambda n: (datetime.date.today() + datetime.timedelta(n)).isoformat()
OTHER = {
    # Mermaid draws a line where today is.
    'today': 'gantt\n  dateFormat YYYY-MM-DD\n  section Build\n  Finished :done, a, %s, 5d\n  Later : b, %s, 8d\n' % (DAY(-9), DAY(-4)),
    # Kinds that nobody promises a look for. Mermaid has a class "main" of its own in the first one.
    'quadrant': 'quadrantChart\n  title Reach\n  x-axis Low --> High\n  y-axis Few --> Many\n  quadrant-1 First\n  quadrant-2 Second\n  Laundry: [0.3, 0.6]\n  Bikes: [0.7, 0.2]\n',
    'timeline': 'timeline\n  title A year\n  section Spring\n  2024 : Laundry : Bikes\n  2025 : Sauna\n  section Autumn\n  2026 : Guests : Mail\n  2027 : Doors\n',
    'timeline without sections': 'timeline\n  title Years\n' + ''.join('  %d : Hours\n' % y for y in range(2020, 2027)),
    'packet': 'packet-beta\n  title A packet\n  0-15: "From"\n  16-31: "To"\n  32-63: "Number"\n',
    'block': 'block-beta\n  columns 2\n  a["One"] b["Two"]\n  c["Three"] d["Four"]\n  a --> d\n',
    'architecture': 'architecture-beta\n  group api(cloud)[API]\n  service db(database)[Database] in api\n  service s(server)[Server] in api\n  db:L -- R:s\n',
    'requirement': 'requirementDiagram\n  requirement r1 {\n    id: 1\n    text: must hold\n    risk: high\n    verifymethod: test\n  }\n  element e1 {\n    type: sim\n  }\n  e1 - satisfies -> r1\n',
    'ishikawa': 'ishikawa-beta\n  Late\n    People\n      Ill\n    Tools\n      Old\n',
    'wardley': 'wardley-beta\ntitle Tea\nanchor Business [0.95, 0.63]\ncomponent Cup [0.79, 0.61]\ncomponent Tea [0.63, 0.81]\nBusiness -> Cup\nCup -> Tea\n',
    'zenuml': 'zenuml\n  title Order\n  Anna->Erik: hello\n  Erik->Anna: hi\n',
    'agentflow': 'agentflow\n  a["Plan"] --> b["Do"]\n',
    'swimlane': 'swimlane-beta LR\n  subgraph A["Anna"]\n    a["Ask"]\n  end\n  subgraph B["Erik"]\n    b["Agree"]\n  end\n  a --> b\n',
    'short boxes': 'flowchart TB\n  A["Yes"] --> B["No"]\n',
    'short states': 'stateDiagram-v2\n  on --> off\n',
}
WITHOUT_A_LOOK = ('quadrant', 'timeline', 'timeline without sections', 'packet', 'block', 'architecture', 'requirement', 'ishikawa', 'wardley', 'zenuml', 'agentflow', 'swimlane')
# The fourteen kinds that have Mermaid's own colours in dark. Nobody could read them there with the names of the Design System, or see
# all of them. In light they look as they always did. So they are drawn again when light and dark change.
OWN_DARK = {
    'c4': 'C4Context\n  title House\n  Enterprise_Boundary(e, "House") {\n    Person(a, "Anna", "asks")\n    System(b, "Bookings", "keeps")\n  }\n  Rel(a, b, "uses", "web")\n',
    'c4, container': 'C4Container\n  Person(a, "Anna", "asks")\n  Container(b, "Page", "web", "shows")\n  ContainerDb(d, "Hours", "sql", "keeps")\n  Rel(a, b, "uses")\n',
    'cynefin': 'cynefin-beta\n  title Field\n  clear\n    "Known"\n  complicated\n    "Ask"\n  complex\n    "Unknown"\n  chaotic\n    "Fire"\n',
    'eventmodeling': 'eventmodeling\n\ntf 01 ui CartUI\ntf 02 cmd AddItem\ntf 03 evt ItemAdded\ntf 04 rmo Items\n',
    'json': 'json\n{"a": 1, "b": ["x", true], "c": {"d": null}}\n',
    'yaml': 'yaml\na: 1\nb:\n  - x\n  - y\n',
    'railroad': 'railroad-beta\n  rule = sequence(terminal("ask"), nonterminal("hour")) ;\n',
    'railroad, ebnf': 'railroad-ebnf\nrule = "a", ["b"], { digit };\ndigit = "0" | "1";\n',
    'railroad, abnf': 'railroad-abnf\nrule = "a" "b" ;\n',
    'railroad, peg': 'railroad-peg\nrule <- "a" "b"* ;\n',
    'treeView': 'treeView-beta\n  "src"\n    "a.py"\n    "b.py"\n',
    'usecase': 'usecase\n  actor Anna\n  Anna --> Swap\n',
    'venn': 'venn-beta\n  title Sets\n  set A["Alpha"]\n  set B["Beta"]\n  union A,B["Both"]\n',
    'xychart': 'xychart-beta\n  title "Hours"\n  x-axis [jan, feb, mar]\n  y-axis "Hours" 0 --> 10\n  bar [5, 6, 7]\n  line [5, 6, 7]\n',
    'kanban': 'kanban\n' + ''.join('  c%d[%s]\n    t%d[Card %d]\n' % (i, name, i, i) for i, name in enumerate(('To do', 'At work', 'Done', 'Later', 'Fifth', 'Sixth', 'Seventh'))),
    'treemap': 'treemap-beta\n' + ''.join('"%s"\n  "%s a": 30\n  "%s b": 20\n' % (n, n, n) for n in ('House', 'Garden', 'Street', 'Roof', 'Cellar', 'Yard')),
    'sankey': 'sankey-beta\n\nLaundry,Guests,10\nLaundry,Garden,5\n',
    'radar': 'radar-beta\n  axis a["One"], b["Two"], c["Three"]\n  curve x["X"]{3,4,5}\n  curve y["Y"]{1,2,5}\n',
}
# These have more of Mermaid's own colours in light than of ours, and the person wants them to stay just so.
KEPT_IN_LIGHT = ('treemap', 'kanban', 'radar', 'xychart', 'sankey')
# In light, Mermaid writes a few words of these pale, with and without the look of Loom.
PALE_IN_LIGHT = ('c4, container', 'venn')
# Everything that a text can say about the colours of its whole diagram, in its first line and in its front matter.
SAYS = {'theme': 'forest', 'darkMode': False, 'look': 'handDrawn', 'themeCSS': 'rect,path,circle,text{fill:#ff0000 !important;stroke:#ff0000 !important}',
        'themeVariables': dict.fromkeys(('background', 'mainBkg', 'primaryColor', 'primaryTextColor', 'textColor', 'lineColor', 'nodeBorder'), '#ff0000'), 'output': {'cssVariables': True}}
SAID = {'in its first line': '%%{init: ' + json.dumps(SAYS) + '}%%\n', 'in its front matter': '---\nconfig: ' + json.dumps(SAYS) + '\n---\n'}
# Every shape that a box of a flowchart can have, by its short name. One more, "anchor", draws nothing.
SHAPES = ('rect rounded stadium fr-rect cyl lin-cyl circle dbl-circ diam hex odd text sm-circ f-circ fr-circ fork hourglass bolt cross-circ choice lean-r lean-l '
          'trap-b trap-t notch-rect notch-pent lin-rect div-rect win-pane tag-rect st-rect tri flip-tri sl-rect delay h-cyl curv-trap bow-rect doc tag-doc lin-doc '
          'docs flag brace brace-r braces datastore folder bucket console browser person bang cloud').split()
# All of them, without a mark and with each. The name of each box is its shape.
SHAPED = {mark: 'flowchart LR\n' + ''.join('  %s@{shape: %s, label: "%s"}\n' % (s, s, s) for s in SHAPES) + ('  class %s %s\n' % (','.join(SHAPES), mark) if mark != 'plain' else '')
          for mark in ('plain', *EACH)}
def linked(text, *boxes):
    """The same text, where each of these boxes has a link, written in one of the ways that its kind has."""
    ways = {'class': ('click %s href "https://example.org"', 'link %s "https://example.org" "a tip"'), 'state': ('click %s "https://example.org" "a tip"', 'click %s href "https://example.org"')
            }.get(re.match(r'class|state|', text)[0], ('click %s "https://example.org"', 'click %s href "https://example.org" "a tip" _blank'))
    return text + ''.join('  %s\n' % ways[n % 2] % box for n, box in enumerate(boxes))
# Each text without links, by its place in AT, and the names of its boxes that get one.
LINKED = {**{('shaped', mark): SHAPES for mark in SHAPED}, ('more', 'flowchart, folded groups'): ['g', 'h'], ('more', 'flowchart, marks without a frame'): SHAPES,
          ('more', 'state, boxes without a frame'): ['A', 'B', 'C'], ('more', 'class, boxes without a frame'): ['A', 'B'], **{('marked', kind): [m.title() for m in ('plain', *EACH)] for kind in ('state', 'class')},
          ('groups', 'flowchart'): [name for c in COLOURS for name in (c.title(), 'in' + c)], ('groups', 'state'): [name for c in COLOURS for name in (c.title(), 'a' + c)],
          **{('own', name): boxes.split() for name, boxes in {'flowchart': 'A B C H', 'flowchart, on boxes with a mark': 'A B C D E F G', 'flowchart, classes called like a mark': 'A B C D',
                                                              'flowchart, on groups with a mark': 'A B H G',
                                                              'flowchart, on a stack, a data store and a window': 'A B C D E', 'state': 'a b c d e Big', 'class': 'Booking Person Room'}.items()}}
def of_that(which, name):
    return {'shaped': SHAPED, 'more': MORE, 'marked': MARKED, 'groups': GROUPS, 'own': {k: text for k, (text, _) in OWN.items()}}[which][name]
# A gantt with weekends that are free. Of each sort of task one has a link and one has none, once with its words inside of the bar and once
# beside it. The name of a task with a link begins with l, and that of a vertical line with v.
SORTS = ('', 'active, ', 'done, ', 'crit, ', 'crit, active, ', 'crit, done, ', 'milestone, ', 'done, milestone, ', 'crit, milestone, ', 'active, milestone, ')
WORK = [(link + where[0] + str(n), '%s %s %d' % (where, 'with a link and a long name' if link == 'l' else 'without one, also long', n), sort, 5 + n % 7, 0 if 'milestone' in sort else days)
        for where, days in (('inside', 14), ('beside', 1)) for n, sort in enumerate(SORTS) for link in 'lp' if where == 'beside' or 'milestone' not in sort]
GANTT = 'gantt\n  title The work\n  dateFormat YYYY-MM-DD\n  excludes weekends\n  section Build\n' + ''.join(
    '%s  %s :%s%s, 2026-01-%02d, %dd\n' % ('  section Ship\n' if id == 'lb0' else '', words, sort, id, day, days) for id, words, sort, day, days in WORK) + '''  section Days
  First guests :vert, v1, 2026-01-08, 0d
  Opening day :crit, vert, v2, 2026-01-14, 0d
  Last day :vert, vl, 2026-01-21, 0d
'''
# What has one of the ten looks. The first five stand in a document, too.
TEN = {
    'flowchart': linked('''flowchart LR
  a(["Start"]) --> b[("Bookings")] --> c@{shape: datastore, label: "Hours"} --> d@{shape: fork}
  d --> e@{shape: docs, label: "Rules"} --> f@{shape: browser, label: "Page"} --> g(["End"])
  h["Swap"]:::main --> i(["Later"]):::planned
  class c out
  class e blue
  class f main
''', 'a', 'c', 'f', 'h', 'i'),
    'state': linked('''stateDiagram-v2
  state split <<fork>>
  state meet <<join>>
  state marked <<join>>
  [*] --> split
  split --> Wash
  split --> Dry:::main
  Wash --> meet
  Dry --> meet
  meet --> marked
  class marked blue
''', 'Wash', 'Dry'),
    'class': linked('classDiagram\n  class Booking:::main {\n    +hour\n  }\n  class Person\n  Booking --> Person\n', 'Booking', 'Person'),
    'mindmap': 'mindmap\n  House\n    Laundry\n      Hours\n    Bikes\n',
    'gantt': GANTT + ''.join('  click %s href "https://example.org"\n' % id for id, *_ in WORK if id[0] == 'l' and id != 'li0') + '  click li0 call go()\n  click vl href "https://example.org"\n',
    'gantt without a link': GANTT,
    'gantt, single free days': 'gantt\n  dateFormat YYYY-MM-DD\n  excludes 2026-01-07, 2026-01-08, sunday\n  includes 2026-01-11\n  section Build\n  Wash :done, a, 2026-01-05, 1d\n  A long name for one day :b, 2026-01-06, 1d\n  Dry :active, c, 2026-01-09, 9d\n',
    'mindmap, only a root': 'mindmap\n  House\n',
    'mindmap, a long root': 'mindmap\n  The house and all that belongs to it, with a name that needs many lines\n    Laundry\n',
    'pills': 'flowchart TB\n  a([Start]) --> b@{shape: stadium, label: "End"}\n  c@{shape: pill, label: "Pause"} --> d(["A start with so many words that they need more than one line"])\n  subgraph H["The house"]\n    e([In a group])\n  end\n  x[Box] --> y(Round)\n  f(["Flat"]) --> g(["Own"])\n  z[Flat box]\n  style f stroke:none\n  style g fill:#112233,stroke:#445566,color:#ddeeff\n  style z stroke:none\n',
    'pills in a block diagram': 'block\n  columns 2\n  a(["Start"]) x["Box"]\n  y("Round") b(["End"])\n',
    'pills in a swimlane': 'swimlane-beta LR\n  subgraph A["Anna"]\n    a(["Start"]) --> x["Box"]\n  end\n  subgraph B["Erik"]\n    y("Round") --> b(["End"])\n  end\n  x --> y\n',
    'bars': 'flowchart TB\n  a@{shape: fork} --> b@{shape: join}\n  b --> c@{shape: fork}\n  class c out\n',
    'bars, from left to right': 'stateDiagram-v2\n  direction LR\n  state a <<fork>>\n  state b <<join>>\n  [*] --> a\n  a --> One\n  a --> Two\n  One --> b\n  Two --> b\n  b --> [*]\n',
    'stores': 'flowchart LR\n  a@{shape: datastore, label: "Hours"} --> b@{shape: data-store, label: "A store with so many words that they need more than one line"}\n  c@{shape: datastore, label: "Own"}\n  style c fill:#112233,stroke:#445566,color:#ddeeff\n',
}
# In each of these texts, the boxes that are pills, bars and data stores. The others are none.
PILLS = {'flowchart': 'agi', 'pills': 'abcdefg', 'pills in a block diagram': 'ab', 'pills in a swimlane': 'ab'}
BARS = {'flowchart': ['d'], 'state': ['split', 'meet', 'marked'], 'bars': ['a', 'b', 'c'], 'bars, from left to right': ['a', 'b']}
STORES = {'flowchart': ['c'], 'stores': ['a', 'b', 'c']}
# Flows that begin with a dot and end with a ring, as the page says it: the text, its starts and its ends. The last text names the shape in each other way.
DOTS = {
    'flowchart': ('''flowchart TB
  S@{shape: sm-circ, label: " "} --> A["Ask"] --> Q{"Do both agree?"}
  Q -->|"yes"| E@{shape: fr-circ, label: " "}
  Q -->|"no"| B["Keep the hours"] --> F@{shape: fr-circ, label: " "}
''', 'S', 'EF'),
    'in a group, beside marks': ('''flowchart LR
  subgraph H["The house"]
    S@{shape: sm-circ, label: " "} --> A["Ask"]:::done --> B["Wait"]:::you
    T@{shape: sm-circ, label: " "} --> B
  end
  B --> E@{shape: fr-circ, label: " "}
''', 'ST', 'E'),
    'other names of the shapes': ('''flowchart LR
  S@{shape: start, label: " "} --> A["Ask"] --> E@{shape: stop, label: " "}
  T@{shape: small-circle} --> A --> F@{shape: framed-circle}
''', 'ST', 'EF'),
}
# What the flows of the documents draw since a pill and a diamond that decides nothing are gone: the names of ends, of starts, and of plain boxes.
ENDS = {'research/what-a-thread-is.md': ['deliver'], 'research/workflow-as-a-graph.md': ['abandon', 'deliver', 'deliver']}
STARTS = {'research/workflow-as-a-graph.md': ['the question']}
NO_DECISION = {'docs/identity-and-the-gateway.md': 'Gateway', 'research/identity.md': 'Outside door'}
# More of what each kind can have, for test_diagrams_before.json.
MORE = {
    'flowchart': '''---
title: The way
---
flowchart TB
  a[Box] --> b(Round) --> d[[Sub]] --> e[(Store)] --> f((Circle))
  g(((Double))) -- word --> h{Choice} -.-> i{{Hex}} ==> j[/In/] --- k[\\Out\\] --o l>Flag]
  m[/Trap\\] --x n[\\Trap/] <--> o["`This **is** bold
and _this_ is not`"] --> p["One<br/>two"]
  subgraph A[Outer]
    subgraph B[Inner]
      q --> r
    end
  end
  B --> a
  s@{icon: "x:y", form: "rounded", label: "Icon"}
  t@{icon: "x:y", form: "circle", label: "Icon"}
  u@{icon: "x:y", form: "square", label: "Icon"}
''',
    'sequence': '''sequenceDiagram
  title The way
  actor A as Anna
  participant B as Page
  participant C@{ "type": "boundary" }
  participant D@{ "type": "control" }
  participant E@{ "type": "entity" }
  participant F@{ "type": "database" }
  participant G@{ "type": "collections" }
  participant H@{ "type": "queue" }
  link B: Wiki @ https://example.org/b
  A->>+B: Ask
  B-->>-A: Answer
  C-)D: Later
  E-xF: Lost
  G->H: plain
  Note right of H: Right
  opt maybe
    A->>B: Three
  end
  par first
    A->>B: Four
  and second
    A->>B: Five
  end
  critical must
    A->>B: Six
  option late
    A->>B: Seven
  end
  break stop
    A->>B: Eight
  end
  create participant I
  A->>I: New
  destroy I
  A-xI: Gone
''',
    'state': '''---
title: States
---
stateDiagram-v2
  [*] --> A
  state "Long name" as A
  A --> C : word
  state C <<choice>>
  C --> Big
  state Big {
    [*] --> one
    one --> [*]
    --
    [*] --> three
  }
  Big --> [*]
  A : a line of text
  note left of A : A note
''',
    'class': '''---
title: Classes
---
classDiagram
  class Animal {
    <<abstract>>
    +String name
    #int age$
    +run()* void
  }
  Animal <|-- Dog : is
  Animal "1" *-- "many" Leg : has
  Dog o-- Bone
  Dog ..> Air
  Dog ..|> Bark
  Dog ()-- lolly
  namespace Zoo {
    class Cage
  }
  note "A free note"
''',
    'er': '''---
title: Tables
---
erDiagram
  GUEST ||--o{ BOOKING : makes
  BOOKING }|..|{ HOUR : has
  GUEST {
    int id PK "the key"
    string name UK
    int room FK
  }
  p[Person] {
    string first PK, FK
  }
  p |o--o| GUEST : is
''',
    'mindmap': 'mindmap\n  r[Root]\n    a[Square]\n      a1(Round)\n    b)Cloud(\n      b1))Bang((\n    c((Circle))\n    d{{Hex}}\n    e\n      f\n        g\n',
    'git': '''---
title: Branches
---
gitGraph TB:
  commit id: "one" tag: "v1"
  branch dev
  commit id: "two" type: HIGHLIGHT
  commit id: "three" type: REVERSE
  checkout main
  merge dev id: "four" type: HIGHLIGHT
''',
}
# Texts that take the frame of their boxes away, or name corners of their own. Mermaid writes them as it writes a data store or a pill.
FLAT = '  classDef flat stroke:none\n'
MORE |= {
    'flowchart, boxes without a frame': SHAPED['plain'] + FLAT + '  class %s flat\n' % ','.join(SHAPES),
    'flowchart, marks without a frame': SHAPED['main'] + FLAT + '  class %s flat\n' % ','.join(SHAPES),
    'flowchart, corners of its own': 'flowchart LR\n  a[Box] --> b(Round) --> c[[Sub]] --> d@{shape: browser, label: "Page"}\n  classDef own rx:20,ry:20\n  class a,b,c,d own\n',
    # A group that is folded up is a box and a group at once.
    'flowchart, folded groups': """flowchart LR
  subgraph g [Folded]
    a --> b
  end
  subgraph h [Marked]
    c --> d
  end
  subgraph i [Open]
    e --> f
  end
  g@{view: collapsed}
  h@{view: collapsed}
  g --> h --> i
  class h main
""",
    'state, boxes without a frame': 'stateDiagram-v2\n  [*] --> A\n  A --> B:::main\n  state Big {\n    C --> D\n  }\n  B --> Big\n' + FLAT + '  class A,B,C,Big flat\n',
    'class, boxes without a frame': 'classDiagram\n  class A {\n    +int x\n  }\n  class B:::main\n  A --> B\n' + FLAT + '  cssClass "A,B" flat\n',
    'er, boxes without a frame': 'erDiagram\n  A ||--o{ B : has\n  A {\n    int id PK\n  }\n' + FLAT + '  class A,B flat\n  class B main\n',
    'block, boxes without a frame': 'block\n  columns 3\n  a["Box"] b("Round") c[["Sub"]] d(("Circle"))\n' + FLAT + '  class a,b,c,d flat\n  class d main\n',
}
# Everything that test_diagrams_before.json has, by its place in AT.
BEFORE = [*(('kind', k) for k in KINDS), *(('more', k) for k in MORE), *(('other', k) for k in WITHOUT_A_LOOK), ('shaped', 'plain'), ('ten', 'gantt')]
# What nobody can draw.
WITH_A_MISTAKE = 'flowchart TB\n  A["One" --> --> B]]'
OWN_DARK_WITH_A_MISTAKE = 'json\n{"a": '
# What stands on a page where light and dark change: each of these kinds, one that is never drawn again, and one that nobody can draw.
CHANGING = {**OWN_DARK, 'flowchart': FLOWCHART, 'mistake': OWN_DARK_WITH_A_MISTAKE}
# What loomMermaid.how is asked for. First what has Mermaid's own dark: also a text that begins with something else than its kind, and a
# kind that this version of Mermaid does not have.
ASKED_OWN = {**OWN_DARK, 'c4, component': 'C4Component\n  Component(b, "Login")\n', 'c4, dynamic': 'C4Dynamic\n  Person(a, "Anna")\n', 'c4, deployment': 'C4Deployment\n  Person(a, "Anna")\n', 'c4-beta': 'c4-beta\n',
             'treeView, not beta': 'treeView\n  "src"\n', 'json, after empty lines': '\n\n  json\n{"a": 1}\n', 'json, after a comment': '%% the hours\njson\n{"a": 1}\n', 'json, after a title': '---\ntitle: The hours\n---\njson\n{"a": 1}\n',
             **{'json, which says something ' + where: said + OWN_DARK['json'] for where, said in SAID.items()}, 'json, with a mistake': OWN_DARK_WITH_A_MISTAKE, 'a later kind': 'later\n  a\n',
             'xychart, not beta': 'xychart\n  x-axis [a, b]\n  bar [1, 2]\n', 'sankey, not beta': 'sankey\n\nA,B,1\n', 'treemap, after a title': '---\ntitle: All\n---\n' + OWN_DARK['treemap']}
ASKED_OTHER = {**KINDS, **{k: OTHER[k] for k in WITHOUT_A_LOOK}, 'graph': 'graph TD\n  a --> b\n', 'flowchart-elk': 'flowchart-elk TD\n  a --> b\n', 'state, the first version': 'stateDiagram\n  a --> b\n',
               'class, version 2': 'classDiagram-v2\n  class A\n', 'flowchart, after a title': '---\ntitle: json\n---\nflowchart TB\n  json --> yaml\n', 'flowchart, after a comment': '%% json\nflowchart TB\n  a --> b\n', 'a flowchart with a mistake': WITH_A_MISTAKE}
# What the color-scheme of the root of a page can be, and what the page then is: light, dark, or as the computer.
SCHEMES = {'light': 'light', 'dark': 'dark', 'only light': 'light', 'only dark': 'dark', 'light dark': '', 'dark light': ''}
# What is no diagram.
NONE = ['', ' \n', 'nonsense here', '---\n', '%%{init: {', '{}', None, 5, {}]


def by_hand():
    """Drawings that use only the names of the plan: each box and store with each mark and each colour, each arrow, and each card of a map."""
    shapes = {'box': '<rect class="box" width="140" height="56"%s/>',
              'store': '<path class="store" d="M0 8a70 8 0 0 1 140 0v46a70 8 0 0 1-140 0zM0 8a70 8 0 0 0 140 0"%s/>'}
    words = '<text class="name" x="70" y="25">Name</text><text class="more" x="70" y="42">more</text>'
    out = []
    for kind, shape in shapes.items():
        for mark in ['', *(' data-is="%s"' % m for m in (*MARKS, *AT_REST)), *(' data-colour="%s"' % c for c in COLOURS)]:
            name = (kind + ' ' + mark.partition('"')[2].rstrip('"')).strip()
            out.append('<g data-test="%s">%s%s</g>' % (name, shape % mark, words))
    for mark in ('', 'on', 'later'):
        out.append('<g data-test="%s"><path class="wire" d="M0 0H90"%s/></g>' % (('wire ' + mark).strip(), ' data-is="%s"' % mark if mark else ''))
    cards = ''.join('<%s class="box" data-card="%s"%s><b class="name">Name</b><span class="more">more</span></%s>' % (tag, (kind + ' ' + mark).strip(), ' data-%s="%s"' % ('colour' if mark in COLOURS else 'is', mark) if mark else '', tag.split()[0])
                    for kind, tag in CARDS.items() for mark in ('', *MARKS, *AT_REST, *COLOURS))
    drawing = '<svg class="drawing%s" id="%s" width="%d" height="60" viewBox="0 0 %d 60">%s</svg>'
    return ('<svg class="drawing" width="300" height="100" viewBox="0 0 300 100"><defs><marker id="one-tip"><path data-part="tip" class="tip" d="M0 0 8 4 0 8z"/></marker></defs>'.join(['<figure class="diagram">', ''])
            + '<rect data-part="group" class="group" width="200" height="90"/><rect data-part="box" class="box" width="90" height="40"/><path data-part="wire" class="wire" marker-end="url(#one-tip)" d="M0 50H90"/>'
              '<text data-part="group-name" class="group-name" x="10" y="80">Group</text><text data-part="word" class="word" x="250" y="50">asks</text><text data-part="word on a group" class="word" data-on="group" x="100" y="60">agrees</text></svg></figure>'
            + '<div id="room"><figure class="diagram">%s</figure>' % drawing % ('', 'alone', 300, 300, ''.join(out))
            + '<figure class="diagram">%s%s</figure>' % (drawing % ('', 'wide', 760, 760, ''), drawing % (' tall', 'tall', 310, 310, '')) + '</div>'
            + '<figure class="diagram"><div class="map">%s<svg></svg></div></figure>' % cards
            + ''.join('<div style="%s;gap:16px" data-parent="%s">%s</div>' % ('display:flex' if name == 'row' else 'display:grid;grid-template-columns:1fr 1fr', name, 2 * (
                ('<div>%s</div>' if 'wrapped' in name else '%s') % '<figure class="diagram">%s%s</figure>' % (drawing % ('', '', 760, 760, ''), drawing % (' tall', '', 310, 310, '')))) for name in BESIDE))


PAGE = '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Test</title>%s</head><body>%s</body></html>'


def the_map():
    """The HTML of the map of cards that the chapter "Diagram" gives to copy, with its script."""
    chapter = re.search(r'<section[^>]*id="diagram".*?</section>', (design_system.HOME / 'index.html').read_text(), re.S)[0]
    copies = [html.unescape(t) for t in re.findall(r'<pre[^>]*>(.*?)</pre>', chapter, re.S)]
    return '\n'.join(t for t in copies if 'class="map"' in t or '<script' in t) if any('class="map"' in t for t in copies) else ''


def of_other_people():
    """Maps with other cards, drawn by the script that is copied. A row is a div, as in the map of the chapter."""
    script, tips = (re.findall(what, the_map(), re.S) for what in (r'<script\b.*?</script>', r'<svg\b.*?</svg>'))
    if not script or not tips:
        return ''
    names = ('Bookings', 'Calendar', 'Mail', 'Fees', 'Laundry', 'Caretaker')
    def card(id, name, after='', more='Two open questions', extra=''):
        return '<a class="box" href="#" id="%s"%s%s><b class="name">%s</b><span class="more">%s</span></a>' % (id, ' data-after="%s"' % after if after else '', extra, name, more)
    maps = {}
    for n in range(3, 7):
        maps['a row of %d' % n] = [[card('r%d-a' % n, 'Plan', extra=' data-done')], [card('r%d-%d' % (n, i), names[i], 'r%d-a' % n) for i in range(n)],
                                    [card('r%d-z' % n, 'Year', 'r%d-0 r%d-1' % (n, n))]]
    wide = ' style="flex:1 1 100%"'
    for order in ('a b', 'b a'):
        for name, extra in (('', ''), (', a wide card between', wide)):
            p = 's%d' % len(maps)
            maps['a row is skipped, "%s"%s' % (order, name)] = [[card(p + 'a', 'Bookings', extra=' data-done')], [card(p + 'b', 'Calendar', p + 'a', extra=extra)],
                                                                [card(p + 'c', 'Mail', ' '.join(p + one for one in order.split()))]]
    maps['a row that wraps is skipped'] = [[card('wa', 'Bookings', extra=' data-done')], [card('w%d' % i, names[i + 1], 'wa') for i in range(4)], [card('wc', 'Year', 'wa w0 w3')]]
    maps['a row is skipped beside others'] = [[card('ba', 'Bookings', extra=' data-done'), card('bb', 'Calendar')], [card('b%d' % i, names[i + 2], 'ba bb'[3 * (i % 2):][:2]) for i in range(3)],
                                              [card('bc', 'Year', 'ba b1'), card('bd', 'Sum', 'b2 bb')]]
    maps['arrows in a row, and on from there'] = [[card('na', 'Bookings', extra=' data-done'), card('nb', 'Calendar', 'na'), card('nc', 'Mail', 'nb')], [card('nd', 'Fees', 'nb nc'), card('ne', 'Year', 'na')]]
    maps['an arrow in a row past another card'] = [[card('oc', 'Mail', 'oa'), card('ob', 'Calendar'), card('oa', 'Bookings', extra=' data-done')], [card('od', 'Fees', 'oc ob')]]
    # A card is finished when its mark says so, and also when data-done does, or both. One that is stopped is not.
    maps['finished by its mark'] = [[card('fa', 'Bookings', extra=' data-is="done"'), card('fb', 'Calendar', extra=' data-is="stopped"')], [card('fc', 'Mail', 'fa'), card('fd', 'Fees', 'fb')],
                                    [card('fe', 'Year', 'fc', extra=' data-is="done" data-done'), card('ff', 'Sum', 'fd')], [card('fg', 'Laundry', 'fe ff')]]
    return ''.join('<div class="sheet"><figure class="diagram"><div class="map" data-test="%s">%s%s</div></figure></div>'
                   % (html.escape(name), re.sub(r'(\bid="|url\(#)([\w-]+)', r'\g<1>\g<2>-%d' % i, tips[0]), ''.join('<div>%s</div>' % ''.join(row) for row in rows))
                   for i, (name, rows) in enumerate(maps.items())) + ''.join(script)


def for_diagrams():
    """The part of loom.css on diagrams: (what stands before it, the part, what comes after it)."""
    css = (design_system.HOME / 'loom.css').read_text()
    start = css.index('/* ---------- diagram ---------- */')
    end = css.find('/* ----------', start + 10)
    return css[:start], css[start:end if end > 0 else len(css)], css[end:] if end > 0 else ''


def outside_of_a_diagram():
    """Every class of that part, on elements that do not stand in a diagram."""
    part = re.sub(r'/\*.*?\*/', '', for_diagrams()[1], flags=re.S)
    marks = [*(' data-is="%s"' % m for m in (*MARKS, *AT_REST, 'on', 'later')), *(' data-colour="%s"' % c for c in COLOURS), ' data-on="group"', '']
    names = sorted(set(re.findall(r'\.([a-zA-Z][\w-]*)', re.sub(r'\{[^{}]*\}', '{}', part))) - {'diagram'})
    shapes = ''.join('<g>%s<text class="name" x="9" y="20">Name</text><text class="more" x="9" y="40">more</text></g>' % shape % m for m in marks
                     for shape in ('<rect class="box" width="90" height="50"%s/>', '<path class="store" d="M0 0H90V50H0z"%s/>'))
    inside = ('<rect class="group" width="90" height="50"/><text class="group-name">Group</text>'
              + ''.join('<path class="wire" d="M0 0H90"%s/><text class="word"%s>word</text>' % (m, m) for m in marks) + '<path class="tip" d="M0 0 8 4 0 8z"/>')
    cards = ''.join('<div class="box"%s><b class="name">Name</b><span class="more">more</span></div>' % m for m in marks)
    return (''.join('<svg class="%s" width="900" height="60" viewBox="0 0 900 60">%s</svg>' % (c, shapes + inside) for c in ('drawing', 'drawing tall'))
            + '<div class="map"><svg class="none">%s</svg><div>%s</div></div>' % (inside, cards) + '<ul class="key">%s</ul>' % ''.join('<li%s>one</li>' % m for m in marks)
            + '<div class="drawn"><svg class="mermaid" width="90" height="50"></svg></div><pre class="mermaid">flowchart TB\n  A --> B</pre>'
            + ''.join('<div class="%s"%s>one</div>' % (n, m) for n in names for m in marks))


def browser():
    kept = pathlib.Path.home() / '.cache' / 'ms-playwright'
    found = [os.environ.get('CHROMIUM')] + [shutil.which(n) for n in ('chromium', 'chromium-browser', 'google-chrome')]
    found += [str(p) for p in sorted(kept.glob('chromium_headless_shell-*/*/chrome-headless-shell'))]
    for one in found:
        if one:
            return one
    raise RuntimeError('there is no Chromium. Name one with CHROMIUM=<its path>')


class Site(http.server.SimpleHTTPRequestHandler):
    """The built site below /site/, and beside it the pages that look at it."""
    said, mermaid, sources, plain, pipes, folder = queue.Queue(), b'', [], [], None, None

    def do_GET(self):
        path = self.path.partition('?')[0]
        script = lambda src: '<script src="%s"></script>' % src
        if path == '/look.html':
            self.give(PAGE % ('', script('/test_diagrams.js')), 'text/html')
        elif path in ('/tree.html', '/alone.html', '/how.html'):
            given = {'/tree.html': {'texts': self.sources, 'plain': self.plain}, '/alone.html': OWN_DARK,
                     '/how.html': {'texts': {**ASKED_OWN, **ASKED_OTHER}, 'schemes': [*SCHEMES], 'none': NONE, 'again': OWN_DARK['json'], 'other': FLOWCHART, 'plays': PLAYS}}[path]
            body = '<script type="application/json" id="texts">%s</script>' % json.dumps(given).replace('<', '\\u003c')
            loom = path != '/alone.html'
            self.give(PAGE % ('<link rel="stylesheet" href="/site/design-system/loom.css">' * loom,
                              body + script('/mermaid.min.js') + (script('/site/design-system/mermaid.js') + script('/site/design-system/state.js')) * loom + script('/test_diagrams.js')),
                      'text/html', {'Content-Security-Policy': POLICY})
        elif path == '/painted.html':
            self.give(PAGE % ('<link rel="stylesheet" href="/site/design-system/loom.css"><style>body{background:var(--surface)}</style>', script('/mermaid.min.js') + script('/site/design-system/mermaid.js')
                              + '<script type="application/json" id="texts">%s</script>' % json.dumps(OWN_DARK['sankey']) + script('/test_diagrams.js')), 'text/html')
        elif path.startswith('/computer/'):
            self.pipes.computer(path[len('/computer/'):])
            self.give('', 'text/plain')
        elif path.startswith('/picture/'):
            self.give(self.pipes.picture(*(float(n) for n in path.split('/')[2].split(','))), 'image/png')
        elif path == '/hand.html':
            self.give(PAGE % ('<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/site/design-system/loom.css">', by_hand()), 'text/html')
        elif path in ('/map.html', '/map-unknown.html'):
            # What somebody has who copies the map, and in the second one a card also comes after one that is not there.
            text = the_map()
            if path == '/map-unknown.html':
                text = re.sub(r'(data-after="[^"]*)"', r'\1 nobody"', text, count=1)
            self.give(PAGE % ('<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/site/design-system/loom.css">'
                              '<script>window.wrong=[];addEventListener("error",function(e){wrong.push(e.message)})</script>', text), 'text/html')
        elif path == '/maps.html':
            self.give(PAGE % ('<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/site/design-system/loom.css">'
                              '<script>window.wrong=[];addEventListener("error",function(e){wrong.push(e.message)})</script>', of_other_people()), 'text/html')
        elif path.startswith('/stateless/') and path.endswith('/state.js'):
            self.send_error(404)
        elif path in ('/site/design-system/copied-script.html', '/site/design-system/copied-script-changing.html', '/site/design-system/copied-script-marked.html', '/stateless/design-system/copied-script-marked.html'):
            # It stands beside mermaid.js, as the page that it is copied from.
            chapter = re.search(r'<section[^>]*id="mermaid".*?</section>', (design_system.HOME / 'index.html').read_text(), re.S)[0]
            given = ''.join(one for t in re.findall(r'<details.*?</details>', chapter, re.S) for one in re.findall(r'<script\b.*?</script>', html.unescape(t), re.S))
            self.give(PAGE % ('<link rel="stylesheet" href="loom.css"><script>window.wrong=[];addEventListener("error",function(e){wrong.push(e.message)});addEventListener("unhandledrejection",function(e){wrong.push(String(e.reason))})</script>',
                              ''.join('<pre class="mermaid">%s</pre>' % html.escape(t) for t in (CHANGING.values() if 'changing' in path else MARKED.values() if 'marked' in path else (KINDS['flowchart'], WITH_A_MISTAKE))) + given), 'text/html')
        elif path in ('/outside.html', '/outside-without.html'):
            sheet = '/site/design-system/loom.css' if path == '/outside.html' else '/site/design-system/without-diagrams.css'
            self.give(PAGE % ('<link rel="stylesheet" href="%s">' % sheet, outside_of_a_diagram()), 'text/html')
        elif path == '/site/design-system/without-diagrams.css':
            before, part, after = for_diagrams()
            self.give(before + ''.join(re.findall(r'^:root\{.*?^\}', part, re.S | re.M)) + after, 'text/css')
        elif path == '/test_diagrams.js':
            self.give((HERE / 'test_diagrams.js').read_text(), 'text/javascript')
        elif path == '/mermaid.min.js':
            self.give(self.mermaid, 'text/javascript')
        elif path.startswith('/site/'):
            self.path = self.path[len('/site'):]
            super().do_GET()
        elif path.startswith('/silent/') and path.endswith('.woff2'):
            threading.Event().wait(60)
        elif path.startswith('/refused/') and path.endswith('.woff2'):
            self.send_error(404)
        elif path.startswith(('/blocked/', '/broken/', '/silent/', '/refused/', '/changing/', '/marked/', '/stateless/')) and path.endswith('.html'):
            which, _, rest = path[1:].partition('/')
            text = (pathlib.Path(self.directory) / rest).read_text()
            if which in ('changing', 'marked', 'stateless'):
                # The chapter "Mermaid" with more diagrams at its end, each as the others stand there.
                more = ''.join('<div class="diagram"><pre class="mermaid">%s</pre></div>' % html.escape(t) for t in (CHANGING if which == 'changing' else MARKED).values())
                text = re.sub(r'(<section[^>]*id="mermaid".*?)(?=</section>)', lambda m: m[1] + more, text, count=1, flags=re.S)
            elif which == 'blocked':
                text = re.sub(r'src="https://[^"]*/mermaid@[^"]*"', 'src="/nothing.js"', text)
            elif which in ('silent', 'refused'):
                # The server of the letters does not answer, or says no. The page of the Design System has its letters beside it, and a document has them from Google.
                text = re.sub(r'<link[^>]*fonts\.googleapis\.com/css[^>]*>', '<style>@font-face{font-family:"IBM Plex Sans";font-weight:100 900;src:url(/%s/letters.woff2)}</style>' % which, text)
            else:
                text = re.sub(r'(<pre class="mermaid"[^>]*>).*?(?=</pre>)', lambda m: m[1] + html.escape(WITH_A_MISTAKE), text, count=1, flags=re.S)
            self.give(text, 'text/html')
        elif path.startswith(('/blocked/', '/broken/', '/silent/', '/refused/', '/changing/', '/marked/', '/stateless/')):
            self.path = '/' + path[1:].partition('/')[2]
            super().do_GET()
        else:
            self.send_error(404)

    def do_POST(self):
        self.said.put(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.give('', 'text/plain')

    def give(self, body, kind, more={}):
        body = body if isinstance(body, bytes) else body.encode()
        self.send_response(200)
        for k, v in {'Content-Type': kind + '; charset=utf-8', 'Content-Length': str(len(body)), **more}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class Pipes:
    """The two pipes through which a browser takes orders (--remote-debugging-pipe): to set its computer to light or dark, and to take a picture."""
    def __init__(self):
        self.theirs, to = os.pipe()
        back, self.answers = os.pipe()
        self.to, self.back, self.session, self.count, self.one = os.fdopen(to, 'wb', 0), os.fdopen(back, 'rb'), None, 0, threading.Lock()

    def ask(self, method, **what):
        self.count += 1
        self.to.write(json.dumps({'id': self.count, 'method': method, 'params': what, **({'sessionId': self.session} if self.session else {})}).encode() + b'\0')
        while True:
            said = b''.join(iter(lambda: self.back.read(1), b'\0'))
            if not said:
                raise RuntimeError('the browser is gone')
            said = json.loads(said)
            if said.get('id') == self.count:
                if 'error' in said:
                    raise RuntimeError('%s: %s' % (method, said['error']))
                return said['result']

    def page(self, method, **what):
        with self.one:
            if not self.session:
                page = next(t for t in self.ask('Target.getTargets')['targetInfos'] if t['url'].endswith('/look.html'))
                self.session = self.ask('Target.attachToTarget', targetId=page['targetId'], flatten=True)['sessionId']
            return self.ask(method, **what)

    def computer(self, mode):
        """Sets the computer to light or to dark for every page. '' is what it was at the start."""
        self.page('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': mode}])

    def picture(self, x, y, width, height):
        return base64.b64decode(self.page('Page.captureScreenshot', format='png', clip={'x': x, 'y': y, 'width': width, 'height': height, 'scale': 1})['data'])

    def close(self):
        self.to.close()
        self.back.close()


def look(port, computer):
    """What test_diagrams.js saw in a new browser, on a computer that is set to light or to dark."""
    (Site.folder / 'test-changing.json').write_text(json.dumps([{'page': page, 'at': at, 'count': count, 'steps': [{'name': name, 'does': does} for name, does, *_ in steps(computer)]} for page, (at, count, steps) in PAGES_THAT_CHANGE.items()]))
    pipes = Pipes()
    Site.pipes = pipes
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        # The browser reads its orders from 3 and answers to 4.
        run = subprocess.Popen(['sh', '-c', 'exec "$0" "$@" 3<&%d 4>&%d' % (pipes.theirs, pipes.answers), browser(), '--remote-debugging-pipe',
                                '--headless', '--no-sandbox', '--disable-gpu', '--no-first-run', '--hide-scrollbars', '--user-data-dir=' + profile, '--window-size=1400,1000',
                                '--blink-settings=preferredColorScheme=%d' % (computer == 'light'), 'http://127.0.0.1:%d/look.html' % port],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, pass_fds=(pipes.theirs, pipes.answers))
        os.close(pipes.theirs)
        os.close(pipes.answers)
        try:
            saw = Site.said.get(timeout=480)
        except queue.Empty:
            raise RuntimeError('the browser said nothing for 480 seconds') from None
        finally:
            run.kill()
            run.wait()
            pipes.close()
    if 'sorry' in saw:
        raise RuntimeError('the browser could not look at all: ' + saw['sorry'])
    return saw


def the_other(mode):
    return {'light': 'dark', 'dark': 'light'}[mode]


# What is done on each page where light and dark change, on a computer that is set to c: (name of the step, what is done, light or dark
# afterwards, the theme afterwards, whether light or dark has changed. None: there and back, so it may be drawn again or not).
def on_the_design_system(c):
    o, mode, theme = the_other(c), lambda m: ('press', '#modes [data-id="%s"]' % m), 'great-grey-owl'
    return [('at the start', [], c, theme, True),
            ('the computer changes', [('computer', o)], o, theme, True),
            ('the computer changes back', [('computer', c)], c, theme, True),
            ('what shows already is picked', [mode(c)], c, theme, False),
            ('the other one is picked', [mode(o)], o, theme, True),
            ('another theme is picked', [('press', '#themes [data-id="forest"]')], o, 'forest', False),
            ('the computer changes while one is picked', [('computer', o), ('computer', c)], o, 'forest', False),
            ('there and back', [mode(c), mode(o)], o, 'forest', None),
            ('there, back and there', [mode(c), mode(o), mode(c)], c, 'forest', True),
            ('another theme is picked again', [('press', '#themes [data-id="blue-green"]')], c, 'blue-green', False),
            ('as the computer is picked', [mode('computer')], c, 'blue-green', False)]


def on_a_document(c):
    o, switch = the_other(c), ('press', '.theme-switch')
    return [('at the start', [], c, 'forest', True),
            ('the computer changes', [('computer', o)], o, 'forest', True),
            ('the computer changes back', [('computer', c)], c, 'forest', True),
            ('the switch is pressed', [switch], o, 'forest', True),
            ('the computer changes after that', [('computer', o), ('computer', c)], o, 'forest', False),
            ('the switch is pressed again', [switch], c, 'forest', True),
            ('there and back', [switch, switch], c, 'forest', None),
            ('there, back and there', [switch, switch, switch], o, 'forest', True)]


def with_the_copied_script(c):
    o, theme = the_other(c), 'great-grey-owl'
    return [('at the start', [], c, theme, True),
            ('the computer changes', [('computer', o)], o, theme, True),
            ('the computer changes back', [('computer', c)], c, theme, True),
            ('the root says the other one', [('root', 'mode', o)], o, theme, True),
            ('the root says another theme', [('root', 'theme', 'tawny-owl')], o, 'tawny-owl', False),
            ('there and back', [('root', 'mode', c), ('root', 'mode', o)], o, 'tawny-owl', None),
            ('the root says nothing any more', [('root', 'mode', '')], c, 'tawny-owl', True)]


# Each page: where it is, how many of its diagrams can be drawn, and its steps. setUpModule adds those that the chapter has already.
PAGES_THAT_CHANGE = {
    'the page of the Design System': ('/changing/design-system/index.html', len(CHANGING) - 1, on_the_design_system),
    'a document': ('/site/documents/changing.html', len(CHANGING) - 1, on_a_document),
    'a page with the script to copy': ('/site/design-system/copied-script-changing.html', len(CHANGING) - 1, with_the_copied_script)}
# How loomMermaid.draw is tried: the text (one with Mermaid's own dark, or another one), how long each drawing takes, which one fails, and
# what happens. The page is light at the start, or dark, or as the computer.
def play(name, does, text='again', ms=20, mode='light', fails=0):
    return {'name': name, 'text': text, 'ms': ms, 'mode': mode, 'fails': fails, 'does': does}
SOON = ('wait', 200)
PLAYS = [
    play('light and dark change', [SOON, ('mode', 'dark'), SOON, ('mode', 'dark'), SOON, ('mode', 'light'), SOON]),
    play('a kind that follows by itself', [SOON, ('mode', 'dark'), SOON, ('mode', 'light'), SOON], text='other'),
    play('the theme changes, in dark', [SOON, ('theme', 'forest'), SOON, ('theme', 'tawny-owl'), SOON], mode='dark'),
    play('the computer changes', [SOON, ('computer', 'light'), SOON, ('computer', 'dark'), SOON, ('computer', 'light'), SOON, ('computer', '')], mode=''),
    play('the computer changes while light is picked', [SOON, ('computer', 'light'), SOON, ('computer', 'dark'), SOON, ('computer', '')]),
    play('a change while the first drawing is made', [('wait', 50), ('mode', 'dark'), ('wait', 1000)], ms=300),
    play('there and back while it is drawn', [('wait', 500), ('mode', 'dark'), ('wait', 50), ('mode', 'light'), ('wait', 1200)], ms=300),
    play('there, back and there while it is drawn', [('wait', 500), ('mode', 'dark'), ('wait', 50), ('mode', 'light'), ('wait', 50), ('mode', 'dark'), ('wait', 1500)], ms=300),
    play('there and back in one go', [SOON, ('mode', 'dark'), ('mode', 'light'), ('wait', 300)]),
    play('the first drawing fails', [SOON, ('mode', 'dark'), SOON], fails=1),
    play('the second drawing fails', [SOON, ('mode', 'dark'), SOON, ('mode', 'light'), SOON], fails=2),
]


# The pages that show the marks of the states, beside the one with trees of its own and the document with every mark. The second list is
# the same without state.js.
WITH_STATES = {'the page of the Design System': '/marked/design-system/index.html', 'a page with the script to copy': '/site/design-system/copied-script-marked.html'}
WITHOUT_STATE_JS = {'the page of the Design System': '/stateless/design-system/index.html', 'a page with the script to copy': '/stateless/design-system/copied-script-marked.html',
                    'a document': '/stateless/documents/every-mark.html'}


def setUpModule():
    global SAW, NAMES, AT, PAGE_TEXTS, DOCUMENTS
    # Otherwise the browser would draw such a theme in the colours of Great grey owl, and each test would break and not say why.
    missing = set(THEMES) - {theme for theme, mode in design_system.forms((design_system.HOME / 'loom.css').read_text())}
    assert not missing, 'loom.css has no theme "%s"' % '", "'.join(sorted(missing))
    folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    unittest.addModuleCleanup(folder.cleanup)
    out = pathlib.Path(folder.name) / 'site'
    with contextlib.redirect_stdout(io.StringIO()):
        build.build(out)
    with urllib.request.urlopen(MERMAID, timeout=60) as got:
        Site.mermaid = got.read()
    documents = []
    # The documents of the site with a diagram: where each is made from, and the numbers of its texts among all of them.
    DOCUMENTS = {}
    Site.sources = [FLOWCHART]
    for d in build.document_list():
        texts = re.findall(r'^```mermaid\n(.*?)^```', (build.ROOT / d['source']).read_text(), re.S | re.M)
        if texts:
            documents.append({'at': '/site/' + d['target'], 'first': len(Site.sources), 'count': len(texts)})
            DOCUMENTS[d['source']] = range(len(Site.sources), len(Site.sources) + len(texts))
            Site.sources += texts
    def take(paper):
        # The page names the file that it is made from. The path of a temporary folder can be so long that it makes the page wider than a phone.
        made = pathlib.Path(folder.name) / 'beside/documents' / (paper.stem + '.html')
        (out / 'documents' / made.name).write_text(made.read_text().replace(str(paper), paper.name))
    # Three documents that nobody sees but these tests: one with every kind, one with every mark, and one with the ten looks. The site makes a page of each as of every other.
    for name, texts in (('every-kind', KINDS), ('every-mark', MARKED), ('ten-looks', {k: TEN[k] for k in KINDS if k in TEN})):
        paper = pathlib.Path(folder.name) / (name + '.md')
        paper.write_text('# %s\n\nOne of each.\n\n' % name + '\n'.join('```mermaid\n%s```\n' % t for t in texts.values()))
        build.build_documents(pathlib.Path(folder.name) / 'beside', [{'source': str(paper), 'target': 'documents/%s.html' % name, 'group': 'Design'}])
        take(paper)
        documents.append({'at': '/site/documents/%s.html' % name, 'first': len(Site.sources), 'count': len(texts)})
        Site.sources += texts.values()
    # Another one, where light and dark change.
    paper = pathlib.Path(folder.name) / 'changing.md'
    paper.write_text('# Changing\n\nOne of each.\n\n' + '\n'.join('```mermaid\n%s\n```\n' % t.strip('\n') for t in CHANGING.values()))
    build.build_documents(pathlib.Path(folder.name) / 'beside', [{'source': str(paper), 'target': 'documents/changing.html', 'group': 'Design'}])
    take(paper)
    chapter = re.search(r'<section[^>]*id="mermaid".*?</section>', (out / 'design-system/index.html').read_text(), re.S)
    PAGE_TEXTS = [html.unescape(t) for t in re.findall(r'<pre class="mermaid"[^>]*>(.*?)</pre>', chapter[0], re.S)] if chapter else []
    # Where each text stands among all that the page with a tree of its own draws.
    AT, texts = {}, [*((('kind', k), t) for k, t in KINDS.items()), *((('many', k), t) for k, t in MANY.items()),
                     *((('marked', k), t) for k, t in MARKED.items()), *((('own', k), t) for k, (t, _) in OWN.items()),
                     *((('groups', k), t) for k, t in GROUPS.items()), *((('other', k), t) for k, t in OTHER.items()),
                     *((('whole', k), FOR_THE_WHOLE + t) for k, t in KINDS.items()),
                     *(((what, k), first + t) for what, first in FOR_THE_WHOLE_TOO.items() for k, t in KINDS.items()), *((('page', i), t) for i, t in enumerate(PAGE_TEXTS)),
                     *((('own dark', k), t) for k, t in OWN_DARK.items()), *(((where, k), said + t) for where, said in SAID.items() for k, t in OWN_DARK.items()),
                     *((('shaped', k), t) for k, t in SHAPED.items()), *((('linked', at), linked(of_that(*at), *boxes)) for at, boxes in LINKED.items()),
                     *((('ten', k), t) for k, t in TEN.items()), *((('more', k), t) for k, t in MORE.items()), *((('dots', k), t) for k, (t, *_) in DOTS.items()),
                     # The same once more, drawn without asking mermaid.js how.
                     *((('own dark, plain', k), t) for k, t in OWN_DARK.items())]
    for name, text in texts:
        AT[name] = len(Site.sources)
        if name[0] == 'own dark, plain':
            Site.plain.append(len(Site.sources))
        Site.sources.append(text)
    at, count, steps = PAGES_THAT_CHANGE['the page of the Design System']
    PAGES_THAT_CHANGE['the page of the Design System'] = at, count + len(PAGE_TEXTS), steps
    Site.folder = out
    (out / 'test-documents.json').write_text(json.dumps(documents))
    (out / 'test-failures.json').write_text(json.dumps([
        {'at': '/blocked/design-system/index.html', 'drawn': 0}, {'at': '/broken/design-system/index.html', 'drawn': len(PAGE_TEXTS) - 1},
        {'at': '/blocked/documents/every-kind.html', 'drawn': 0}, {'at': '/broken/documents/every-kind.html', 'drawn': len(KINDS) - 1},
        *({'at': '/%s/%s' % (which, page), 'drawn': many} for which in ('silent', 'refused') for page, many in (('design-system/index.html', len(PAGE_TEXTS)), ('documents/every-kind.html', len(KINDS))))]))
    (out / 'test-marked.json').write_text(json.dumps([{'at': at, 'count': len(MARKED) + (len(PAGE_TEXTS) if at.endswith('index.html') else 0)} for at in (*WITH_STATES.values(), *WITHOUT_STATE_JS.values())]))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Site, directory=str(out)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    unittest.addModuleCleanup(server.server_close)
    unittest.addModuleCleanup(server.shutdown)
    SAW = {computer: look(server.server_address[1], computer) for computer in ('light', 'dark')}
    NAMES = design_system.forms((design_system.HOME / 'loom.css').read_text())


def colour(value):
    """'#rrggbb' of what a browser says, or the words of the browser when it is no plain colour."""
    if value.startswith('from '):
        return 'from ' + ' to '.join(colour(one) for one in value[5:].split(' to '))
    parts = re.fullmatch(r'rgb\((\d+), (\d+), (\d+)\)', value)
    if parts:
        return '#%02x%02x%02x' % tuple(int(p) for p in parts.groups())
    parts = re.fullmatch(r'color\(srgb ([\d.e-]+) ([\d.e-]+) ([\d.e-]+)\)', value)
    return '#%02x%02x%02x' % tuple(round(255 * min(1, max(0, float(p)))) for p in parts.groups()) if parts else value


def mixed(colour, solid, under):
    """What is seen of a colour that lets some of the colour under it through."""
    one, two = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (colour, under))
    return '#' + ''.join('%02x' % round(a * solid + b * (1 - solid)) for a, b in zip(one, two))


def too_pale(words, sheet):
    """The words that do not have 4.5 to 1 on what lies below them, on a sheet of this colour: {word: its contrast}."""
    out = {}
    for word in words:
        under = sheet
        for ground, solid in word['on']:
            under = mixed(colour(ground), solid, under)
        contrast = design_system.contrast(mixed(colour(word['colour']), word['solid'], under), under)
        if contrast < 4.5:
            out[word['words']] = min(round(contrast, 2), out.get(word['words'], 21))
    return out


def in_all_themes(drawings):
    """The same drawing in each theme, as test_diagrams_light.json has it: {theme: its look} becomes a list of shapes. What is the same in every
    theme stands once, and what says nothing is left out."""
    out = []
    for shape in zip(*drawings.values(), strict=True):
        says = {}
        for k in ('tag', 'is_a', 'words', 'fill', 'stroke', 'width', 'line', 'dash', 'corner', 'solid', 'blend', 'size', 'weight'):
            each = [colour(m[k]) if k in ('fill', 'stroke') else m[k] for m in shape]
            if any(v not in ('', 0, 'none', 'normal') for v in each):
                says[k] = each[0] if len(set(each)) == 1 else dict(zip(drawings, each))
        out.append(says)
    return out


def in_short(m):
    """A shape or a word as test_diagrams_before.json has it, without what says nothing."""
    says = {k: round(m[k], 3) if isinstance(m[k], float) else m[k] for k in ('tag', 'words', 'dash', 'width', 'line', 'corner', 'corner_down', 'solid', 'blend', 'size', 'weight', 'underlined')}
    says |= {k: colour(m[k]) for k in ('fill', 'stroke')}
    # Nobody sees how a line is dashed that is not drawn, or the corners of a rect without any colour. And a corner is round unless it says otherwise.
    unseen = set() if m['stroke'] else {'dash', 'width', 'line'}
    if m['tag'] != 'rect' or not (m['fill'] or m['stroke']):
        unseen |= {'corner', 'corner_down'}
    if m['corner_down'] == m['corner']:
        unseen |= {'corner_down'}
    return {k: v for k, v in says.items() if k not in unseen and v not in ('', 0, 'none', 'normal') and (k, v) not in (('solid', 1), ('line', 1), ('weight', '400'))}


def at_the_edge(point, card):
    """Whether a point lies at the edge of a card, or at most 6 px outside of it."""
    x, y = point
    out = max(card['left'] - x, x - card['right'], card['top'] - y, y - card['bottom'])
    return -3 <= out <= 6


def a_circle(shape):
    """Whether a shape belongs to the circle that says how a part stands, and not to the drawing itself."""
    return shape['is'].startswith('state ')


def of(drawing, box):
    """The shapes of one box of a flowchart, without its words and its circle."""
    return [m for m in drawing if m['box'] == box and m['tag'] != 'text' and not a_circle(m)]


class Diagrams(unittest.TestCase):
    maxDiff = 2000

    def from_names(self, drawing, theme, mode, what, text=''):
        """Every colour in a drawing is the colour that a name of loom.css has in this theme and mode, or stands in its text."""
        self.assertTrue(drawing, '%s: nothing is drawn' % what)
        known = {v.lower() for v in [*NAMES[theme, mode].values(), *re.findall(r'#[\da-fA-F]{6}\b', text)]}
        foreign = sorted({'%s %s %s' % (m['tag'], part, colour(m[part])) for m in drawing for part in ('fill', 'stroke')
                          if m[part] not in ('', 'context-stroke') and colour(m[part]) not in known})
        self.assertEqual(foreign, [], '%s: colours that no name of loom.css has in %s, %s' % (what, theme, mode))

    def lettered(self, drawing, what):
        """Its letters are those of the Design System."""
        for m in drawing:
            if m['tag'] == 'text':
                self.assertEqual(m['letters'], 'IBM Plex Sans', '%s: the letters of the word "%s"' % (what, m['words']))

    def fixed(self, scripts, what):
        """Mermaid comes in the one version that the look was made for, and the browser refuses another file."""
        self.assertEqual(len(scripts), 1, '%s: the scripts from outside are %s' % (what, scripts))
        self.assertIn('mermaid@%s/' % VERSION, scripts[0]['src'], what)
        self.assertEqual(scripts[0]['integrity'], CHECKSUM, what)


class PageOfTheDesignSystem(Diagrams):
    def forms(self, which):
        """(theme, mode, what was seen) for each form of the page, on a light and on a dark computer."""
        for computer, saw in SAW.items():
            seen = saw['system'][which]
            self.assertTrue(seen, 'the page of the Design System shows no %s' % {'flow': 'flowchart of Mermaid', 'hand': 'drawing by hand (figure.diagram svg.drawing)'}[which])
            for theme in THEMES:
                for pick in ('computer', 'light', 'dark'):
                    yield theme, computer if pick == 'computer' else pick, seen['%s %s' % (theme, pick)]

    def test_the_flowchart_has_the_colours_of_each_theme_in_light_and_dark(self):
        for theme, mode, seen in self.forms('flow'):
            self.from_names(seen['look'], theme, mode, 'the flowchart')
            self.lettered(seen['look'], 'the flowchart')

    def test_a_press_on_another_theme_changes_the_flowchart_without_a_new_drawing(self):
        looks = {}
        for theme, mode, seen in self.forms('flow'):
            self.assertTrue(seen['same'], 'the flowchart was drawn anew for %s, %s' % (theme, mode))
            looks[theme, mode] = json.dumps(seen['look'])
        self.assertEqual(len(set(looks.values())), len(looks), 'two forms of the page show the same flowchart')

    def test_mermaid_is_fixed_to_its_version_and_checksum(self):
        self.fixed(SAW['light']['system']['scripts'], 'the page of the Design System')

    def test_the_drawing_by_hand_has_the_colours_of_each_theme_in_light_and_dark(self):
        looks = {}
        for theme, mode, seen in self.forms('hand'):
            self.from_names(seen['look'], theme, mode, 'the drawing by hand')
            self.lettered(seen['look'], 'the drawing by hand')
            looks[theme, mode] = json.dumps(seen['look'])
        self.assertEqual(len(set(looks.values())), len(looks), 'two forms of the page show the same drawing')

    def test_the_drawing_by_hand_is_made_of_named_boxes_and_an_arrow(self):
        for saw in SAW.values():
            made = saw['system']['parts']
            self.assertGreaterEqual(made['.box'], 2, 'boxes')
            self.assertGreaterEqual(made['.name'], 2, 'names of boxes')
            self.assertGreaterEqual(made['.wire'], 1, 'arrows')
            self.assertGreaterEqual(made['.tip'], 1, 'heads of arrows')


class TheChapterDiagram(Diagrams):
    """What the page of the Design System shows of drawing by hand. The map of cards has its own tests below."""
    def forms(self):
        """(theme, mode, colours of the names, figure) for each figure with a drawing by hand."""
        for saw in SAW.values():
            for theme in THEMES:
                for mode in ('light', 'dark'):
                    for figure in saw['chapter']['forms']['%s %s' % (theme, mode)]:
                        yield theme, mode, NAMES[theme, mode], figure

    def test_every_part_mark_and_colour_stands_there_live(self):
        self.assertEqual([what for what, there in SAW['light']['chapter']['has'].items() if not there], [], 'no drawing by hand shows these')

    def test_the_html_to_copy_is_that_of_every_figure(self):
        copied = SAW['light']['chapter']['copied']
        self.assertTrue(copied)
        self.assertEqual([i for i, there in enumerate(copied) if not there], [], 'figures (from 0) whose HTML differs from the one to copy, or is not there')

    def test_every_figure_has_the_colours_of_each_theme_in_light_and_dark(self):
        for theme, mode, names, figure in self.forms():
            self.from_names(figure['look'], theme, mode, 'a drawing by hand')
            self.lettered(figure['look'], 'a drawing by hand')

    def test_a_diagram_is_about_one_box_at_most(self):
        for theme, mode, names, figure in self.forms():
            self.assertLessEqual(figure['about'], 1)

    def test_the_colour_of_the_theme_stands_only_on_what_is_marked(self):
        for theme, mode, names, figure in self.forms():
            act = {names['act'].lower(), names['act-tint'].lower()}
            others = {m['is'] or m['tag'] for m in figure['look'] if {colour(m['fill']), colour(m['stroke'])} & act} - {'main', 'work', 'on', 'tip', 'state work'}
            self.assertEqual(others, set(), 'in the colour of the theme, %s, %s' % (theme, mode))

    def test_a_drawing_with_the_set_has_two_colours_or_more_and_nothing_in_the_colour_of_the_theme(self):
        found = 0
        for theme, mode, names, figure in self.forms():
            if not figure['used']:
                continue
            found += 1
            self.assertGreaterEqual(len(set(figure['used'])), 2, 'the set is for telling at least two kinds of things apart')
            act = {names['act'].lower(), names['act-tint'].lower()}
            self.assertEqual([m for m in figure['look'] if {colour(m['fill']), colour(m['stroke'])} & act], [], '%s, %s' % (theme, mode))
        self.assertTrue(found, 'no drawing uses the set of colours')

    def test_a_key_says_once_what_each_colour_of_its_drawing_means_in_the_order_of_the_set(self):
        found = 0
        for theme, mode, names, figure in self.forms():
            if not figure['key']:
                continue
            found += 1
            says = []
            for line in figure['key']:
                self.assertTrue(line['words'], 'a line of a key without words')
                of_line = [c for c in COLOURS if names.get('d-' + c, '?').lower() in {colour(v) for v in line['colours']}]
                self.assertEqual(len(of_line), 1, 'the colours of the set beside "%s" in %s, %s' % (line['words'], theme, mode))
                says += of_line
            self.assertEqual(says, [c for c in COLOURS if c in figure['used']], '%s, %s' % (theme, mode))
        self.assertTrue(found, 'no drawing has a key')

    def test_the_words_name_every_mark_and_the_colours_in_their_order(self):
        prose = SAW['light']['chapter']['prose'].lower()
        for word in ('colour of the theme', 'at work', 'orange', 'planned', 'dashed frame', 'finished', 'dashed line'):
            self.assertIn(word, prose)
        self.assertRegex(prose, r'blue\W+green\W+violet\W+olive\W+(and\W+)?pink')

    def test_the_tall_form_shows_as_soon_as_the_figure_has_less_room_than_760_px(self):
        seen = set()
        for width, saw in SAW['light']['chapter']['widths'].items():
            for figure in saw['figures']:
                shown = [form['tall'] for form in figure if form['shown']]
                if any(form['tall'] for form in figure):
                    seen.add(figure[0]['room'] < WIDE)
                    self.assertEqual(shown, [figure[0]['room'] < WIDE], 'shown at %s px, where the figure has %s px (true is tall)' % (width, figure[0]['room']))
                else:
                    self.assertEqual(shown, [False], 'a drawing with one form at %s px' % width)
        self.assertEqual(seen, {True, False}, 'the figures had less room than %d px (true), and enough' % WIDE)

    def test_no_wide_drawing_is_wider_than_760_px(self):
        for figure in SAW['light']['chapter']['widths']['1280']['figures']:
            for form in figure:
                self.assertLessEqual(form['own'], WIDE, form['names'])

    def test_the_words_do_not_speak_of_600_px_any_more(self):
        self.assertNotRegex(SAW['light']['chapter']['prose'], r'\b600\b')

    def test_the_two_new_sentences_stand_among_the_rules_word_for_word(self):
        rules = SAW['light']['chapter']['rules']
        self.assertTrue([one for one in rules['diagram'] + rules['mermaid'] if 'A diagram stands on a sheet.' in one], 'no rule says "A diagram stands on a sheet."')
        dashed = [one for one in rules['diagram'] if 'dashed frame' in one]
        self.assertTrue(dashed, 'no rule on the dashed frame')
        self.assertTrue([one for one in dashed if 'What is outside stands outside of the group.' in one], 'the rule on the dashed frame says only %s' % dashed)

    def test_these_rules_stand_there_word_for_word(self):
        rules = SAW['light']['chapter']['rules']
        for chapter, sentence in (('diagram', 'What follows an order, such as a flow, a sequence or states, is for Mermaid.'),
                                  ('diagram', 'A box in the colour of the theme is what the diagram is about, or a part that is at work.'),
                                  ('diagram', 'A box with an orange frame needs the person.'),
                                  ('diagram', 'A pale box with grey words is planned.'),
                                  ('diagram', 'A box with a dashed frame is outside of what the diagram is about.'),
                                  ('diagram', 'One in the colour of the theme says that what it comes from is finished, so the next one can go on.'),
                                  ('diagram', 'A dashed line is an answer that comes back, or something that happens only sometimes.'),
                                  ('diagram', 'A box is a thing, with its name and what it does. A store is a thing that keeps something. A group is what belongs together.'),
                                  ('mermaid', ':::main says that the diagram is about it, :::out that it is outside, :::you that it needs the person, and :::planned that it is planned.'),
                                  ('mermaid', ':::blue, :::green, :::violet, :::olive and :::pink are the set of colours, for telling things apart.'),
                                  ('mermaid', 'Colours for the whole diagram, in its init line, do not show.'),
                                  ('diagram', 'It is quiet, until at least two kinds of things have to be told apart, and place, groups and words do not do it.'),
                                  ('diagram', 'Nothing in that diagram has the colour of the theme.'),
                                  ('mermaid', 'When Mermaid does not load, or the text has a mistake, the text shows.'),
                                  ('mermaid', 'Write it as a number such as #ff6347, because Mermaid does not know every colour word.'),
                                  ('mermaid', 'A mark works in a flowchart, and in a state, a class and an er diagram.'),
                                  ('mermaid', 'The set has five colours, and the sixth thing gets the first one again.'),
                                  ('mermaid', 'Mermaid also draws other lines dashed: the one from a note, the one between two halves of a state, and some in a class and an er diagram.'),
                                  ('mermaid', 'Only the ten kinds on this page have the look of Loom.')):
            with self.subTest(sentence=sentence):
                self.assertTrue([one for one in rules[chapter] if sentence in one], 'not among the rules of the chapter "%s"' % chapter)

    def test_the_sentence_on_the_kinds_that_are_drawn_again_stands_right_after_the_one_on_the_ten(self):
        # Word for word, in the same rule or as the next one.
        self.assertIn('Only the ten kinds on this page have the look of Loom. Fourteen others, such as JSON and a tree map, have other colours in dark, '
                      'and a page draws them again when light and dark change.', ' '.join(SAW['light']['chapter']['rules']['mermaid']))

    def test_the_examples_keep_what_is_outside_out_of_the_group(self):
        seen = SAW['light']['written']['outside']
        self.assertEqual({one['by'] for one in seen}, {'hand', 'mermaid'}, 'examples with a box that is outside')
        self.assertEqual([one for one in seen if one['inside']], [])

    def test_a_drawing_wider_than_310_px_has_a_tall_form_with_the_same_boxes(self):
        for figure in SAW['light']['chapter']['widths']['1280']['figures']:
            wide, tall = ([f for f in figure if f['tall'] == is_tall] for is_tall in (False, True))
            self.assertEqual(len(wide), 1)
            if wide[0]['own'] > 310:
                self.assertEqual(len(tall), 1, 'no tall form for %s' % wide[0]['names'])
            for one in tall:
                self.assertEqual(one['names'], wide[0]['names'])

    def test_the_wide_and_the_tall_form_say_the_same(self):
        widths, compared = SAW['light']['chapter']['widths'], 0
        for wide, tall in zip(widths['1280']['figures'], widths['390']['figures'], strict=True):
            wide, tall = ([form['says'] for form in figure if form['shown']] for figure in (wide, tall))
            self.assertEqual((len(wide), len(tall)), (1, 1))
            for what in ('boxes', 'groups', 'words', 'arrows'):
                self.assertEqual(wide[0][what], tall[0][what], 'the %s of the wide form, and of the tall one' % what)
            self.assertEqual([a for a in wide[0]['arrows'] + tall[0]['arrows'] if 'without a head' in a or 'nothing' in a], [], 'arrows without a head, or that touch no box')
            compared += len(wide[0]['arrows'])
        self.assertGreater(compared, 8, 'arrows, so nothing was seen here')

    def test_all_words_can_be_read_and_no_drawing_is_made_smaller_at_any_width(self):
        for width, saw in SAW['light']['chapter']['widths'].items():
            for figure in saw['figures']:
                for form in figure:
                    if form['shown']:
                        self.assertEqual(form['outside'], [], 'words that run out of their box or of the drawing at %s px' % width)
                        self.assertGreaterEqual(form['width'], form['own'] - .5, 'a drawing is made smaller at %s px: %s' % (width, form['names']))

    def test_the_page_is_never_wider_than_the_screen(self):
        for width, saw in SAW['light']['chapter']['widths'].items():
            self.assertLessEqual(saw['page'], saw['screen'], 'at %s px' % width)


class DrawnByHand(Diagrams):
    """The classes and marks of loom.css, on a page that uses only the names of the plan."""
    def parts(self):
        """(what, theme and mode, colours of the names, what was seen) for each form of the page."""
        for theme in THEMES:
            for mode in ('light', 'dark'):
                yield '%s, %s' % (theme, mode), NAMES[theme, mode], SAW['light']['hand']['forms']['%s %s' % (theme, mode)]

    def test_the_box_that_it_is_about_and_a_part_at_work_have_the_colour_of_the_theme(self):
        for where, names, seen in self.parts():
            for kind in ('box', 'store'):
                for mark in ('main', 'work'):
                    shape = seen[kind + ' ' + mark][0]
                    self.assertEqual((colour(shape['stroke']), colour(shape['fill'])), (names['act'].lower(), names['act-tint'].lower()), '%s %s in %s' % (kind, mark, where))

    def test_what_needs_the_person_is_orange(self):
        for where, names, seen in self.parts():
            for kind in ('box', 'store'):
                self.assertIn(colour(seen[kind + ' you'][0]['stroke']), {names[n].lower() for n in ('you', 'you-line', 'you-edge')}, '%s in %s' % (kind, where))

    def test_what_is_planned_is_pale_with_a_thin_frame_and_grey_words(self):
        for where, names, seen in self.parts():
            for kind in ('box', 'store'):
                (plain, *_), (shape, name, more) = seen[kind], seen[kind + ' planned']
                self.assertLess(shape['width'], plain['width'], '%s in %s: the frame' % (kind, where))
                self.assertLess(design_system.contrast(colour(shape['stroke']), names['surface']), design_system.contrast(colour(plain['stroke']), names['surface']),
                                '%s in %s: the frame is as strong as that of a plain box' % (kind, where))
                self.assertEqual({colour(name['fill']), colour(more['fill'])}, {names['muted'].lower()}, '%s in %s: the words' % (kind, where))

    def test_only_what_is_outside_has_a_dashed_frame(self):
        for where, names, seen in self.parts():
            dashed = {what for what, shapes in seen.items() if not what.startswith('wire') and shapes[0]['dash'] != 'none'}
            self.assertEqual(dashed, {'box out', 'store out'}, where)

    def test_an_arrow_is_grey_but_for_the_one_from_what_is_finished(self):
        for where, names, seen in self.parts():
            self.assertEqual({what: colour(seen[what][0]['stroke']) for what in ('wire', 'wire on', 'wire later')},
                             {'wire': names['muted'].lower(), 'wire on': names['act'].lower(), 'wire later': names['muted'].lower()}, where)

    def test_only_an_answer_or_what_happens_sometimes_has_a_dashed_line(self):
        for where, names, seen in self.parts():
            self.assertEqual({what for what in ('wire', 'wire on', 'wire later') if seen[what][0]['dash'] != 'none'}, {'wire later'}, where)

    def test_a_colour_of_the_set_colours_the_frame_and_the_ground(self):
        for where, names, seen in self.parts():
            for kind in ('box', 'store'):
                for c in COLOURS:
                    shape = seen['%s %s' % (kind, c)][0]
                    self.assertEqual((colour(shape['stroke']), colour(shape['fill'])), (names.get('d-' + c, 'no --d-' + c), names.get('d-%s-fill' % c, 'no --d-%s-fill' % c)),
                                     '%s %s in %s' % (kind, c, where))

    def test_a_group_a_box_the_head_of_an_arrow_and_its_words_have_their_look(self):
        for theme in THEMES:
            for mode in ('light', 'dark'):
                names, seen = NAMES[theme, mode], SAW['light']['hand']['parts']['%s %s' % (theme, mode)]
                with self.subTest(theme=theme, mode=mode):
                    self.assertEqual((colour(seen['group']['fill']), colour(seen['group']['stroke'])), (names['strip'].lower(), names['line'].lower()), 'a group')
                    self.assertGreater(seen['group']['corner'], 0, 'the corners of a group')
                    self.assertGreater(seen['box']['corner'], 0, 'the corners of a box')
                    self.assertEqual(seen['tip']['fill'], 'context-stroke', 'the head of an arrow has the colour of its line')
                    for word, ground in (('word', 'surface'), ('word on a group', 'strip')):
                        self.assertEqual(colour(seen[word]['stroke']), names[ground].lower(), 'the ground behind a ' + word)
                        self.assertGreaterEqual(seen[word]['width'], 4, 'how far it reaches')
                        self.assertTrue(seen[word]['order'].startswith('stroke'), 'it lies over the letters')
                        self.assertGreaterEqual(design_system.contrast(colour(seen[word]['fill']), names[ground]), 4.5, 'a %s can be read' % word)
                    self.assertGreaterEqual(design_system.contrast(colour(seen['group-name']['fill']), colour(seen['group']['fill'])), 4.5, 'the name of a group can be read')

    def test_no_rule_for_diagrams_reaches_what_stands_outside_of_one(self):
        for computer, saw in SAW.items():
            self.assertGreater(saw['outside']['looked'], 100)
            self.assertEqual(saw['outside']['differs'][:8], [], 'elements outside of a .diagram that these rules change')

    def test_the_words_of_every_box_can_be_read(self):
        for where, names, seen in self.parts():
            for what, shapes in seen.items():
                if what.startswith('wire'):
                    continue
                shape, *words = shapes
                for word in words:
                    self.assertGreaterEqual(design_system.contrast(colour(word['fill']), colour(shape['fill'])), 4.5, '%s in %s' % (what, where))
                self.assertEqual([one['faint'] for one in shapes], [1] * len(shapes), '%s in %s lets its ground through' % (what, where))

    def test_the_room_of_the_figure_decides_which_form_shows_whatever_the_window_is(self):
        for where, shown in SAW['light']['hand']['rooms'].items():
            window, room = (int(n) for n in where.split())
            with self.subTest(window=window, room=room):
                self.assertEqual(shown, [['alone', 300], ['tall', 310] if room < WIDE else ['wide', 760]], 'what shows, and how wide')

    def test_two_diagrams_beside_each_other_make_the_page_no_wider_than_the_screen(self):
        for width, parents in SAW['light']['hand']['parents'].items():
            self.assertEqual(sorted(parents), sorted(BESIDE))
            for name, seen in parents.items():
                with self.subTest(parent=name, window=width):
                    self.assertEqual(len(seen['shown']), 2, 'forms that show')
                    self.assertGreater(min(seen['shown']), 100, 'how wide they are')
                    self.assertLessEqual(seen['right'], int(width), 'where the last one ends')


class AMapOfCards(Diagrams):
    """Cards of the page with arrows between them, for what changes by itself. The arrows are measured: where each begins and ends."""
    def there(self, which):
        seen = SAW['light'][which]
        self.assertTrue(seen, {'live': 'the chapter "Diagram" shows no map of cards (figure.diagram .map)'}.get(which, 'the chapter "Diagram" gives no map of cards to copy'))
        return seen

    def right(self, seen, what):
        """One arrow for each card that another one comes after, from the one to the other, on when the first is finished."""
        cards = {c['id']: c for c in seen['cards']}
        wanted = [(before, c['id']) for c in seen['cards'] for before in c['after'] if before in cards]
        self.assertTrue(wanted, '%s: no card comes after another one' % what)
        left = list(seen['wires'])
        for one, other in wanted:
            fits = [w for w in left if at_the_edge(w['from'], cards[one]['at']) and at_the_edge(w['to'], cards[other]['at'])]
            self.assertTrue(fits, '%s: no arrow goes from the card "%s" to "%s"' % (what, one, other))
            self.assertEqual(fits[0]['on'], cards[one]['done'], '%s: the arrow from "%s" to "%s" says that "%s" is finished' % (what, one, other, one))
            self.assertTrue(fits[0]['tip'], '%s: an arrow without a head' % what)
            left.remove(fits[0])
        self.assertEqual(len(left), 0, '%s: arrows too many' % what)

    def test_the_chapter_shows_one_and_says_what_it_is_for(self):
        self.assertGreaterEqual(len(self.there('live')['cards']), 3, 'cards')
        prose = SAW['light']['chapter']['prose'].lower()
        self.assertIn('map of cards', prose)
        self.assertRegex(prose, r'\bchanges?\b')

    def test_the_example_shows_both_arrows_and_a_card_that_can_be_pressed(self):
        seen = self.there('live')['widths']['1280']
        self.assertEqual({w['on'] for w in seen['wires']}, {True, False}, 'from what is finished (true) and from what is not')
        self.assertTrue({c['tag'] for c in seen['cards']} & {'A', 'BUTTON'}, 'no card is a link or a button')
        self.assertEqual([c['id'] for c in seen['cards'] if c['names'] != 1], [], 'cards without one name')

    def test_the_html_to_copy_has_the_same_cards(self):
        seen = self.there('live')
        self.assertEqual(seen['copied'], seen['cards'])

    def test_each_arrow_goes_from_card_to_card_on_a_computer_and_on_a_phone(self):
        for width, seen in self.there('live')['widths'].items():
            self.right(seen, 'at %s px' % width)

    def test_the_cards_lie_beside_each_other_inside_of_the_page_with_all_their_words(self):
        for which in ('live', 'copied'):
            there = self.there(which)
            for what, seen in (there['widths'] if which == 'live' else {k: v for k, v in there['steps'].items() if 'window' in k or k == 'start'}).items():
                self.assertLessEqual(seen['page'], seen['screen'], '%s: the page is wider than the screen' % what)
                for i, card in enumerate(seen['cards']):
                    self.assertEqual(card['out'], 0, '%s: words run out of the card "%s"' % (what, card['id']))
                    self.assertTrue(seen['map']['left'] - 1 <= card['at']['left'] and card['at']['right'] <= seen['map']['right'] + 1, '%s: the card "%s" lies outside of the map' % (what, card['id']))
                    for other in seen['cards'][:i] if which == 'live' else ():
                        a, b = card['at'], other['at']
                        self.assertTrue(a['left'] >= b['right'] or b['left'] >= a['right'] or a['top'] >= b['bottom'] or b['top'] >= a['bottom'],
                                        '%s: the cards "%s" and "%s" lie over each other' % (what, other['id'], card['id']))

    def test_the_arrows_do_not_lie_over_what_can_be_pressed(self):
        for what, seen in self.there('live')['widths'].items():
            self.assertEqual([c['id'] for c in seen['cards'] if not c['reached']], [], 'cards that a press at %s px does not reach' % what)

    def test_the_arrows_are_straight_with_round_corners_and_have_the_colours_of_each_theme(self):
        for form, seen in self.there('live')['forms'].items():
            names = NAMES[tuple(form.split())]
            self.assertTrue(seen['wires'], 'no arrows')
            for wire in seen['wires']:
                self.assertLessEqual(wire['slant'], 40, 'px that run aslant, and two round corners need about 32')
                self.assertEqual(colour(wire['stroke']), names['act' if wire['on'] else 'muted'].lower(), form)
                self.assertEqual(wire['dash'], 'none')

    def test_the_copied_map_works_alone_and_draws_again_after_each_change(self):
        seen = self.there('copied')
        self.assertEqual(seen['wrong'], [], 'mistakes of the script')
        for step, lies in seen['steps'].items():
            with self.subTest(after=step):
                if step == 'the list is picked':
                    self.assertEqual(lies['wires'], [], 'arrows in the list')
                else:
                    self.right(lies, step)

    def test_the_changes_did_change_the_map(self):
        steps = list(self.there('copied')['steps'].values())
        for (step, now), before in zip(list(self.there('copied')['steps'].items())[1:], steps):
            self.assertNotEqual([(c['at'], c['done']) for c in now['cards']], [(c['at'], c['done']) for c in before['cards']], '%s: the cards lie as before, so nothing was seen' % step)

    def test_a_card_that_comes_after_one_that_is_not_there_harms_no_other_arrow(self):
        seen = self.there('unknown')
        self.assertTrue(any('nobody' in c['after'] for c in seen['steps']['start']['cards']))
        self.assertEqual(seen['wrong'], [], 'mistakes of the script')
        for step, lies in seen['steps'].items():
            self.right(lies, step)

    def maps(self):
        """(name of the map with the width of the window, what was seen) of maps with other cards."""
        seen = SAW['light']['maps']
        self.assertEqual(seen['wrong'], [], 'mistakes of the script')
        for width in ('320', '390', '1280'):
            self.assertGreaterEqual(len(seen[width]), 10, 'maps')
            for name, lies in seen[width].items():
                yield '%s, at %s px' % (name, width), lies

    def test_a_row_with_many_cards_breaks_no_word_on_a_phone(self):
        for what, seen in self.maps():
            with self.subTest(map=what):
                self.assertLessEqual(seen['page'], seen['screen'], 'the page is wider than the screen')
                for i, card in enumerate(seen['cards']):
                    at = card['at']
                    self.assertEqual(card['broken'], [], 'words of the card "%s" that stand on two lines' % card['id'])
                    self.assertEqual(card['out'], 0, 'words run out of the card "%s"' % card['id'])
                    self.assertGreaterEqual(at['right'] - at['left'], 120, 'how wide the card "%s" is' % card['id'])
                    self.assertTrue(0 <= at['left'] and at['right'] <= seen['screen'], 'the card "%s" lies outside of the screen' % card['id'])
                    for other in seen['cards'][:i]:
                        b = other['at']
                        self.assertTrue(at['left'] >= b['right'] or b['left'] >= at['right'] or at['top'] >= b['bottom'] or b['top'] >= at['bottom'],
                                        'the cards "%s" and "%s" lie over each other' % (other['id'], card['id']))

    def test_each_arrow_of_other_maps_goes_from_card_to_card(self):
        for what, seen in self.maps():
            with self.subTest(map=what):
                self.right(seen, what)

    def test_no_arrow_runs_through_or_behind_a_card(self):
        live = [('the map of the chapter, at %s px' % width, seen) for width, seen in self.there('live')['widths'].items()]
        for what, seen in [*live, *self.maps()]:
            with self.subTest(map=what):
                self.assertTrue(seen['wires'], 'no arrows')
                for wire in seen['wires']:
                    for card in seen['cards']:
                        # An arrow touches its own two cards at the edge. A frame may be drawn 1 px over that.
                        at = card['at']
                        inside = [p for p in wire['way'] if at['left'] + 1 < p[0] < at['right'] - 1 and at['top'] + 1 < p[1] < at['bottom'] - 1]
                        self.assertEqual(inside[:1], [], 'the arrow from %s to %s runs through the card "%s"' % (wire['from'], wire['to'], card['id']))
                    self.assertTrue(all(0 <= x <= seen['screen'] for x, _ in wire['way']), 'an arrow leaves the screen')

    def test_an_arrow_that_is_on_and_one_that_is_not_do_not_end_at_the_same_point(self):
        found = 0
        for what, seen in self.maps():
            with self.subTest(map=what):
                for card in seen['cards']:
                    ends = {on: [w['to'] for w in seen['wires'] if w['on'] == on and at_the_edge(w['to'], card['at'])] for on in (True, False)}
                    for a in ends[True]:
                        for b in ends[False]:
                            found += 1
                            self.assertGreaterEqual(math.dist(a, b), 6, 'px between the heads of two arrows at the card "%s"' % card['id'])
        self.assertGreater(found, 10, 'cards with both arrows, so nothing was seen here')

    def test_no_arrow_begins_where_another_one_ends(self):
        for what, seen in self.maps():
            with self.subTest(map=what):
                for a in seen['wires']:
                    for b in seen['wires']:
                        self.assertGreaterEqual(math.dist(a['from'], b['to']), 6, 'px between the beginning of one arrow and the head of another')

    def test_the_script_on_the_page_is_the_one_to_copy(self):
        chapter = re.search(r'<section[^>]*id="diagram".*?</section>', (design_system.HOME / 'index.html').read_text(), re.S)[0]
        runs = re.findall(r'<script>(.*?)</script>', chapter, re.S)
        self.assertEqual(len(runs), 1)
        self.assertEqual(re.findall(r'<script>(.*?)</script>', the_map(), re.S), runs)

    def test_a_colour_of_the_set_colours_a_card(self):
        for where, names, seen in self.cards():
            for kind in CARDS:
                for c in COLOURS:
                    card = seen['%s %s' % (kind, c)]
                    self.assertEqual((colour(card['frame']), colour(card['ground'])), (names['d-' + c].lower(), names['d-%s-fill' % c].lower()), '%s %s in %s' % (kind, c, where))

    def cards(self):
        """(theme and mode, colours of the names, {card: what was seen}) on the page that uses only the names of the plan."""
        for theme in THEMES:
            for mode in ('light', 'dark'):
                yield '%s, %s' % (theme, mode), NAMES[theme, mode], SAW['light']['hand']['cards']['%s %s' % (theme, mode)]

    def test_a_mark_means_on_a_card_what_it_means_in_a_drawing(self):
        for where, names, seen in self.cards():
            for kind in CARDS:
                plain = seen[kind]
                self.assertEqual((colour(plain['frame']), colour(plain['ground'])), (names['quiet-line'].lower(), names['list'].lower()), '%s in %s' % (kind, where))
                for mark in ('main', 'work'):
                    card = seen[kind + ' ' + mark]
                    self.assertEqual((colour(card['frame']), colour(card['ground'])), (names['act'].lower(), names['act-tint'].lower()), '%s %s in %s' % (kind, mark, where))
                self.assertIn(colour(seen[kind + ' you']['frame']), {names[n].lower() for n in ('you', 'you-line', 'you-edge')}, '%s in %s' % (kind, where))
                planned = seen[kind + ' planned']
                # A browser draws a border of 1.5 px as 1 px on a common screen, so it can be as thin as the plain one there, but never thicker.
                self.assertLessEqual(planned['width'], min(plain['width'], 1), 'the frame of what is planned')
                self.assertLess(design_system.contrast(colour(planned['frame']), names['surface']), design_system.contrast(colour(plain['frame']), names['surface']))
                self.assertEqual({colour(planned[w]['colour']) for w in ('name', 'more')}, {names['muted'].lower()}, 'the words of what is planned')
                self.assertEqual([m for m in ('', *MARKS) if seen[(kind + ' ' + m).strip()]['style'] == 'dashed'], ['out'], 'dashed frames, %s in %s' % (kind, where))

    def test_a_stopped_card_has_a_strong_dark_frame_and_a_finished_one_a_plain_one(self):
        for where, names, seen in self.cards():
            for kind in CARDS:
                plain, stopped, done = (seen[(kind + ' ' + mark).strip()] for mark in ('', *AT_REST))
                with self.subTest(card=kind, where=where):
                    self.assertEqual({**stopped, 'frame': colour(stopped['frame'])}, {**plain, 'frame': names['ink-2'].lower(), 'width': 2})
                    self.assertEqual(done, plain)

    def test_a_card_that_can_be_pressed_looks_like_one_that_cannot(self):
        for where, names, seen in self.cards():
            for mark in ('', *MARKS, *AT_REST):
                card, link, button = (seen[(kind + ' ' + mark).strip()] for kind in CARDS)
                self.assertGreater(card['corner'], 0, 'the corners')
                self.assertTrue(card['below'], 'the second line stands beside the name')
                self.assertEqual(card['name']['letters'], 'IBM Plex Sans')
                self.assertEqual((link, button), (card, card), '"%s" in %s' % (mark, where))

    def test_the_words_of_every_card_can_be_read(self):
        for where, names, seen in self.cards():
            for what, card in seen.items():
                self.assertEqual(card['solid'], 1, '%s in %s lets its ground through' % (what, where))
                for word in ('name', 'more'):
                    self.assertRegex(colour(card['ground']), '^#', '%s in %s has no ground of its own' % (what, where))
                    self.assertGreaterEqual(design_system.contrast(colour(card[word]['colour']), colour(card['ground'])), 4.5, '%s in %s' % (what, where))


class TheAdvice(unittest.TestCase):
    """The sentences that the person said yes to, word for word. They stand apart from the rules, and below them."""
    def test_each_chapter_has_its_sentences_and_no_other(self):
        for chapter, sentences in ADVICE.items():
            with self.subTest(chapter=chapter):
                parts = SAW['light']['chapter']['advice'][chapter]
                self.assertEqual(len(parts), 1, 'parts with advice (data-ui="part-advice")')
                rest = parts[0]['words']
                for sentence in sentences:
                    self.assertEqual(rest.count(sentence), 1, sentence)
                    rest = rest.replace(sentence, '')
                self.assertEqual(rest.strip(), '', 'words that nobody said yes to')
                self.assertTrue(parts[0]['shown'])

    def test_it_is_called_advice_and_stands_below_the_rules_and_not_among_them(self):
        for chapter, sentences in ADVICE.items():
            with self.subTest(chapter=chapter):
                parts = SAW['light']['chapter']['advice'][chapter]
                self.assertTrue(parts, 'there is no advice')
                self.assertRegex(parts[0]['heading'], r'(?i)\badvice\b')
                self.assertTrue(parts[0]['below'], 'it does not stand below the rules')
                self.assertEqual([one for one in sentences if one in parts[0]['rules']], [], 'advice among the rules')


class InATreeOfItsOwn(Diagrams):
    """As Towpath draws: in a shadow root, on a page with its policy, with a theme that is picked afterwards."""
    def forms(self):
        for saw in SAW.values():
            self.assertIsNone(saw['tree'].get('sorry'), 'the page could not draw')
            for theme in THEMES:
                for mode in ('light', 'dark'):
                    yield theme, mode, saw['tree']['forms']['%s %s' % (theme, mode)][0]

    def test_the_flowchart_has_the_colours_of_each_theme_in_light_and_dark(self):
        for theme, mode, seen in self.forms():
            self.from_names(seen['look'], theme, mode, 'the flowchart in a tree of its own')
            self.lettered(seen['look'], 'the flowchart in a tree of its own')

    def test_a_change_of_theme_or_mode_needs_no_new_drawing(self):
        looks = {}
        for theme, mode, seen in self.forms():
            self.assertTrue(seen['same'])
            looks[theme, mode] = json.dumps(seen['look'])
        self.assertEqual(len(set(looks.values())), len(looks), 'two forms of the page show the same flowchart')

    def test_only_the_box_with_main_has_the_colour_of_the_theme(self):
        for theme, mode, seen in self.forms():
            act = {NAMES[theme, mode][n].lower() for n in ('act', 'act-tint')}
            where = {m['box'] for m in seen['look'] if {colour(m['fill']), colour(m['stroke'])} & act}
            self.assertEqual(where, {'B'}, 'the boxes in the colour of the theme in %s, %s' % (theme, mode))

    def test_only_a_box_with_out_has_a_dashed_frame(self):
        for theme, mode, seen in self.forms():
            dashed = {box for box in 'NPBCK' if any(m['stroke'] and m['dash'] != 'none' for m in of(seen['look'], box))}
            self.assertEqual(dashed, {'N', 'K'})

    def test_a_box_has_round_corners(self):
        for theme, mode, seen in self.forms():
            for box in 'NPB':
                self.assertGreater(max(m['corner'] for m in of(seen['look'], box)), 0, 'the corner of the box ' + box)

    def test_the_file_breaks_no_rule_of_the_page_and_keeps_mermaid_strict(self):
        for saw in SAW.values():
            self.assertEqual(saw['tree']['refused'], [], 'what the policy of the page refused')
            self.assertEqual(saw['tree']['settings'].get('securityLevel'), 'strict')
            # The first line of a text (init) cannot take that back.
            self.assertLessEqual({'secure', 'securityLevel'}, set(saw['tree']['settings'].get('secure', ())))

    def test_the_file_names_no_colour_and_only_names_that_loom_css_has(self):
        own = re.sub(r'/\*.*?\*/', '', (design_system.HOME / 'mermaid.js').read_text(), flags=re.S)
        css = re.sub(r'/\*.*?\*/', '', (design_system.HOME / 'loom.css').read_text(), flags=re.S)
        saw = SAW['light']['tree']
        for text in (own, saw['look'], json.dumps(saw['settings'])):
            self.assertEqual(re.findall(r'#(?:[\da-fA-F]{8}|[\da-fA-F]{6}|[\da-fA-F]{3,4})\b|\b(?:rgba?|hsla?|light-dark)\(', text), [])
        used = {n for n in re.findall(r'var\(\s*--([\w-]+)', saw['look']) if not n.startswith('mermaid-')}
        self.assertTrue(used, 'the look uses no name of loom.css')
        self.assertEqual(used - set(re.findall(r'--([\w-]+)\s*:', css)), set(), 'names that loom.css does not have')


class EachKind(Diagrams):
    """The ten kinds, drawn in a tree of their own from texts that stand here. A document with the same texts is looked at in ADocument."""
    def forms(self, which, name):
        """(theme, mode, colours of the names, what was seen) of one text in each form of the page."""
        for saw in SAW.values():
            self.assertIsNone(saw['tree'].get('sorry'), 'the page could not draw')
            for theme in THEMES:
                for mode in ('light', 'dark'):
                    yield theme, mode, NAMES[theme, mode], saw['tree']['forms']['%s %s' % (theme, mode)][AT[which, name]]

    def in_the_set(self, names, value):
        """Which colour of the set this is, as a frame or as a ground, or ''."""
        return next((c for c in COLOURS if value and colour(value) in (names.get('d-' + c, '?').lower(), names.get('d-%s-fill' % c, '?').lower())), '')

    def order(self, names, shapes):
        """The colours of the set on these shapes, each once, as they come."""
        return list(dict.fromkeys(self.in_the_set(names, m['fill'] or m['stroke']) for m in shapes))

    def test_every_colour_is_one_of_the_design_system(self):
        for name in KINDS:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('kind', name):
                    self.from_names(seen['look'], theme, mode, name)
                    self.lettered(seen['look'], name)

    def test_a_change_of_theme_or_mode_shows_at_once_without_a_new_drawing(self):
        for name in KINDS:
            with self.subTest(kind=name):
                looks = {}
                for theme, mode, names, seen in self.forms('kind', name):
                    self.assertTrue(seen['same'])
                    looks[theme, mode] = json.dumps(seen['look'])
                self.assertEqual(len(set(looks.values())), len(looks), 'two forms of the page show the same drawing')

    def test_more_things_than_the_set_has_colours_bring_no_other_colour(self):
        for name in MANY:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('many', name):
                    self.from_names(seen['look'], theme, mode, name)

    def test_all_words_can_be_read_on_what_they_lie_on(self):
        for which, name in AT:
            if which in ('kind', 'many', 'marked', 'groups'):
                self.can_be_read(which, name)

    def test_the_words_of_a_kind_without_a_look_can_be_read_too(self):
        for name in WITHOUT_A_LOOK:
            self.can_be_read('other', name)

    def can_be_read(self, which, name):
        with self.subTest(kind=name, text=which):
            for theme, mode, names, seen in self.forms(which, name):
                self.assertTrue(seen['read'], 'no words')
                for sheet in ('surface', 'ground'):
                    self.assertEqual(too_pale(seen['read'], names[sheet]), {}, 'words on --%s in %s, %s' % (sheet, theme, mode))

    def test_it_is_quiet_where_nothing_has_to_be_told_apart(self):
        for name in [k for k in KINDS if k not in WITH_THE_SET]:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('kind', name):
                    act = {names['act'].lower(), names['act-tint'].lower()}
                    loud = {m['id'] for m in seen['look'] if self.in_the_set(names, m['fill']) or self.in_the_set(names, m['stroke']) or {colour(m['fill']), colour(m['stroke'])} & act}
                    # b is the bar of the gantt that is at work.
                    self.assertEqual(loud, {'b'} if name == 'gantt' else set(), 'what has a colour in %s, %s' % (theme, mode))

    def test_the_set_is_used_and_nothing_has_the_colour_of_the_theme_where_things_are_told_apart(self):
        for name in WITH_THE_SET:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('kind', name):
                    act = {names['act'].lower(), names['act-tint'].lower()}
                    self.assertEqual([m['id'] for m in seen['look'] if {colour(m['fill']), colour(m['stroke'])} & act], [], '%s, %s' % (theme, mode))
                    self.assertTrue(any(self.in_the_set(names, m['fill']) for m in seen['look']), 'no colour of the set in %s, %s' % (theme, mode))

    def test_the_slices_of_a_pie_have_the_set_in_its_order_and_its_full_strength(self):
        for theme, mode, names, seen in self.forms('kind', 'pie'):
            slices = [m for m in seen['look'] if 'pieCircle' in m['is_a'].split()]
            self.assertEqual([self.in_the_set(names, m['fill']) for m in slices], list(COLOURS), '%s, %s' % (theme, mode))
            self.assertEqual([m['solid'] for m in slices], [1] * 5, 'how much of its colour a slice shows')
            legend = [m for m in seen['look'] if m['tag'] == 'rect']
            self.assertEqual([colour(m['fill']) for m in legend], [colour(m['fill']) for m in slices], 'the key beside the pie')

    def test_the_bar_at_work_has_the_colour_of_the_theme(self):
        for theme, mode, names, seen in self.forms('kind', 'gantt'):
            bar = next(m for m in seen['look'] if m['id'] == 'b' and m['tag'] == 'rect')
            self.assertEqual((colour(bar['stroke']), colour(bar['fill'])), (names['act'].lower(), names['act-tint'].lower()), '%s, %s' % (theme, mode))

    def test_the_sections_of_a_gantt_lie_on_the_sheet_and_on_a_strip(self):
        # Mermaid's own white is also the value of a name of loom.css, so test_every_colour does not find it.
        for theme, mode, names, seen in self.forms('kind', 'gantt'):
            bands = [colour(m['fill']) for m in seen['look'] if 'section' in m['is_a'].split() and m['tag'] == 'rect']
            self.assertEqual(set(bands), {names['strip'].lower(), names['surface'].lower()}, '%s, %s' % (theme, mode))

    def test_the_line_of_today_in_a_gantt_has_no_colour_of_mermaid_and_is_no_error(self):
        for theme, mode, names, seen in self.forms('other', 'today'):
            self.from_names(seen['look'], theme, mode, 'a gantt with today in it')
            red = [m['is_a'] or m['tag'] for m in seen['look'] if names['error'].lower() in (colour(m['fill']), colour(m['stroke']))]
            self.assertEqual(red, [], 'in the red of an error, %s, %s' % (theme, mode))

    def test_a_kind_without_a_look_is_not_hit_by_the_mark_for_what_it_is_about(self):
        for which, name in [*(('other', k) for k in WITHOUT_A_LOOK), *(('own dark', k) for k in OWN_DARK)]:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms(which, name):
                    self.assertTrue(seen['look'], 'nothing is drawn')
                    # In dark Graphite the colour of the theme is the grey that Mermaid mixes for a word of a quadrant. So nothing can be told of that one word.
                    act = {names['act'].lower(), names['act-tint'].lower()}
                    same = {'Second'} if (theme, mode, name) == ('graphite', 'dark', 'quadrant') else set()
                    self.assertEqual([m['words'] or m['is_a'] or m['tag'] for m in seen['look'] if {colour(m['fill']), colour(m['stroke'])} & act and m['words'] not in same], [], 'in the colour of the theme, %s, %s' % (theme, mode))
                    self.assertEqual([m['words'] for m in seen['look'] if m['tag'] == 'text' and m['stroke']], [], 'words with a line around them')

    def test_a_short_box_is_only_as_wide_as_its_words(self):
        for name in ('short boxes', 'short states'):
            with self.subTest(text=name):
                wide = SAW['light']['tree']['boxes'][AT['other', name]]
                self.assertEqual(len(wide), 2, 'boxes')
                for box, px in wide.items():
                    self.assertLess(px, 100, box)

    def test_after_the_fifth_the_set_begins_again_with_blue(self):
        # Mermaid gives numbers to the first eight branches of git, and to more of the others.
        for name, thing in {'pie': 'pieCircle', 'mindmap': 'node-bkg', 'journey': r'actor-\d+', 'git': 'branchLabelBkg'}.items():
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('many', name):
                    shapes = [m for m in seen['look'] if re.search(r'(?:^|\s)%s(?:\s|$)' % thing, m['is_a']) and m['id'] != 'n:root']
                    self.assertEqual([self.in_the_set(names, m['fill']) for m in shapes[:8]], [*COLOURS, *COLOURS[:3]], '%s, %s' % (theme, mode))
                    if name in ('mindmap', 'git'):
                        self.assertEqual([self.in_the_set(names, m['stroke']) for m in shapes[:8]], [*COLOURS, *COLOURS[:3]], 'the frames in %s, %s' % (theme, mode))

    def test_a_group_has_the_ground_of_a_group_and_round_corners(self):
        for name, group in {'flowchart': 'H', 'state': 'asked'}.items():
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('kind', name):
                    outer = next((m for m in seen['look'] if m['id'] == group and m['tag'] == 'rect'), None)
                    self.assertTrue(outer, 'the group is not drawn')
                    self.assertEqual(colour(outer['fill']), names['strip'].lower(), '%s, %s' % (theme, mode))
                    self.assertGreater(outer['corner'], 0, 'its corners')

    def test_the_signs_of_a_merge_and_a_reverse_have_the_colour_of_the_sheet(self):
        for theme, mode, names, seen in self.forms('kind', 'git'):
            for sign, part in (('commit-merge', 'fill'), ('commit-reverse', 'stroke')):
                shapes = [m for m in seen['look'] if sign in m['is_a'].split()]
                self.assertTrue(shapes, 'no ' + sign)
                self.assertEqual({colour(m[part]) for m in shapes}, {names['surface'].lower()}, '%s in %s, %s' % (sign, theme, mode))

    def test_a_gantt_has_the_larger_words(self):
        for saw in SAW.values():
            place = saw['tree']['places'][AT['kind', 'gantt']]
            for m in saw['tree']['forms']['forest light'][AT['kind', 'gantt']]['look']:
                if m['tag'] == 'text':
                    self.assertGreaterEqual(m['size'] * place['width'] / place['own'], 12.5, '"%s", on a page of 900 px' % m['words'])

    def test_the_branches_of_a_mind_map_have_the_set_in_its_order_and_its_middle_is_neutral(self):
        for theme, mode, names, seen in self.forms('kind', 'mindmap'):
            middle = [m for m in seen['look'] if m['id'] == 'n:root']
            self.assertTrue(middle)
            self.assertEqual({self.in_the_set(names, m[part]) for m in middle for part in ('fill', 'stroke')}, {''}, 'the middle in %s, %s' % (theme, mode))
            branches = [m for m in seen['look'] if 'node-bkg' in m['is_a'].split() and m['id'] != 'n:root']
            self.assertEqual(self.order(names, branches), list(COLOURS), '%s, %s' % (theme, mode))
            found = {m['id']: self.in_the_set(names, m['fill']) for m in branches}
            self.assertEqual((found['n:Hours'], found['n:Repair']), (found['n:Laundry'], found['n:Bikes']), 'what hangs on a branch has its colour')

    def test_the_colours_of_a_journey_say_who_and_nothing_else(self):
        for theme, mode, names, seen in self.forms('kind', 'journey'):
            who = [m for m in seen['look'] if re.search(r'\bactor-\d', m['is_a'])]
            self.assertEqual(self.order(names, who), ['blue', 'green', 'violet'], '%s, %s' % (theme, mode))
            others = [m['is_a'] or m['tag'] for m in seen['look'] if m not in who and (self.in_the_set(names, m['fill']) or self.in_the_set(names, m['stroke']))]
            self.assertEqual(others, [], '%s, %s' % (theme, mode))

    def test_a_frame_or_a_guide_line_that_means_nothing_is_thin_and_not_dashed(self):
        # A dashed line is an answer, or something that happens only sometimes. Mermaid also draws these dashed, or thick and black.
        for name, which, colour_of, count in (('sequence', 'loopLine', 'quiet-line', 9), ('journey', 'task-line', 'line', 4),
                                              ('journey', 'activity-line', 'muted', 1), ('git', 'branch', 'line', 3)):
            with self.subTest(kind=name, line=which):
                for theme, mode, names, seen in self.forms('kind', name):
                    lines = [m for m in seen['look'] if m['tag'] == 'line' and which in m['is_a'].split()]
                    self.assertEqual(len(lines), count, 'lines that were found')
                    self.assertEqual({(m['dash'], m['width'], colour(m['stroke'])) for m in lines}, {('none', '1.5px', names[colour_of].lower())}, '%s, %s' % (theme, mode))

    def test_the_head_of_the_arrow_of_time_is_as_grey_as_its_line(self):
        for theme, mode, names, seen in self.forms('kind', 'journey'):
            heads = [colour(m['fill']) for m in seen['look'] if 'arrowhead' in m['is_a'].split()]
            self.assertEqual(heads, [names['muted'].lower()], '%s, %s' % (theme, mode))

    def test_an_answer_and_what_happens_only_sometimes_stay_dashed(self):
        for theme, mode, names, seen in self.forms('kind', 'sequence'):
            answers = [m for m in seen['look'] if 'messageLine1' in m['is_a'].split()]
            self.assertTrue(answers and all(m['dash'] != 'none' for m in answers), '%s, %s' % (theme, mode))
        for theme, mode, names, seen in self.forms('kind', 'flowchart'):
            self.assertTrue([m for m in seen['look'] if m['tag'] == 'path' and m['stroke'] and m['dash'] != 'none'], '%s, %s' % (theme, mode))

    def test_who_takes_part_in_a_sequence_is_named_once(self):
        # Mermaid would write the names below once more.
        for theme, mode, names, seen in self.forms('kind', 'sequence'):
            self.assertEqual([m['words'] for m in seen['look'] if m['words'] in ('Anna', 'Erik')], ['Anna', 'Erik'], '%s, %s' % (theme, mode))

    def test_the_branches_of_git_have_the_set_in_its_order_and_a_commit_that_of_its_branch(self):
        for theme, mode, names, seen in self.forms('kind', 'git'):
            labels = [m for m in seen['look'] if 'branchLabelBkg' in m['is_a'].split()]
            self.assertEqual(self.order(names, labels), ['blue', 'green', 'violet'], '%s, %s' % (theme, mode))
            commits = {}
            for m in seen['look']:
                if 'commit' in m['is_a'].split():
                    commits.setdefault(m['id'], self.in_the_set(names, m['fill']))
            self.assertEqual({k: commits[k] for k in ('one', 'two', 'three', 'four', 'five')},
                             {'one': 'blue', 'two': 'green', 'three': 'green', 'four': 'violet', 'five': 'blue'}, '%s, %s' % (theme, mode))


class MermaidsOwnDark(Diagrams):
    """The kinds that nobody could read in dark with the names of the Design System, each in a tree of its own, as Towpath draws. In dark
    they have the colours of Mermaid's own dark theme, and in light those of the Design System. So they are drawn again when that changes."""
    forms = EachKind.forms

    def colours(self, drawing):
        return {(m['tag'], part, colour(m[part])) for m in drawing for part in ('fill', 'stroke') if m[part]}

    def test_in_dark_each_has_the_colours_of_mermaids_own_dark_theme_in_every_theme(self):
        self.assertIsNone(SAW['light']['alone'].get('sorry'), 'Mermaid could not draw by itself')
        for name in OWN_DARK:
            with self.subTest(kind=name):
                its = self.colours(SAW['light']['alone']['looks'][name])
                self.assertTrue(its, 'Mermaid draws nothing by itself')
                for theme, mode, names, seen in self.forms('own dark', name):
                    if mode == 'dark':
                        self.assertTrue(seen['look'], 'nothing is drawn')
                        self.assertEqual(self.colours(seen['look']) - its, set(), 'colours that Mermaid does not have in its own dark theme, in ' + theme)

    def test_in_dark_every_word_can_be_read_but_for_one_in_a_cynefin(self):
        for name in OWN_DARK:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('own dark', name):
                    if mode == 'dark':
                        self.assertTrue(seen['read'], 'no words')
                        for sheet in ('surface', 'ground'):
                            pale = too_pale(seen['read'], names[sheet])
                            if name == 'cynefin' and len(pale) == 1 and min(pale.values()) >= 2.25:
                                continue
                            self.assertEqual(pale, {}, 'words on --%s in %s' % (sheet, theme))

    def test_in_light_the_words_can_be_read_as_before(self):
        for name in [k for k in OWN_DARK if k not in PALE_IN_LIGHT]:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('own dark', name):
                    if mode == 'light':
                        self.assertEqual([too_pale(seen['read'], names[sheet]) for sheet in ('surface', 'ground')], [{}, {}], 'words on --surface and on --ground in ' + theme)

    def test_in_light_each_has_the_names_of_the_design_system_as_before(self):
        # Beside the same text, drawn without a word from mermaid.js on how.
        for name in OWN_DARK:
            with self.subTest(kind=name):
                for (theme, mode, names, seen), (*_, plain) in zip(self.forms('own dark', name), self.forms('own dark, plain', name), strict=True):
                    if mode == 'light':
                        self.assertEqual(seen['look'], plain['look'], theme)

    def test_in_light_five_kinds_look_exactly_as_they_did_before(self):
        # test_diagrams_light.json says how they looked in c7bd15b, before any kind was drawn again.
        before = json.loads((HERE / 'test_diagrams_light.json').read_text())
        self.assertEqual(sorted(before), sorted(KEPT_IN_LIGHT))
        for name in KEPT_IN_LIGHT:
            for computer, saw in SAW.items():
                with self.subTest(kind=name, computer=computer):
                    self.assertEqual(in_all_themes({theme: saw['tree']['forms'][theme + ' light'][AT['own dark', name]]['look'] for theme in THEMES_BEFORE}), before[name])

    def test_in_dark_the_flows_of_a_sankey_can_be_seen_and_its_words_can_be_read_through_them(self):
        # The flows lie above the words and mix with them, so this comes from the pixels.
        self.assertIsNone(SAW['light']['painted'].get('sorry'), 'the sankey was not painted')
        for theme, seen in SAW['light']['painted']['forms'].items():
            with self.subTest(theme=theme):
                self.assertEqual(sorted(seen['words']), ['Garden 5', 'Guests 10', 'Laundry 15'])
                self.assertEqual(len(seen['flows']), 2)
                for word, pairs in seen['words'].items():
                    self.assertTrue(pairs)
                    self.assertGreaterEqual(min(design_system.contrast(*pair.split()) for pair in pairs), 4.5, 'the word "%s"' % word)
                for flow in seen['flows']:
                    self.assertGreaterEqual(min(design_system.contrast(one, seen['sheet']) for one in flow), 1.5, 'a flow beside the sheet, where 1 is the same colour')

    def test_none_lies_on_a_sheet_of_its_own(self):
        for (which, name), at in AT.items():
            if which in ('kind', 'other', 'own dark'):
                with self.subTest(text=which, kind=name):
                    for theme, mode, names, seen in self.forms(which, name):
                        self.assertEqual(seen['sheet'], ['rgba(0, 0, 0, 0)', 'none'], 'its ground and its shadow in %s, %s' % (theme, mode))

    def test_it_is_drawn_again_when_light_and_dark_change_and_not_when_only_the_theme_does(self):
        for name in OWN_DARK:
            with self.subTest(kind=name):
                for saw in SAW.values():
                    self.assertIsNone(saw['tree'].get('sorry'), 'the page could not draw')
                    # The page is light when it draws for the first time.
                    last, wanted, times, seen = 'light', 1, [], []
                    for form, all_seen in saw['tree']['forms'].items():
                        mode = form.split()[1]
                        wanted, last = wanted + (mode != last), mode
                        times.append((form, wanted))
                        seen.append((form, all_seen[AT['own dark', name]]['times']))
                    self.assertEqual(seen, times, 'how often it was drawn until then')

    def test_no_other_kind_is_ever_drawn_again(self):
        for (which, name), at in AT.items():
            if which not in ('own dark', *SAID):
                with self.subTest(text=which, kind=name):
                    for theme, mode, names, seen in self.forms(which, name):
                        self.assertEqual((seen['times'], seen['same']), (1, True), 'how often it was drawn, and whether its svg is the first one, in %s, %s' % (theme, mode))

    def test_a_text_cannot_change_the_theme(self):
        for where in SAID:
            for name in OWN_DARK:
                with self.subTest(kind=name, it_says=where):
                    for (theme, mode, names, seen), (*_, plain) in zip(self.forms(where, name), self.forms('own dark', name), strict=True):
                        self.assertEqual(seen['look'], plain['look'], '%s, %s' % (theme, mode))
                        if mode == 'dark':
                            self.assertEqual(self.colours(seen['look']) - self.colours(SAW['light']['alone']['looks'][name]), set(), 'colours that Mermaid does not have in its own dark theme, in ' + theme)


class WhatMermaidJsGives(unittest.TestCase):
    """loomMermaid.how and loomMermaid.draw, for whoever builds a page."""
    OWN = {'config': {'theme': 'dark', 'output': {'cssVariables': False}}}

    def given(self):
        for computer, saw in SAW.items():
            self.assertIsNone(saw['gives'].get('sorry'), 'the page came to no end')
            yield computer, saw['gives']

    def test_how_gives_mermaids_own_dark_in_dark_and_nothing_in_light(self):
        """In dark as the color-scheme of the root says, and where that allows both, as the computer says."""
        for name in ASKED_OWN:
            with self.subTest(text=name):
                for computer, seen in self.given():
                    for scheme, mode in SCHEMES.items():
                        self.assertEqual(seen['how'][scheme][name], 'thing 0' if (mode or computer) == 'dark' else 'nothing', '%s, on a computer that is %s' % (scheme, computer))

    def test_what_how_gives_is_always_the_same_object_with_nothing_else_in_it(self):
        for computer, seen in self.given():
            self.assertEqual(seen['things'], [self.OWN], 'everything that it ever gave')

    def test_how_gives_nothing_for_a_kind_that_follows_by_itself(self):
        for computer, seen in self.given():
            for scheme in SCHEMES:
                self.assertEqual({name: seen['how'][scheme][name] for name in ASKED_OTHER}, dict.fromkeys(ASKED_OTHER, 'nothing'), '%s, on a computer that is %s' % (scheme, computer))

    def test_what_how_gives_cannot_loosen_a_drawing(self):
        def names(thing):
            return {k for one in (thing.values() if isinstance(thing, dict) else thing) if isinstance(one, (dict, list)) for k in names(one)} | (set(thing) if isinstance(thing, dict) else set())
        for computer, seen in self.given():
            self.assertTrue(seen['things'], 'it never gave anything')
            self.assertLessEqual({'securityLevel', 'secure', 'themeCSS', 'suppressErrorRendering'}, set(seen['secure']))
            for thing in seen['things']:
                self.assertEqual(names(thing) & {'securityLevel', *seen['secure']} - {'theme'}, set(), 'names in %s that a text cannot change either' % thing)

    def test_how_reads_light_or_dark_at_that_moment(self):
        for computer, seen in self.given():
            self.assertEqual(seen['moments'], ['thing 0', 'nothing', 'thing 0'], 'in dark, light and dark')

    def test_how_never_fails(self):
        for computer, seen in self.given():
            self.assertEqual(len(seen['none']), 2 * (len(NONE) + 3))
            self.assertEqual([one for one in seen['none'] if one[1].startswith('it fails')], [])
            self.assertEqual({it for text, it in seen['none'] if text.startswith('light')}, {'nothing'}, 'in light')

    def played(self, name):
        """(computer, what was seen), with 'dark' for a call with what "how" gives in dark, and 'light' for one with nothing."""
        for computer, seen in self.given():
            says = {'nothing': 'light', 'thing 0': 'dark'}
            yield computer, {**seen['plays'][name], 'calls': [says.get(c, c) for c in seen['plays'][name]['calls']]}

    def test_draw_calls_at_once_and_gives_the_promise_back(self):
        for one in PLAYS:
            for computer, seen in self.played(one['name']):
                self.assertEqual((seen['at_once'], seen['end']), (1, 'call 1 fails' if one['fails'] == 1 else 'drawing 1'), one['name'])

    def test_draw_calls_again_each_time_that_light_and_dark_change(self):
        for computer, seen in self.played('light and dark change'):
            self.assertEqual(seen['calls'], ['light', 'dark', 'light'])

    def test_draw_calls_again_when_the_computer_changes(self):
        for computer, seen in self.played('the computer changes'):
            # A dark computer is dark at the start and in the end, too.
            self.assertEqual(seen['calls'], ['light', 'dark', 'light'] if computer == 'light' else ['dark', 'light', 'dark', 'light', 'dark'], 'on a computer that is ' + computer)

    def test_draw_does_not_call_again_when_nothing_changes_for_the_drawing(self):
        for name, calls in {'a kind that follows by itself': ['light'], 'the theme changes, in dark': ['dark'], 'the computer changes while light is picked': ['light']}.items():
            with self.subTest(play=name):
                for computer, seen in self.played(name):
                    self.assertEqual(seen['calls'], calls)

    def test_draw_makes_one_drawing_after_the_other_and_the_last_one_is_right(self):
        for name, last in {'a change while the first drawing is made': 'dark', 'there and back while it is drawn': 'light', 'there, back and there while it is drawn': 'dark'}.items():
            with self.subTest(play=name):
                for computer, seen in self.played(name):
                    self.assertGreater(len(seen['calls']), 1, 'it did not call again')
                    self.assertEqual((seen['most'], seen['calls'][-1]), (1, last), 'how many are made at the same time, and what the last one is made with')
                    self.assertTrue(all(a != b for a, b in zip(seen['calls'], seen['calls'][1:])), 'two in a row are the same: %s' % seen['calls'])
        for computer, seen in self.played('there and back in one go'):
            self.assertEqual(seen['calls'][-1], 'light')

    def test_a_drawing_that_fails_does_not_stop_the_next_one(self):
        for name, calls in {'the first drawing fails': ['light', 'dark'], 'the second drawing fails': ['light', 'dark', 'light']}.items():
            with self.subTest(play=name):
                for computer, seen in self.played(name):
                    self.assertEqual(seen['calls'], calls)


class WhenLightAndDarkChange(Diagrams):
    """The page of the Design System, a document, and an empty page with the script to copy. On each stands every kind that is drawn again, a
    flowchart, and a text that nobody can draw. Light and dark change by a press and by the computer."""
    def each_step(self, look):
        """look(what was seen, {name: drawing} of the ones that these tests put there, light or dark, theme, whether that changed light or
        dark, name of the step, computer), for each step on each page."""
        names = [k for k in CHANGING if k != 'mistake']
        for computer, saw in SAW.items():
            for page, (at, count, steps) in PAGES_THAT_CHANGE.items():
                for step, does, mode, theme, changed in steps(computer):
                    with self.subTest(page=page, step=step, computer=computer):
                        seen = saw['changing'][page]['steps'][step]
                        self.assertEqual(len(seen['drawings']), count, 'how many are drawn')
                        # The page of the Design System has its own ones first.
                        look(seen, dict(zip(names, seen['drawings'][-len(names):], strict=True)), mode, theme, changed, step, computer)

    def beside_a_tree_of_its_own(self, what):
        def look(seen, own, mode, theme, changed, step, computer):
            there = SAW[computer]['tree']['forms']['%s %s' % (theme, mode)]
            differs = [name for name in own if what(own[name]['look']) != what(there[0 if name == 'flowchart' else AT['own dark', name]]['look'])]
            self.assertEqual(differs, [], 'drawings that look different in a tree of their own in %s, %s' % (theme, mode))
        self.each_step(look)

    def test_the_shapes_of_each_have_the_right_look_after_every_change(self):
        self.beside_a_tree_of_its_own(lambda drawing: [m for m in drawing if m['tag'] != 'text'])

    def test_the_words_of_each_have_the_right_look_after_every_change(self):
        # Mermaid calls some words "label", and loom.css has a class with that name, too. And in a document the text has the class "mermaid" as the drawing in it.
        self.beside_a_tree_of_its_own(lambda drawing: [m for m in drawing if m['tag'] == 'text'])

    def test_in_dark_every_word_can_be_read_there(self):
        def look(seen, own, mode, theme, changed, step, computer):
            for name, drawing in own.items():
                if mode == 'dark':
                    self.assertRegex(colour(drawing['below']), '^#', 'what lies below it')
                    pale = too_pale(drawing['read'], colour(drawing['below']))
                    if not (name == 'cynefin' and len(pale) == 1 and min(pale.values()) >= 2.25):
                        self.assertEqual(pale, {}, '%s, on %s' % (name, colour(drawing['below'])))
        self.each_step(look)

    def test_these_are_drawn_again_when_light_and_dark_change_and_only_then(self):
        def look(seen, own, mode, theme, changed, step, computer):
            if step != 'at the start' and changed is not None:
                self.assertEqual([name for name in OWN_DARK if own[name]['kept'] == changed], [], 'drawings that were %s' % ('not made again' if changed else 'made again'))
        self.each_step(look)

    def test_no_other_kind_is_drawn_again(self):
        def look(seen, own, mode, theme, changed, step, computer):
            if step != 'at the start':
                others = [*seen['drawings'][:-len(own)], own['flowchart']]
                self.assertEqual([d['kind'] for d in others if not d['kept']], [], 'kinds whose svg is another one than before')
        self.each_step(look)

    def test_what_cannot_be_drawn_shows_its_text_all_the_time(self):
        def look(seen, own, mode, theme, changed, step, computer):
            self.assertEqual((seen['texts'], seen['left']), ([OWN_DARK_WITH_A_MISTAKE.strip()], 0), 'the texts that show, and what Mermaid left behind')
        self.each_step(look)

    def test_the_script_to_copy_makes_no_mistake(self):
        for saw in SAW.values():
            self.assertEqual(saw['changing']['a page with the script to copy']['wrong'], [])


class WhatATextSays(Diagrams):
    """The marks and the colours that the text of a Mermaid diagram gives to a box, a line or a section."""
    forms = EachKind.forms

    def test_a_mark_gives_a_box_its_look(self):
        for name in MARKED:
            for mark in EACH:
                with self.subTest(kind=name, mark=mark):
                    for theme, mode, names, seen in self.forms('marked', name):
                        box, plain = (next((m for m in of(seen['look'], b) if m['fill']), None) for b in (mark.title(), 'Plain'))
                        self.assertTrue(box and plain, 'the box is not drawn')
                        ground = {'main': 'act-tint', 'out': None, 'work': 'act-tint', **dict.fromkeys(('you', 'planned', 'stopped', 'done'), 'list')}.get(mark, 'd-%s-fill' % mark)
                        frame = {'main': 'act', 'out': None, 'work': 'act', 'you': 'you-edge', 'planned': 'line', 'stopped': 'ink-2', 'done': 'quiet-line'}.get(mark, 'd-' + mark)
                        self.assertEqual((colour(box['fill']), colour(box['stroke'])),
                                         (names[ground].lower(), names[frame].lower()) if ground else (colour(plain['fill']), colour(plain['stroke'])), '%s, %s' % (theme, mode))
                        self.assertEqual((box['dash'] != 'none', plain['dash'] != 'none'), (mark == 'out', False), 'a dashed frame')

    def test_a_box_with_a_state_looks_as_it_does_by_hand(self):
        for name in MARKED:
            for mark in STATES:
                with self.subTest(kind=name, mark=mark):
                    for theme, mode, names, seen in self.forms('marked', name):
                        shape, word, _ = SAW['light']['hand']['forms']['%s %s' % (theme, mode)][('store ' if name == 'store' else 'box ') + mark]
                        box = next(m for m in of(seen['look'], mark.title()) if m['fill'])
                        self.assertEqual((colour(box['fill']), colour(box['stroke']), float(box['width'].removesuffix('px')), box['dash']),
                                         (colour(shape['fill']), colour(shape['stroke']), shape['width'], shape['dash']), 'ground, frame, its width and dashes in %s, %s' % (theme, mode))
                        words = [m for m in seen['look'] if m['box'] == mark.title() and m['tag'] == 'text']
                        self.assertTrue(words, 'no words')
                        self.assertEqual({colour(m['fill']) for m in words}, {colour(word['fill'])}, 'the words in %s, %s' % (theme, mode))

    def test_a_mark_draws_no_line_around_the_words(self):
        # The rows of an er table stand in a group that has the frame of the mark, and words take a line from what they stand in.
        for name in MARKED:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('marked', name):
                    self.assertEqual([m['words'] for m in seen['look'] if m['tag'] == 'text' and m['stroke']], [], 'words with a line around them in %s, %s' % (theme, mode))

    def test_a_colour_that_the_text_names_shows_as_it_is_written_in_every_theme(self):
        for name, (text, wanted) in OWN.items():
            with self.subTest(text=name):
                for theme, mode, names, seen in self.forms('own', name):
                    has, words = set(), {}
                    for m in (m for m in seen['look'] if not a_circle(m)):
                        for one in {m['box'], m['id'], '*'}:
                            if m['tag'] == 'text':
                                words.setdefault(one, set()).add(colour(m['fill']))
                            else:
                                has |= {(one, part, colour(m[part])) for part in ('fill', 'stroke')}
                    has |= {(one, 'words', *colours) for one, colours in words.items() if len(colours) == 1}
                    self.assertEqual(wanted - has, set(), 'colours that the text names, and that do not show in %s, %s' % (theme, mode))
                    # A box for which the text names all three has no other colour left.
                    for box in {b for b, part, _ in wanted if part == 'words'} & {b for b, part, _ in wanted if part == 'fill'} & {b for b, part, _ in wanted if part == 'stroke'}:
                        others = {c for b, part, c in has if b == box and c} - {c for b, _, c in wanted if b == box}
                        self.assertEqual(others, set(), 'other colours on "%s" in %s, %s' % (box, theme, mode))

    def test_a_group_with_a_colour_of_the_set_has_its_look(self):
        for name in GROUPS:
            for c in COLOURS:
                with self.subTest(kind=name, colour=c):
                    for theme, mode, names, seen in self.forms('groups', name):
                        group = next((m for m in seen['look'] if m['id'] == c.title() and m['tag'] == 'rect'), None)
                        self.assertTrue(group, 'the group is not drawn')
                        self.assertEqual((colour(group['fill']), colour(group['stroke'])), (names['d-%s-fill' % c].lower(), names['d-' + c].lower()), '%s, %s' % (theme, mode))

    def test_nothing_else_for_the_whole_diagram_changes_it(self):
        for what in FOR_THE_WHOLE_TOO:
            for name in KINDS:
                with self.subTest(init=what, kind=name):
                    for (theme, mode, names, seen), (*_, plain) in zip(self.forms(what, name), self.forms('kind', name), strict=True):
                        self.assertEqual(seen['look'], plain['look'], '%s, %s' % (theme, mode))
                    here, there = (SAW['light']['tree']['places'][AT[one, name]]['own'] for one in (what, 'kind'))
                    self.assertEqual(here, there, 'how wide it is')

    def test_a_colour_for_the_whole_diagram_does_not_show(self):
        for name in KINDS:
            with self.subTest(kind=name):
                for (theme, mode, names, seen), (*_, plain) in zip(self.forms('whole', name), self.forms('kind', name), strict=True):
                    self.from_names(seen['look'], theme, mode, name)
                    self.assertEqual(seen['look'], plain['look'], '%s, %s' % (theme, mode))


class TheTenLooks(Diagrams):
    """Ten looks of single shapes, each in every theme, light and dark. Everything else stays as it was before them."""
    forms = EachKind.forms

    def in_every_form(self, which, name, wrong):
        """wrong(what was seen, names of the colours, form) finds nothing in any form of the page. If it does, the message names each form where it did."""
        with self.subTest(text=name, of=which):
            found = {}
            for theme, mode, names, seen in self.forms(which, name):
                self.assertTrue(seen['look'], 'nothing is drawn')
                its = wrong(seen, {k: v.lower() for k, v in names.items()}, (theme, mode))
                if its:
                    found.setdefault('%s %s' % (theme, mode), its)
            if found:
                self.fail('wrong in %s. In the first one: %s' % (', '.join(found), str(next(iter(found.values())))[:1000]))

    def looks(self, which, name):
        return {(theme, mode): seen['look'] for theme, mode, names, seen in self.forms(which, name)}

    def corner(self, seen, box):
        """The smaller radius of the corners that the ground of a box has."""
        its = next(m for m in of(seen['look'], box) if m['tag'] == 'rect')
        return min(its['corner'], its['corner_down'])

    def gantts(self):
        return [(which, name) for (which, name), at in AT.items() if which in ('kind', 'other', 'page', 'ten') and Site.sources[at].lstrip().startswith('gantt')]

    def test_the_free_days_of_a_gantt_have_the_ground_of_a_note(self):
        notes = {form: {colour(m['fill']) for m in look if 'note' in m['is_a'].split()} for form, look in self.looks('kind', 'sequence').items()}
        def wrong(seen, names, form):
            free = [m for m in seen['look'] if 'exclude-range' in m['is_a'].split()]
            self.assertGreaterEqual(len(free), 2, 'free days that are drawn')
            self.assertEqual(notes[form], {names['quiet-tint']}, 'the ground of a note')
            return sorted({'%s, of which %s comes through' % (colour(m['fill']), m['solid']) for m in free if (colour(m['fill']), m['solid']) != (names['quiet-tint'], 1)})
        for name in ('gantt', 'gantt without a link', 'gantt, single free days'):
            self.in_every_form('ten', name, wrong)

    def test_every_word_of_a_gantt_can_be_read_from_its_beginning_to_its_end(self):
        self.assertLessEqual({'gantt', 'today', 'gantt without a link', 'gantt, single free days'}, {name for which, name in self.gantts()})
        for which, name in self.gantts():
            self.in_every_form(which, name, lambda seen, names, form: too_pale(seen['along'], names['surface']) or too_pale(seen['along'], names['ground']))

    def test_words_of_these_gantts_do_lie_on_free_days(self):
        # If none did, the test before this one would have nothing to look at.
        long = {'beside with a link and a long name 2', 'beside without one, also long 2'}
        for name, some in {'gantt': long, 'gantt without a link': long, 'gantt, single free days': {'A long name for one day'}}.items():
            def wrong(seen, names, form):
                free = next(m['fill'] for m in seen['look'] if 'exclude-range' in m['is_a'].split())
                return some - {word['words'] for word in seen['along'] if free in [ground for ground, solid in word['on']]}
            self.in_every_form('ten', name, wrong)

    def test_the_words_of_a_task_with_a_link_have_the_colour_of_all_others_and_a_line_below(self):
        def wrong(seen, names, form):
            words = {m['id']: m for m in seen['look'] if m['tag'] == 'text' and m['id'] in {id for id, *_ in WORK}}
            self.assertEqual(len(words), len(WORK), 'tasks with words')
            self.assertEqual({colour(m['fill']) for id, m in words.items() if id[0] == 'p'}, {names['ink']}, 'the words of tasks without a link')
            return [(m['words'], colour(m['fill']), 'a line below' if m['underlined'] else 'no line') for id, m in words.items() if (colour(m['fill']), m['underlined']) != (names['ink'], id[0] == 'l')]
        self.in_every_form('ten', 'gantt', wrong)

    def test_nothing_without_a_link_has_a_line_below(self):
        its = {id for id, *_ in WORK if id[0] == 'l'} | {'vl'}
        for which, name in AT:
            if which in ('kind', 'marked', 'shaped', 'linked', 'ten'):
                self.in_every_form(which, name, lambda seen, names, form: [m['words'] for m in seen['look'] if m['underlined'] and (name != 'gantt' or m['id'] not in its)])

    def test_the_words_of_a_vertical_line_have_the_colour_of_words_on_arrows(self):
        def wrong(seen, names, form):
            words = {m['id']: m for m in seen['look'] if 'vertText' in m['is_a'].split()}
            self.assertEqual(sorted(words), ['v1', 'v2', 'vl'], 'vertical lines with words')
            # The last one has a link in the first text. The plan does not say which of the two colours it has then, so both are right.
            return [(m['words'], colour(m['fill'])) for id, m in words.items() if colour(m['fill']) != names['ink-2'] and not (m['underlined'] and id == 'vl' and colour(m['fill']) == names['ink'])]
        for name in ('gantt', 'gantt without a link'):
            self.in_every_form('ten', name, wrong)

    def test_a_start_or_an_end_is_a_pill_and_no_other_box_is(self):
        for name, pills in PILLS.items():
            boxes = SAW['light']['tree']['shorter'][AT['ten', name]]
            self.assertLess(set(pills), set(boxes), 'boxes that are drawn')
            def wrong(seen, names, form):
                # The ends of a pill are half circles.
                return {box: 'corners of %s px on a box of %s px' % (self.corner(seen, box), high) for box, high in boxes.items() if (self.corner(seen, box) >= high / 2 - .1) != (box in pills)}
            self.in_every_form('ten', name, wrong)

    def test_the_ground_of_a_data_store_is_straight(self):
        for name, stores in STORES.items():
            def wrong(seen, names, form):
                return {box: 'corners of %s px' % self.corner(seen, box) for box in stores if self.corner(seen, box)}
            self.in_every_form('ten', name, wrong)

    def test_the_bar_of_a_fork_or_a_join_is_straight(self):
        # Mermaid itself takes 2 px off the corners of a bar that is 10 px thick. So it was on the picture that got the yes.
        for name, bars in BARS.items():
            def wrong(seen, names, form):
                return {box: 'corners of %s px' % self.corner(seen, box) for box in bars if self.corner(seen, box) > 2}
            self.in_every_form('ten', name, wrong)

    def test_a_box_with_a_link_looks_like_one_without(self):
        for (which, name), boxes in LINKED.items():
            without = self.looks(which, name)
            def wrong(seen, names, form):
                return ['%s: %s and not %s' % (now['box'] or now['id'], in_short(now), in_short(then)) for now, then in zip(seen['look'], without[form], strict=True) if now != then]
            self.in_every_form('linked', (which, name), wrong)

    def with_a_mark(self, mark, shapes):
        """The boxes with these shapes have the look that this mark gives to a box: its ground, its frame, and the colour of its words."""
        without = self.looks('shaped', 'plain')
        def wrong(seen, names, form):
            ground = names['act-tint'] if mark in ('main', 'work') else names['d-%s-fill' % mark] if mark in COLOURS else ''
            frame = names['d-' + mark] if mark in COLOURS else names.get({'main': 'act', 'work': 'act', 'you': 'you-edge', 'planned': 'line', 'stopped': 'ink-2'}.get(mark), '')
            out = []
            for now, then in zip([m for m in seen['look'] if not a_circle(m)], without[form], strict=True):
                has, wanted = in_short(now), in_short(then)
                if now['tag'] == 'text':
                    wanted |= {'fill': names['muted']} if mark == 'planned' else {}
                    has['weight'] = wanted['weight']
                else:
                    # The three dots of a browser have no frame. A mark leaves them as they are.
                    wanted |= {'fill': ground} if ground and then['fill'] and (now['box'], now['tag']) != ('browser', 'circle') else {}
                    wanted |= {'stroke': frame} if frame and then['stroke'] else {}
                    wanted |= {'width': '1px' if mark == 'planned' else '2px'} if mark in ('main', 'work', 'you', 'planned', 'stopped') and then['stroke'] else {}
                    wanted |= {'dash': has.get('dash', 'a dashed frame')} if mark == 'out' and then['stroke'] else {}
                if now['box'] in shapes and has != wanted:
                    out.append('%s: %s and not %s' % (now['box'], has, wanted))
            self.assertEqual({m['box'] for m in seen['look']} & set(shapes), set(shapes), 'boxes that are drawn')
            return out
        self.in_every_form('shaped', mark, wrong)

    def test_a_mark_on_a_stack_of_documents_shows_on_every_sheet(self):
        self.assertEqual({len([m for m in of(look, 'docs') if m['fill']]) for look in self.looks('shaped', 'plain').values()}, {3}, 'sheets')
        for mark in EACH:
            self.with_a_mark(mark, ['docs'])

    def test_a_marked_browser_window_keeps_its_three_dots(self):
        self.assertEqual({len([m for m in of(look, 'browser') if m['tag'] == 'circle']) for look in self.looks('shaped', 'plain').values()}, {3}, 'dots')
        for mark in EACH:
            self.with_a_mark(mark, ['browser'])

    def test_a_mark_shows_on_every_other_shape_as_before(self):
        for mark in EACH:
            self.with_a_mark(mark, [s for s in SHAPES if s not in ('docs', 'browser')])

    def test_the_words_on_every_shape_can_be_read(self):
        for mark in SHAPED:
            def wrong(seen, names, form):
                # The sign on a console is a drawing and no word.
                words = [word for word in seen['read'] if word['words'] != '>_']
                return too_pale(words, names['surface']) or too_pale(words, names['ground'])
            self.in_every_form('shaped', mark, wrong)

    def test_the_root_of_a_mindmap_without_brackets_has_no_line_below(self):
        for name in ('mindmap', 'mindmap, only a root', 'mindmap, a long root'):
            def wrong(seen, names, form):
                self.assertTrue([m for m in seen['look'] if 'node-bkg' in m['is_a'].split() and colour(m['fill']) == names['list']], 'the root is drawn')
                return ['%s, %s' % (colour(m['stroke']), m['width']) for m in seen['look'] if m['tag'] == 'line' and m['stroke'] and m['line'] and float(m['width'].removesuffix('px'))]
            self.in_every_form('ten', name, wrong)

    def test_everything_else_looks_as_it_did_before(self):
        # test_diagrams_before.json says how each shape and each word looked in d5b5bad. A colour stands there as a name of loom.css, or for
        # each form of the page when Mermaid mixed it itself. "?" stands where one of the ten looks came afterwards. The dot at the start of a flow
        # stands there as it is since it is dark (sm-circ, in two texts).
        before = json.loads((HERE / 'test_diagrams_before.json').read_text())
        self.assertEqual(sorted(before), sorted('%s: %s' % at for at in BEFORE))
        for which, name in BEFORE:
            shapes = before['%s: %s' % (which, name)]
            def wrong(seen, names, form):
                out = []
                if form[0] not in THEMES_BEFORE:
                    return out
                for now, then in zip(seen['look'], shapes, strict=True):
                    wanted = {k: v['%s %s' % form] if isinstance(v, dict) else names[v[2:]] if k in ('fill', 'stroke') and v.startswith('--') else v for k, v in then.items() if v != '?'}
                    has = {k: v for k, v in in_short(now).items() if then.get(k) != '?'}
                    if has != wanted:
                        out.append('%s: %s and not %s' % (now['box'] or now['id'] or now['is_a'], has, wanted))
                return out
            self.in_every_form(which, name, wrong)


class TheCircleOnABox(Diagrams):
    """Mermaid cannot draw the circle that says how a part stands, so loomState.mark puts it on each box with a mark of one of the five states."""
    forms = EachKind.forms

    def places(self):
        """(where, the kind, what was seen of a text of MARKED) wherever a diagram of Loom is drawn."""
        for computer, saw in SAW.items():
            self.assertIsNone(saw['tree'].get('sorry'), 'the page could not draw')
            for name in MARKED:
                i = AT['marked', name]
                yield 'in a tree of its own, ' + computer, name, {'signs': saw['tree']['forms']['forest ' + computer][i]['signs'], 'corners': saw['tree']['corners'][i]}
            document = next(d for d in saw['documents'] if d['at'].endswith('/every-mark.html'))
            for name, flow in zip(MARKED, document['flows'], strict=True):
                yield 'in a document, ' + computer, name, flow
            for page, at in WITH_STATES.items():
                for name, seen in zip(MARKED, saw['marked'][at]['drawings'][-len(MARKED):], strict=True):
                    yield 'on %s, %s' % (page, computer), name, seen

    def pairs(self, seen):
        """[(box, circle)]: each circle with the box whose upper right corner is the nearest."""
        out = []
        for circle in (seen['corners'] or {'circles': []})['circles']:
            x, y = self.middle(circle)
            out.append((min(seen['corners']['boxes'], key=lambda b: math.hypot(b['at']['right'] - x, b['at']['top'] - y)), circle))
        return out

    def middle(self, circle):
        return (circle['at']['left'] + circle['at']['right']) / 2, (circle['at']['top'] + circle['at']['bottom']) / 2

    def test_each_box_with_a_state_has_its_circle_and_no_other_box_has_one(self):
        # What a diagram is about, what is outside, a colour of the set and a plain box have none.
        for where, name, seen in self.places():
            with self.subTest(where=where, kind=name):
                self.assertEqual({b['id'] for b in seen['corners']['boxes']}, {m.title() for m in ('plain', *EACH)}, 'boxes that are drawn')
                self.assertEqual(sorted((box['id'], circle['state']) for box, circle in self.pairs(seen)), sorted((s.title(), s) for s in STATES))

    def test_it_sits_on_the_upper_right_corner_20_px_large_and_covers_no_word(self):
        for where, name, seen in self.places():
            with self.subTest(where=where, kind=name):
                pairs = self.pairs(seen)
                self.assertEqual(len(pairs), len(STATES), 'circles')
                for box, circle in pairs:
                    at, (x, y) = circle['at'], self.middle(circle)
                    self.assertAlmostEqual(at['right'] - at['left'], 20, delta=.2, msg=box['id'])
                    self.assertAlmostEqual(at['bottom'] - at['top'], 20, delta=.2, msg=box['id'])
                    if name != 'decision':
                        # The corner is round, so the middle of the circle may lie a little inside of it.
                        self.assertAlmostEqual(x, box['at']['right'], delta=5, msg=box['id'])
                        self.assertAlmostEqual(y, box['at']['top'], delta=5, msg=box['id'])
                    self.assertEqual(circle['words'], [], 'words below the circle of ' + box['id'])

    def test_all_of_it_is_seen(self):
        # The edge of a drawing cuts off what stands out, and so does the frame of a table.
        for where, name, seen in self.places():
            with self.subTest(where=where, kind=name):
                self.assertEqual({circle['state']: circle['hidden'] for _, circle in self.pairs(seen)}, dict.fromkeys(STATES, 0), 'how many of nine points something else covers or cuts off')

    def test_a_table_keeps_its_round_corners_beside_it(self):
        for where, name, seen in self.places():
            if name == 'er':
                with self.subTest(where=where):
                    self.assertEqual(len(self.pairs(seen)), len(STATES), 'circles')
                    self.assertEqual({b['id']: b['square'] for b in seen['corners']['boxes'] if b['square']}, {}, 'tables with a square corner')

    def test_it_says_its_state_as_a_word(self):
        for where, name, seen in self.places():
            with self.subTest(where=where, kind=name):
                self.assertEqual(sorted((s['state'], s['role'], s['label']) for s in seen['signs']), sorted((state, 'img', says) for state, (says, *_) in STATES.items()))

    def right(self, signs, names, where):
        """Each circle has the shapes and the colours of its state, and the styles of Mermaid change nothing on it."""
        self.assertEqual(sorted(s['state'] for s in signs), sorted(STATES), where)
        for sign in signs:
            _, points, wide, dot, ring, colours = STATES[sign['state']]
            wanted = [*points, wide, *dot, ring]
            self.assertEqual(len(sign.get('numbers', ())), len(wanted), '%s, %s: it is not one ring, one line of seven points and one dot' % (where, sign['state']))
            # Where the dot has no size, nobody sees where it is.
            wrong = [(n, a, b) for n, (a, b) in enumerate(zip(sign['numbers'], wanted)) if abs(a - b) > .05 and not (n in (15, 16) and not dot[2])]
            self.assertEqual(wrong, [], '%s, %s: its shapes (which number, is, should be)' % (where, sign['state']))
            self.assertEqual([c and colour(c) for c in sign['colours']], [n and names[n].lower() for n in colours], '%s, %s: the ring inside, its edge, the line and the dot' % (where, sign['state']))
            self.assertEqual((set(sign['solid']), set(sign['dash'])), ({1}, {'none'}), '%s, %s: it lets something through, or is dashed' % (where, sign['state']))

    def test_its_shapes_and_colours_in_every_form(self):
        for name in MARKED:
            with self.subTest(kind=name):
                for theme, mode, names, seen in self.forms('marked', name):
                    self.right(seen['signs'], names, '%s, %s' % (theme, mode))

    def test_its_shapes_and_colours_on_each_page(self):
        # A document has the colours of Forest, and does not load loom.css. The other two pages have the first theme here.
        for where, name, seen in self.places():
            with self.subTest(where=where, kind=name):
                self.right(seen['signs'], NAMES['great-grey-owl' if where.startswith('on ') else 'forest', where.rpartition(' ')[2]], where)

    def test_it_sits_on_every_shape_that_a_box_can_have_also_with_a_link(self):
        for which, of_which in (('shaped', lambda s: s), ('linked', lambda s: ('shaped', s))):
            for state in STATES:
                with self.subTest(of=which, state=state):
                    seen = {'corners': SAW['light']['tree']['corners'][AT[which, of_which(state)]]}
                    boxes, circles = {b['id']: b['at'] for b in seen['corners']['boxes']}, seen['corners']['circles']
                    self.assertEqual(set(boxes), set(SHAPES), 'boxes that are drawn')
                    self.assertEqual({c['state'] for c in circles}, {state})
                    self.assertEqual(sorted(box['id'] for box, _ in self.pairs(seen)), sorted(SHAPES), 'the box of each circle')
                    for box, circle in self.pairs(seen):
                        # Not every shape has a corner there. So it lies on the upper right part of the box, or touches it from outside.
                        at, (x, y) = box['at'], self.middle(circle)
                        self.assertTrue((at['left'] + at['right']) / 2 <= x <= at['right'] + 10 and at['top'] - 10 <= y <= (at['top'] + at['bottom']) / 2, 'the circle of %s lies at %d, %d, and the box at %s' % (box['id'], x, y, at))
                        self.assertEqual(circle['hidden'], 0, 'points of the circle of %s that are not seen' % box['id'])

    def test_a_box_with_a_link_has_one_too(self):
        for kind in ('state', 'class'):
            with self.subTest(kind=kind):
                seen = {'corners': SAW['light']['tree']['corners'][AT['linked', ('marked', kind)]]}
                self.assertEqual(sorted((box['id'], circle['state']) for box, circle in self.pairs(seen)), sorted((s.title(), s) for s in STATES))

    def test_to_mark_a_drawing_twice_adds_nothing(self):
        for saw in SAW.values():
            for name in MARKED:
                self.assertEqual(len(saw['tree']['forms']['forest light'][AT['marked', name]]['signs']), len(STATES), 'circles after the first time, ' + name)
            self.assertEqual([i for i, same in enumerate(saw['tree']['twice']) if not same], [], 'texts whose drawing is another one after the second time')

    def test_a_diagram_without_a_state_gets_none(self):
        # Also where Mermaid itself has such a word, as for a bar of a gantt that is done.
        for saw in SAW.values():
            for which, name in [*BEFORE, *(('page', i) for i, text in enumerate(PAGE_TEXTS) if not re.search(r':::(?:%s)\b' % '|'.join(STATES), text))]:
                self.assertEqual(saw['tree']['forms']['forest light'][AT[which, name]]['signs'], [], '%s: %s' % (which, name))

    def test_without_state_js_there_are_the_frames_and_no_circle(self):
        for computer, saw in SAW.items():
            for page, at in WITHOUT_STATE_JS.items():
                with self.subTest(page=page, computer=computer):
                    self.assertFalse(saw['marked'][at]['state'], 'state.js did load, so nothing was seen here')
                    drawings = saw['marked'][at]['drawings']
                    self.assertEqual(len(drawings), len(MARKED) + (len(PAGE_TEXTS) if at.endswith('index.html') else 0), 'diagrams that are drawn')
                    names = NAMES['forest' if page == 'a document' else 'great-grey-owl', computer]
                    for name, seen in zip(MARKED, drawings[-len(MARKED):], strict=True):
                        self.assertEqual(seen['signs'], [])
                        frames = {s: colour(next(m for m in of(seen['look'], s.title()) if m['fill'])['stroke']) for s in STATES}
                        self.assertEqual(frames, {s: names[n].lower() for s, n in (('planned', 'line'), ('work', 'act'), ('you', 'you-edge'), ('stopped', 'ink-2'), ('done', 'quiet-line'))}, name)


class TheStartOfAFlow(Diagrams):
    """A flow begins with a dot and ends with a ring. The dot is as dark as in a diagram of states. How a ring and all else look stands in TheTenLooks."""
    forms = EachKind.forms

    def test_the_dot_is_as_dark_as_in_a_diagram_of_states(self):
        for name, (_, starts, ends) in DOTS.items():
            with self.subTest(text=name):
                for (theme, mode, names, seen), (*_, states) in zip(self.forms('dots', name), self.forms('kind', 'state'), strict=True):
                    there = next(m for m in states['look'] if m['tag'] == 'circle')
                    self.assertEqual((colour(there['fill']), colour(there['stroke'])), (names['muted'].lower(),) * 2, 'the start of a diagram of states')
                    for box in starts:
                        self.assertEqual([(m['tag'], m['fill'], m['stroke']) for m in of(seen['look'], box)], [('circle', there['fill'], there['stroke'])], 'the start %s in %s, %s' % (box, theme, mode))

    def test_the_ring_at_the_end_stays_as_it_was(self):
        for name, (_, starts, ends) in DOTS.items():
            with self.subTest(text=name):
                for theme, mode, names, seen in self.forms('dots', name):
                    for box in ends:
                        self.assertEqual([(m['tag'], colour(m['fill']), colour(m['stroke'])) for m in of(seen['look'], box)],
                                         [('circle', names[n].lower(), names['quiet-line'].lower()) for n in ('list', 'quiet-line')], 'the end %s in %s, %s' % (box, theme, mode))


class TheFlowsOfTheDocuments(Diagrams):
    """The documents of the site draw a start, an end and a decision as the Design System says it."""
    def drawings(self, source):
        """The drawings of a document, as Forest shows them in light: [(its look, {box: its words}, how high the ground of each box is)]."""
        self.assertIn(source, DOCUMENTS, 'documents with a diagram')
        for i in DOCUMENTS[source]:
            look = SAW['light']['tree']['forms']['forest light'][i]['look']
            yield look, {m['box']: m['words'] for m in look if m['tag'] == 'text' and m['box']}, SAW['light']['tree']['shorter'][i]

    def ways(self, look, start, end):
        """Whether an arrow goes from one box to the other."""
        return any(m['id'].startswith('L_%s_%s_' % (start, end)) for m in look)

    def test_none_has_a_pill(self):
        pills = {}
        for source in DOCUMENTS:
            for look, words, high in self.drawings(source):
                for box in high:
                    if any(m['tag'] == 'rect' and min(m['corner'], m['corner_down']) >= high[box] / 2 - .1 for m in of(look, box)):
                        pills.setdefault(source, []).append(words.get(box, box))
        self.assertEqual(pills, {})

    def rounds(self, look, words):
        """The dots and the rings of a drawing: boxes of circles alone, without a word."""
        shapes = {box: [m['tag'] for m in of(look, box)] for box in {m['box'] for m in look} - set(words) - {''}}
        return [{box for box, its in shapes.items() if its == ['circle'] * n} for n in (1, 2)]

    def test_an_end_with_a_name_is_a_box_before_a_ring(self):
        for source, names in ENDS.items():
            with self.subTest(document=source):
                found = []
                for look, words, _ in self.drawings(source):
                    rings = self.rounds(look, words)[1]
                    found += [words[box] for box in words if any(self.ways(look, box, ring) for ring in rings)]
                self.assertEqual(sorted(found), names, 'boxes with an arrow to a ring')

    def test_a_start_with_a_name_is_a_box_after_a_dot(self):
        for source, names in STARTS.items():
            with self.subTest(document=source):
                found = []
                for look, words, _ in self.drawings(source):
                    dots = self.rounds(look, words)[0]
                    found += [words[box] for box in words if any(self.ways(look, dot, box) for dot in dots)]
                self.assertEqual(sorted(found), names, 'boxes with an arrow from a dot')

    def test_what_decides_nothing_is_a_box(self):
        for source, name in NO_DECISION.items():
            with self.subTest(document=source):
                found = 0
                for look, words, _ in self.drawings(source):
                    if name in words.values():
                        box, plain = (next(b for b, w in words.items() if w == one) for one in (name, 'Run'))
                        self.assertEqual([in_short(m) for m in of(look, box)], [in_short(m) for m in of(look, plain)], 'the box "%s" beside the box "Run"' % name)
                        found += 1
                self.assertEqual(found, 1, 'drawings with "%s"' % name)


class TheChapterMermaid(Diagrams):
    """What the page of the Design System shows of Mermaid."""
    def test_every_kind_stands_there_drawn(self):
        for saw in SAW.values():
            self.assertEqual(sorted({CALLED.get(k, k) for k in KINDS} - set(saw['written']['kinds'])), [], 'kinds that the chapter does not show')
            self.assertEqual(len(saw['written']['kinds']), len(saw['written']['texts']), 'texts that were not drawn')

    def test_the_text_of_each_stands_there_to_copy(self):
        self.assertGreaterEqual(len(PAGE_TEXTS), len(KINDS), 'the chapter does not have a text of each kind')
        self.assertEqual([t for t, there in zip(PAGE_TEXTS, SAW['light']['written']['copied'], strict=True) if not there], [], 'texts that nobody can copy')

    def test_the_script_to_copy_draws_on_an_otherwise_empty_page(self):
        for computer, saw in SAW.items():
            seen = saw['script']
            self.assertEqual(seen['wrong'], [], 'mistakes of the script')
            self.assertEqual((seen['drawn'], seen['texts']), (1, [WITH_A_MISTAKE]), 'how many are drawn, and which texts still show')
            there = saw['tree']['forms']['great-grey-owl ' + computer][AT['kind', 'flowchart']]
            self.assertEqual(seen['look'], there['look'], 'beside the same text in a tree of its own')

    def test_each_has_the_colours_of_each_theme_and_is_the_same_drawing(self):
        self.assertGreaterEqual(len(SAW['light']['written']['kinds']), len(KINDS), 'the chapter does not show each kind')
        for saw in SAW.values():
            for form, all_seen in saw['written']['forms'].items():
                theme, mode = form.split()
                for text, seen in zip(PAGE_TEXTS, all_seen, strict=True):
                    self.from_names(seen['look'], theme, mode, text.split()[0], text)
                    self.lettered(seen['look'], text.split()[0])
                    self.assertTrue(seen['same'], '%s was drawn anew' % text.split()[0])

    def test_each_looks_the_same_in_a_tree_of_its_own(self):
        self.assertGreaterEqual(len(SAW['light']['written']['kinds']), len(KINDS), 'the chapter does not show each kind')
        for saw in SAW.values():
            for form, all_seen in saw['written']['forms'].items():
                for i, seen in enumerate(all_seen):
                    there = saw['tree']['forms'][form][AT['page', i]]
                    # A commit without a name gets another one each time.
                    self.assertEqual(*([{k: v for k, v in m.items() if k not in ('words', 'id')} for m in one['look']] for one in (seen, there)), PAGE_TEXTS[i].split()[0])

    def test_the_words_say_how_to_mark_a_box_and_what_a_text_may_name(self):
        prose = SAW['light']['written']['prose']
        # In the prose, the end of one rule and the beginning of the next stand together without a space.
        each = '\n'.join([prose, *SAW['light']['chapter']['rules']['mermaid']])
        for mark in ('main', 'out', *STATES, *COLOURS):
            self.assertRegex(each, r':::%s\b' % mark)
        for word in ('init', 'direction'):
            self.assertRegex(prose, r'(?i)\b%s' % word)

    def test_one_wider_than_the_screen_is_made_smaller_and_the_page_is_never_wider(self):
        for width, saw in SAW['light']['written']['widths'].items():
            self.assertLessEqual(saw['page'], saw['screen'], 'at %s px' % width)
            for text, place in zip(PAGE_TEXTS, saw['drawings'], strict=True):
                self.assertFalse(place['cut'], '%s is cut off at %s px' % (text.split()[0], width))
                self.assertLessEqual(place['width'], place['own'] + .5, text.split()[0])
        self.assertTrue(any(p['width'] < p['own'] - 1 for p in SAW['light']['written']['widths']['390']['drawings']), 'no drawing is wider than a phone, so nothing was seen here')


class WhenItCannotBeDrawn(unittest.TestCase):
    """The page of the Design System and a document, once without Mermaid, and once with a mistake in the first text."""
    def pages(self, which):
        self.assertGreaterEqual(len(PAGE_TEXTS), len(KINDS), 'the chapter does not have a text of each kind')
        for saw in SAW.values():
            for page, texts in (('design-system/index.html', PAGE_TEXTS), ('documents/every-kind.html', list(KINDS.values()))):
                yield page, [t.strip() for t in texts], saw['failed']['/%s/%s' % (which, page)]

    def test_every_text_shows_when_mermaid_does_not_load(self):
        for page, texts, seen in self.pages('blocked'):
            self.assertFalse(seen['mermaid'], 'Mermaid did load, so nothing was seen here')
            self.assertEqual((seen['drawn'], seen['texts'], seen['left']), (0, texts, 0), page)

    def test_only_the_text_with_a_mistake_shows_and_the_others_are_drawn(self):
        for page, texts, seen in self.pages('broken'):
            self.assertEqual((seen['drawn'], seen['texts'], seen['left']), (len(texts) - 1, [WITH_A_MISTAKE], 0), page)

    def test_all_are_drawn_soon_when_the_letters_do_not_come(self):
        for which in ('silent', 'refused'):
            for page, texts, seen in self.pages(which):
                with self.subTest(server=which, page=page):
                    self.assertEqual((seen['drawn'], seen['texts'], seen['left']), (len(texts), [], 0))


class ADocument(Diagrams):
    """The documents of the site, and two with every kind and every mark that only these tests see, have the new look: the colours of Forest."""
    def new(self, computer):
        done = [d for d in SAW[computer]['documents'] if any(f['version'] == VERSION for f in d['flows'])]
        self.assertTrue(done, 'no document shows a diagram that Mermaid %s drew' % VERSION)
        return done

    def forms(self):
        """(document, mode, diagram, what was seen): first as the computer, then after each of two presses on the switch."""
        for computer in SAW:
            other = {'light': 'dark', 'dark': 'light'}[computer]
            for d in self.new(computer):
                for flow in d['flows']:
                    for mode, seen in zip((computer, other, computer), flow['forms'], strict=True):
                        yield d, computer, mode, flow, seen

    def test_a_diagram_has_the_colours_of_forest_in_light_and_dark(self):
        for d, computer, mode, flow, seen in self.forms():
            self.from_names(seen['look'], 'forest', mode, d['at'], Site.sources[flow['text']])
            self.lettered(seen['look'], d['at'])

    def test_the_switch_changes_it_without_a_new_drawing(self):
        for d, computer, mode, flow, seen in self.forms():
            self.assertTrue(seen['same'], '%s: drawn anew for %s' % (d['at'], mode))
        for d in self.new('light'):
            for flow in d['flows']:
                light, dark, again = (f['look'] for f in flow['forms'])
                self.assertNotEqual(light, dark, d['at'])
                self.assertEqual(light, again, d['at'])

    def test_the_same_text_looks_the_same_in_a_tree_of_its_own(self):
        self.assertEqual({f['kind'] for d in self.new('light') for f in d['flows']}, {CALLED.get(k, k) for k in KINDS})
        for d, computer, mode, flow, seen in self.forms():
            there = SAW[computer]['tree']['forms']['forest ' + mode][flow['text']]
            self.assertEqual(seen['look'], there['look'], '%s, %s' % (d['at'], mode))

    def test_mermaid_is_fixed_to_its_version_and_checksum(self):
        for d in self.new('light'):
            self.fixed(d['scripts'], d['at'])

    def test_on_a_phone_a_wide_one_is_made_smaller_and_the_page_is_never_wider_than_the_screen(self):
        smaller = 0
        for d in self.new('light'):
            self.assertLessEqual(d['phone']['page'], d['phone']['screen'], d['at'])
            for place in d['phone']['drawings']:
                self.assertFalse(place['cut'], '%s: a diagram is cut off' % d['at'])
                smaller += place['width'] < place['own'] - 1
        self.assertTrue(smaller, 'no diagram is wider than a phone, so nothing was seen here')

    def test_the_text_around_it_stays_as_it_was(self):
        for computer in SAW:
            for d in self.new(computer):
                self.assertEqual([s for s in d['styles'] if 'loom.css' in s], [], '%s loads loom.css, which would restyle it' % d['at'])
                self.assertEqual(d['around'], SAW[computer]['plain'], '%s beside a document without a diagram' % d['at'])


if __name__ == '__main__':
    unittest.main()
