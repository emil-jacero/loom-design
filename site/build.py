#!/usr/bin/env python3
"""Builds the Loom design site into one folder, ready for GitHub Pages.

    python3 site/build.py _site

The site is the front page, the diagram page and every mock in mocks/.
It needs only Python, and nothing else to install.

- The front page is site/front.html. The build puts three things into it: the styles of the
  diagram page, a small copy of the overview diagram, and one card for each mock.
  So the front page always shows the diagram as it is drawn now.
- The diagram page is diagrams/platform-architecture.html. The copy on the site gets a link
  back to the front page at the start of its tabs.
- A mock is a folder in mocks/ with an index.html. A file card.json beside it gives the card
  its title, its text and its pictures. The copy on the site gets a line at the top that
  leads back to the front page.
"""
import html, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIAGRAM = ROOT / 'diagrams' / 'platform-architecture.html'
REPO = 'https://github.com/emil-jacero/loom-design'


def between(text, start, end, what):
    """The part of text from start up to end. Stops the build when a mark is missing."""
    i = text.find(start)
    j = text.find(end, i + len(start)) if i >= 0 else -1
    if i < 0 or j < 0:
        sys.exit('site/build.py: cannot find %s in %s' % (what, DIAGRAM.name))
    return text[i:j]


def diagram_parts(d):
    css = between(d, '<style>', '</style>', 'the styles')[len('<style>'):]
    markers = between(d, '<!-- The arrow heads', '<main>', 'the arrow heads')
    overview = between(d, '<section class="page" id="p-overview"', '</section>\n\n', 'the overview')
    size = re.search(r'data-w="(\d+)" data-h="(\d+)"', overview)
    figure = between(overview, '<figure>', '</figure>', 'the figure of the overview') + '</figure>'
    figure = re.sub(r'<figcaption>.*?</figcaption>', '', figure, flags=re.S)
    # The small copy is one link as a whole, so the links inside it become plain boxes.
    figure = re.sub(r'<a class="b ([^"]*)" href="[^"]*" aria-label="[^"]*"', r'<div class="b \1"', figure)
    figure = figure.replace('</a>', '</div>')
    if '<a ' in figure:
        sys.exit('site/build.py: a link is left inside the small copy of the overview')
    icons = between(d, '// The icons.', '// One page holds every diagram.', 'the script of the icons')
    icons = icons[icons.index('(function () {'):icons.rindex('})();') + 5]
    keys = re.findall(r'<section class="page" id="p-([a-z-]+)"', d)
    return {'css': css, 'markers': markers, 'figure': figure, 'w': size.group(1), 'h': size.group(2), 'icons': icons, 'keys': keys}


def mock_cards():
    cards = []
    for folder in sorted(p for p in (ROOT / 'mocks').iterdir() if (p / 'index.html').is_file()):
        card = {}
        if (folder / 'card.json').is_file():
            card = json.loads((folder / 'card.json').read_text())
        title = card.get('title')
        if not title:
            m = re.search(r'<title>(.*?)</title>', (folder / 'index.html').read_text(), re.S)
            title = html.unescape(m.group(1).strip()) if m else folder.name
        href = 'mocks/%s/' % folder.name
        pics = ''
        if card.get('picture'):
            light = href + card['picture']
            dark = href + card.get('picture_dark', card['picture'])
            alt = html.escape(card.get('alt', title), quote=True)
            pics = ('<span class="shot2"><img class="light-only" src="%s" alt="%s" loading="lazy">'
                    '<img class="dark-only" src="%s" alt="%s" loading="lazy"></span>') % (light, alt, dark, alt)
        cards.append('<a class="tile" href="%s">%s<div><h3>%s</h3><p>%s</p><span class="go">Open the mock</span></div></a>'
                     % (href, pics, html.escape(title), html.escape(card.get('text', ''))))
    return '\n    '.join(cards)


def build(out):
    d = DIAGRAM.read_text()
    parts = diagram_parts(d)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # The front page.
    page = (ROOT / 'site' / 'front.html').read_text()
    fill = {'DIAGRAM_CSS': parts['css'], 'MARKERS': parts['markers'], 'OVERVIEW': parts['figure'],
            'W': parts['w'], 'H': parts['h'], 'ICONS': parts['icons'], 'MOCKS': mock_cards(),
            'KEYS': json.dumps([k for k in parts['keys'] if k != 'overview']), 'REPO': REPO}
    for name, value in fill.items():
        mark = '{{%s}}' % name
        if mark not in page:
            sys.exit('site/build.py: site/front.html has no %s' % mark)
        page = page.replace(mark, value)
    (out / 'index.html').write_text(page)

    # The diagram page and its pictures. The copy gets a link back to the front page.
    shutil.copytree(ROOT / 'diagrams', out / 'diagrams', ignore=shutil.ignore_patterns('samples'))
    tabs = '<nav class="tabs" aria-label="Diagrams">\n'
    home = tabs + '  <a class="home" href="../">Loom design</a>\n'
    style = '.tabs a.home { margin-right: 10px; padding-left: 0; font-weight: 600; color: var(--ink); }\n.tabs a.home::after { content: "/"; margin-left: 14px; font-weight: 400; color: var(--muted); }\n</style>'
    if tabs not in d:
        sys.exit('site/build.py: cannot find the tabs in %s' % DIAGRAM.name)
    (out / 'diagrams' / DIAGRAM.name).write_text(d.replace(tabs, home, 1).replace('</style>', style, 1))

    # The mocks. Each copy gets a line at the top that leads back to the front page.
    shutil.copytree(ROOT / 'mocks', out / 'mocks')
    bar = ('<div style="display:flex;gap:10px;align-items:center;padding:6px 20px;font:500 13px system-ui,sans-serif;'
           'background:#2f5b45;color:#f4eee3">A mock from the design of Loom, with invented data.'
           '<a href="../../" style="margin-left:auto;color:#f4eee3">Back to Loom design</a></div>')
    for index in (out / 'mocks').glob('*/index.html'):
        text = index.read_text()
        text, n = re.subn(r'(<body[^>]*>)', lambda m: m.group(1) + '\n' + bar, text, count=1)
        if n:
            index.write_text(text)

    (out / '.nojekyll').touch()
    print('built %s: the front page, %d diagrams, %d mocks' % (out, len(parts['keys']), len(list((out / 'mocks').glob('*/index.html')))))


if __name__ == '__main__':
    build(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '_site').resolve())
