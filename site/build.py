#!/usr/bin/env python3
"""Builds the Loom design site into one folder, ready for GitHub Pages.

    pip install -r site/requirements.txt
    python3 site/build.py _site

What the site holds, and where each page comes from:

- index.html: the front page. Its body is site/front.html.
- diagrams/: the diagram page, diagrams/platform-architecture.html, with the header of the site on top.
- mocks/: one page with a group of cards for each product, and every mock in mocks/ as it is.
  A mock is a folder with an index.html. A file card.json beside it gives it a card, or a card for each of its areas.
- design-system/: the Design System as it is, with the header of the site above it.
- documents/: one page for each markdown file in docs/ and research/, and one for GLOSSARY.md and for deep-dives.md,
  made from the markdown. A link between two documents leads to the page on the site.

Before anything is written, site/design_system.py checks the Design System: that every text in it can be
read, that mermaid.js and state.js ask only for colours that loom.css has, and that the copies in the mocks are the same. When something is wrong, the build stops, and the site
keeps its last version.

Every page has the same header. The styles and the colours of the diagram page are taken out of
that page into diagram.css, so the whole site keeps one look.
"""
import html, json, os, pathlib, posixpath, re, shutil, sys

import markdown

import design_system

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
DIAGRAM = ROOT / 'diagrams' / 'platform-architecture.html'
REPO = 'https://github.com/emil-jacero/loom-design'
ENGINE = 'https://github.com/emil-jacero/loom-engine'  # Links into it name HEAD, the branch that the build reads as well.
# The clone of loom-engine that holds the roadmap of the engine. In the workspace it is the folder beside this repo.
ENGINE_DIR = pathlib.Path(os.environ.get('LOOM_ENGINE') or ROOT.parent / 'loom-engine').resolve()
LOOM_ROADMAP = 'docs/roadmap.md'
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">')
MARK = '<i aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 4v16M12 4v16M19 4v16M3 9h18M3 15h18"/></svg></i>'
OUTSIDE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5H5V6h5"/></svg>'


def stop(why):
    sys.exit('site/build.py: ' + why)


def between(text, start, end, what):
    """The part of text from start up to end. Stops the build when a mark is missing."""
    i = text.find(start)
    j = text.find(end, i + len(start)) if i >= 0 else -1
    if i < 0 or j < 0:
        stop('cannot find %s in %s' % (what, DIAGRAM.name))
    return text[i:j]


# The parts of the site: the name of each tab, and where it leads.
TABS = [('Architecture', 'diagrams/platform-architecture.html'), ('Roadmap', 'roadmap/'), ('Mocks', 'mocks/'),
        ('Design System', 'design-system/'), ('Documents', 'documents/')]


def header(current, up, flow=False):
    """The header of every page. `up` leads from the page to the root of the site, such as '../'."""
    def tab(name, href):
        mark = ' aria-current="page"' if name == current else ''
        return '<a href="%s%s"%s>%s</a>' % (up, href, mark, name)
    return ('<header class="site%s">\n'
            '  <a class="brand" href="%s">%sLoom design</a>\n'
            '  <nav aria-label="Site">\n    %s\n'
            '    <a href="%s" target="_blank" rel="noopener">GitHub%s<span class="sr-only"> (opens in a new tab)</span></a>\n'
            '  </nav>\n</header>') % (' flow' if flow else '', up or './', MARK, '\n    '.join(tab(*t) for t in TABS), REPO, OUTSIDE)


def page(title, current, up, body, head='', tail=''):
    """One page of the site: the header, the body in a column, and the footer."""
    return '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
%s
%s
<link rel="stylesheet" href="%sdiagram.css">
<link rel="stylesheet" href="%ssite.css">
</head>
<body>
%s
<main class="wrap">
%s
<p class="foot2">Loom is built in the open. The engine is at <a href="https://github.com/emil-jacero/loom-engine">loom-engine</a>, and this design at <a href="%s">loom-design</a>.</p>
</main>
<script src="%ssite.js"></script>
%s
</body>
</html>
''' % (html.escape(title), head, FONTS, up, up, header(current, up), body, REPO, up, tail)


# ---- the diagram page ----

def diagram_parts(d):
    css = between(d, '<style>', '</style>', 'the styles')[len('<style>'):]
    markers = between(d, '<!-- The arrow heads', '<main>', 'the arrow heads')
    overview = between(d, '<section class="page" id="p-overview"', '</section>\n\n', 'the overview')
    size = re.search(r'data-w="(\d+)" data-h="(\d+)"', overview)
    figure = between(overview, '<figure>', '</figure>', 'the figure of the overview') + '</figure>'
    figure = re.sub(r'<figcaption>.*?</figcaption>', '', figure, flags=re.S)
    # The small copy on the front page is one link as a whole, so the links inside it become plain boxes.
    figure = re.sub(r'<a class="b ([^"]*)" href="[^"]*" aria-label="[^"]*"', r'<div class="b \1"', figure)
    figure = figure.replace('</a>', '</div>')
    if '<a ' in figure:
        stop('a link is left inside the small copy of the overview')
    icons = between(d, '// The icons.', '// One page holds every diagram.', 'the script of the icons')
    icons = icons[icons.index('(function () {'):icons.rindex('})();') + 5]
    keys = re.findall(r'<section class="page" id="p-([a-z-]+)"', d)
    return {'css': css, 'markers': markers, 'figure': figure, 'w': size.group(1), 'h': size.group(2), 'icons': icons, 'keys': keys}


def build_diagrams(out, d):
    """The diagram page and its pictures. The copy on the site gets the header of the site above its tabs."""
    shutil.copytree(ROOT / 'diagrams', out / 'diagrams', ignore=shutil.ignore_patterns('samples'))
    body = re.search(r'<body[^>]*>', d)
    if not body or '</head>' not in d:
        stop('cannot find the head and the body of %s' % DIAGRAM.name)
    d = d.replace('</head>', '<link rel="stylesheet" href="../site.css">\n</head>', 1)
    d = d.replace(body.group(0), body.group(0) + '\n' + header('Architecture', '../', flow=True), 1)
    # The diagram page puts its light and dark switch at the end of its tabs. On the site it belongs in the header.
    move = '<script>document.querySelector(".site").appendChild(document.querySelector(".tabs .theme-switch"));</script>\n</body>'
    if '</body>' not in d:
        stop('cannot find the end of the body of %s' % DIAGRAM.name)
    d = d.replace('</body>', move, 1)
    (out / 'diagrams' / DIAGRAM.name).write_text(d)


# ---- the front page ----

def build_front(out, parts, documents, today):
    body = (SITE / 'front.html').read_text()
    fill = {'OVERVIEW': parts['figure'], 'W': parts['w'], 'H': parts['h'],
            'PARTS': str(len(parts['keys']) - 1), 'DOCS': str(sum(1 for d in documents if d['group'] == 'Design')),
            'TODAY': html.escape(today)}
    for name, value in fill.items():
        mark = '{{%s}}' % name
        if mark not in body:
            stop('site/front.html has no %s' % mark)
        body = body.replace(mark, value)
    keys = json.dumps([k for k in parts['keys'] if k != 'overview'])
    head = ('<meta name="description" content="The high-level design of Loom: the architecture, the roadmap, the mocks, the Design System and the documents.">\n'
            '<script>\n// The site once opened on the diagram page. An old link such as /#engine still leads to its diagram.\n'
            '(function () { var key = location.hash.slice(1); if (%s.indexOf(key) >= 0) location.replace("diagrams/platform-architecture.html#" + key); })();\n'
            '</script>') % keys
    tail = '''<script>
// The icons of the small diagram, taken from the diagram page.
%s
// The small diagram is scaled to the width it gets.
(function () {
  var page = document.querySelector('.bigpic .page');
  var scroll = page.querySelector('.scroll'), fit = page.querySelector('.fit');
  var w = Number(page.dataset.w), h = Number(page.dataset.h);
  function size() {
    var s = scroll.clientWidth / w;
    fit.style.transform = 'scale(' + s + ')';
    fit.style.marginBottom = (h * (s - 1)) + 'px';
    fit.style.marginRight = (w * (s - 1)) + 'px';
  }
  addEventListener('resize', size);
  size();
})();
</script>''' % parts['icons']
    (out / 'index.html').write_text(page('Loom design', None, '', parts['markers'] + body, head, tail))


# ---- the mocks ----

def build_mocks(out):
    """Every mock as it is, with a line at its top that leads back, and one page with their cards.

    The file card.json of a mock says what stands on that page: the product that it belongs to, and one card, or
    one card for each area of the mock, which opens it at the address "at". With "card": false a mock keeps its
    page and has no card.
    """
    shutil.copytree(ROOT / 'mocks', out / 'mocks')
    bar = ('<div class="site-line" style="display:flex;gap:10px;align-items:center;box-sizing:border-box;padding:6px 20px;font:500 13px/18px system-ui,sans-serif;background:#2f5b45;color:#f4eee3">'
           '<a href="../../" style="display:inline-flex;align-items:center;gap:8px;color:#f4eee3;font-weight:600;text-decoration:none">'
           '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
           '<path d="M5 4v16M12 4v16M19 4v16M3 9h18M3 15h18"/></svg>Loom design</a>'
           '<span>A mock, with invented data.</span>'
           '<a href="../" style="margin-left:auto;color:#f4eee3">Back to the mocks</a></div>')
    groups = {}
    for folder in sorted(p for p in (ROOT / 'mocks').iterdir() if (p / 'index.html').is_file()):
        index = out / 'mocks' / folder.name / 'index.html'
        text = index.read_text()
        text, n = re.subn(r'(<body[^>]*>)', lambda m: m.group(1) + '\n' + bar, text, count=1)
        if not n:
            stop('mocks/%s/index.html has no body' % folder.name)
        index.write_text(text)

        about = json.loads((folder / 'card.json').read_text()) if (folder / 'card.json').is_file() else {}
        if about.get('card') is False:
            continue
        said, cards = groups.setdefault(about.get('product', 'Other mocks'), ([], []))
        if about.get('areas'):
            said.append(about['text'])
        for card in about.get('areas') or [about]:
            title = card.get('title')
            if not title:
                m = re.search(r'<title>(.*?)</title>', text, re.S)
                title = html.unescape(m.group(1).strip()) if m else folder.name
            pics = ''
            if card.get('picture'):
                for name in (card['picture'], card.get('picture_dark', card['picture'])):
                    if not (folder / name).is_file():
                        stop('mocks/%s/card.json names the picture %s, which is not there' % (folder.name, name))
                alt = html.escape(card.get('alt', title), quote=True)
                pics = ('<span class="shot2"><img class="light-only" src="%s/%s" alt="%s" loading="lazy">'
                        '<img class="dark-only" src="%s/%s" alt="%s" loading="lazy"></span>'
                        % (folder.name, card['picture'], alt, folder.name, card.get('picture_dark', card['picture']), alt))
            cards.append('<a class="tile" href="%s/%s">%s<div><h3>%s</h3><p>%s</p><span class="go">%s</span></div></a>'
                         % (folder.name, html.escape(card.get('at', ''), quote=True), pics, html.escape(title), html.escape(card.get('text', '')),
                            'Open it here' if about.get('areas') else 'Open the mock'))
    body = '<h1>Mocks</h1>\n<p class="intro">Screens you can click through. They test the design on a real screen, with invented data.</p>\n'
    for product, (said, cards) in groups.items():
        body += '<section class="product">\n<h2>%s</h2>\n%s<div class="cards">\n%s\n</div>\n</section>\n' % (
            html.escape(product), ''.join('<p>%s</p>\n' % html.escape(s) for s in said), '\n'.join(cards))
    (out / 'mocks' / 'index.html').write_text(page('Mocks of Loom', 'Mocks', '../', body))
    return sum(len(cards) for _, cards in groups.values())


# ---- the Design System ----

def bar_styles(css):
    """The styles of the header of the site, for a page with a look of its own.

    Both looks name their colours alike, such as --ground. So here the colours of the site stand on the header alone,
    and follow the light or dark of the page, which the Design System keeps in data-mode.
    """
    light = re.search(r'^:root \{\n(.*?)^\}', css, re.S | re.M)
    dark = re.search(r'^:root\[data-theme="dark"\] \{\n(.*?)^\}', css, re.S | re.M)
    switch = re.findall(r'^\.theme-switch[^{]*\{.*?\}$', css, re.S | re.M)
    own = re.search(r'/\* The header \*/\n(.*?)^\.wrap ', (SITE / 'site.css').read_text(), re.S | re.M)
    if not (light and dark and switch and own):
        stop('cannot find the colours or the styles of the header for the page of the Design System')
    return ('.site {\n%s  color: var(--ink); font: 16px/1.45 var(--font-body);\n}\n'
            '@media (prefers-color-scheme: dark) {\n:root:not([data-mode="light"]) .site {\n%s}\n}\n'
            ':root[data-mode="dark"] .site {\n%s}\n%s%s\n'
            '/* In a wide window the header stays at the top, so a link into the page stops below it. */\n@media (min-width: 1001px) { .topic { scroll-margin-top: 80px; } }\n'
            % (light.group(1), dark.group(1), dark.group(1), own.group(1), '\n'.join(switch)))


def build_design_system(out, css):
    """The Design System as it is, with the header of the site above it. The light and dark switch of the header
    and the choice on the page hold the same value, data-mode."""
    shutil.copytree(ROOT / 'design-system', out / 'design-system')
    index = out / 'design-system' / 'index.html'
    text, n = re.subn(r'</head>\s*<body>', lambda m: '<style>\n%s</style>\n</head>\n<body>\n%s\n<script src="../site.js" data-holds="mode"></script>'
                      % (bar_styles(css), header('Design System', '../')), index.read_text(), count=1)
    if not n:
        stop('design-system/index.html has no head and body')
    index.write_text(text)


# ---- the documents ----

def document_list():
    """Every markdown file that becomes a page: where it is in the repo, and where it goes on the site."""
    docs = []
    for path in sorted((ROOT / 'docs').glob('*.md')):
        docs.append({'source': 'docs/' + path.name, 'target': 'documents/%s.html' % path.stem, 'group': 'Design'})
    # The heading of the glossary is the name of the repo, so its name in the list is set here.
    docs.append({'source': 'GLOSSARY.md', 'target': 'documents/glossary.html', 'group': 'Words',
                 'name': 'Glossary', 'about': 'The words of the design, each with one meaning.'})
    docs.append({'source': 'deep-dives.md', 'target': 'documents/deep-dives.html', 'group': 'Research'})
    for path in sorted((ROOT / 'research').glob('*.md')):
        docs.append({'source': 'research/' + path.name, 'target': 'documents/research/%s.html' % path.stem, 'group': 'Research'})
    return docs


def relink(text, source, target, targets):
    """Turns each link of a document, which is written for the repo, into one that works on the site."""
    def fix(m):
        attr, href = m.group(1), m.group(2)
        if re.match(r'[a-z]+:|#|//', href):
            return m.group(0)
        path, _, frag = href.partition('#')
        repo = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        folder = path.endswith('/') or (ROOT / repo).is_dir()
        if repo in targets:
            site = targets[repo]
        elif repo.split('/')[0] in ('diagrams', 'mocks', 'design-system') and (ROOT / repo).exists():
            site = repo + ('/' if folder else '')
        else:
            # Not on the site: the link leads to the file on GitHub.
            return '%s="%s/%s/main/%s%s"' % (attr, REPO, 'tree' if folder else 'blob', repo, '#' + frag if frag else '')
        rel = posixpath.relpath(site, posixpath.dirname(target)) + ('/' if site.endswith('/') else '')
        return '%s="%s%s"' % (attr, rel, '#' + frag if frag else '')
    return re.sub(r'\b(href|src)="([^"]*)"', fix, text)


MERMAID = '''<script src="https://cdn.jsdelivr.net/npm/mermaid@13.0.0/dist/mermaid.min.js" integrity="sha384-TxQHtmX41zT7+Usuq2Lc2q3Scx8O5jnvSSzQp9Gc4i6ikEsihcZ8gi3eLehP3b5F" crossorigin="anonymous"></script>
<script src="%sdesign-system/mermaid.js"></script>
<script src="%sdesign-system/state.js"></script>
<script>
// A diagram written as mermaid text in the document is drawn here, with the look of the Design System. It follows light and dark
// by itself, and the kinds that cannot are drawn again. Until it is drawn, and when it cannot be, its text shows.
(async function () {
  if (!window.mermaid || !mermaid.render || !window.loomMermaid) return;
  var look = document.createElement('style');
  look.textContent = loomMermaid.look;
  document.head.appendChild(look);
  mermaid.initialize(loomMermaid.settings);
  // Mermaid measures the words, so the letters have to be there first. Without them it is drawn after some seconds, and all at once,
  // because Mermaid itself waits for them too, for each drawing anew.
  await loomMermaid.letters();
  document.querySelectorAll('pre.mermaid').forEach(async function (block, n) {
    var text = block.textContent;
    try {
      await loomMermaid.draw(text, async function (how) { block.innerHTML = (await mermaid.render('mermaid-' + n, text, how)).svg; });
      if (window.loomState) loomState.mark(block);
    } catch (e) {}
  });
})();
</script>'''


def diagram_names():
    """The names of loom.css that mermaid.js and state.js use, with the colours of Forest, for the diagrams in a document.
    A document does not load loom.css itself, because that would restyle its text."""
    css = re.sub(r'/\*.*?\*/', '', (ROOT / 'design-system' / 'loom.css').read_text(), flags=re.S)
    has = {}
    for chosen in (r':root', r'\[data-theme=forest\]'):
        for body in re.findall(r'^%s\{(.*?)^\}' % chosen, css, re.S | re.M):
            has.update(re.findall(r'--([\w-]+):\s*([^;]+);', body))
    names = design_system.mermaid_names() | design_system.state_names()
    if names - has.keys():
        stop('the diagrams of the documents miss %s in loom.css' % ', '.join(sorted(names - has.keys())))
    return '<style>.doc pre.mermaid{%s}</style>' % ''.join('--%s:%s;' % (n, has[n]) for n in sorted(names))


def build_documents(out, documents):
    targets = {d['source']: d['target'] for d in documents}
    names = diagram_names()
    for d in documents:
        source = (ROOT / d['source']).read_text()
        md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc', 'sane_lists', 'nl2br'])
        text = md.convert(source)
        text = relink(text, d['source'], d['target'], targets)
        text = text.replace('<table>', '<div class="tablebox"><table>').replace('</table>', '</table></div>')
        text, has_mermaid = re.subn(r'<pre><code class="language-mermaid">(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', text, flags=re.S)
        m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
        d['title'] = d.get('name') or (html.unescape(re.sub(r'<[^>]+>', '', m.group(1))) if m else pathlib.Path(d['source']).stem)
        m = re.search(r'<p>(.*?)</p>', text, re.S)
        first = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))) if m else ''
        d['about'] = d.get('about') or re.split(r'(?<=[.:])\s', first.strip(), maxsplit=1)[0].rstrip(':') if first else ''

        up = posixpath.relpath('.', posixpath.dirname(d['target'])) + '/'
        body = ('<p class="crumb2"><a href="%sdocuments/">Documents</a> / %s</p>\n<article class="doc">\n%s\n</article>\n'
                '<p class="made">This page is made from <a href="%s/blob/main/%s" target="_blank" rel="noopener"><code>%s</code></a> in the repo.</p>'
                % (up, d['group'], text, REPO, d['source'], d['source']))
        target = out / d['target']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(d['title'] + ' · Loom design', 'Documents', up, body, head=names if has_mermaid else '', tail=MERMAID % (up, up) if has_mermaid else ''))

    # The page that lists them.
    groups = [('Design', 'The design, one document for each subject.'), ('Words', ''), ('Research', 'What was found, and what to find out before it is designed.')]
    body = ['<h1>Documents</h1>', '<p class="intro">The design in words. Each page is made from a markdown file in the repo.</p>']
    for group, _ in groups:
        items = [d for d in documents if d['group'] == group]
        if not items:
            continue
        body.append('<h2 class="doc-group">%s</h2>\n<ul class="docs">' % group)
        for d in items:
            body.append('<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
                        % (posixpath.relpath(d['target'], 'documents'), html.escape(d['title']), html.escape(d['about'])))
        body.append('</ul>')
    (out / 'documents' / 'index.html').write_text(page('Documents of Loom', 'Documents', '../', '\n'.join(body)))


# ---- the roadmap ----

def inline(text):
    """One paragraph of markdown as HTML, without the paragraph around it."""
    return re.sub(r'^<p>|</p>$', '', markdown.markdown(text.strip()))


def fields(text, where, known):
    """The points of the form `**Name:** value` in a text, and the text without them."""
    found, rest = {}, []
    for line in text.split('\n'):
        m = re.match(r'- \*\*(.+?):\*\* ?(.*)$', line)
        if m and m.group(1) in known:
            found[m.group(1)] = m.group(2).strip()
        else:
            rest.append(line)
    return found, '\n'.join(rest).strip()


def numbers(text, where):
    if not re.fullmatch(r'\d+(, \d+)*', text):
        stop('%s: "%s" is no list of milestone numbers such as "1, 2, 3"' % (where, text))
    return [int(n) for n in text.split(', ')]


def engine_roadmap():
    """The milestones of the roadmap of the engine: the status line and the short form of each."""
    path = ENGINE_DIR / 'docs' / 'roadmap.md'
    if not path.is_file():
        stop('cannot find the roadmap of the engine at %s. Clone loom-engine beside this repo, or set LOOM_ENGINE to its folder.' % path)
    stones = {}
    for part in re.split(r'^## ', path.read_text(), flags=re.M)[1:]:
        head, _, body = part.partition('\n')
        m = re.match(r'(\d+)\. (.+)', head)
        if not m:
            continue
        n, where = int(m.group(1)), 'milestone %s of the roadmap of the engine' % m.group(1)
        short = re.split(r'^### ', body, flags=re.M)[0]
        status = re.search(r'^Status: (open|started|closed)(?: (\d{4}-\d\d-\d\d))?[ \t]*$', short, re.M)
        if not status or (status.group(1) != 'open') != bool(status.group(2)):
            stop('%s has no line such as "Status: open" or "Status: closed 2026-12-13"' % where)
        s = {'n': n, 'title': m.group(2).strip(), 'status': status.group(1), 'date': status.group(2)}
        pieces = re.split(r'^\*\*(Shows|Brings|Done when|What happened):\*\*', short, flags=re.M)
        got = {pieces[i]: pieces[i + 1].strip() for i in range(1, len(pieces) - 1, 2)}
        for name in ('Shows', 'Brings', 'Done when'):
            if not got.get(name):
                stop('%s has no "**%s:**" in its short form' % (where, name))
        s['shows'], s['done'], s['happened'] = got['Shows'], got['Done when'], got.get('What happened', '')
        s['brings'] = re.findall(r'^- (.+)$', got['Brings'], re.M)
        rec = re.search(r'The records of this milestone are in `(.*?)`', body)
        s['records'] = rec.group(1) if rec else ''
        s['anchor'] = re.sub(r'\s', '-', re.sub(r'[^a-z0-9\- ]', '', head.strip().lower()))
        stones[n] = s
    if not stones:
        stop('the roadmap of the engine has no milestone')
    return stones


def loom_roadmap():
    """The roadmap of Loom as a whole, from docs/roadmap.md: today, the stages and the parts."""
    text = (ROOT / LOOM_ROADMAP).read_text()
    top = {}
    for part in re.split(r'^## ', text, flags=re.M)[1:]:
        head, _, body = part.partition('\n')
        top[head.strip()] = body
    for name in ('Today', 'The stages', 'The parts'):
        if name not in top:
            stop('%s has no section "## %s"' % (LOOM_ROADMAP, name))
    today = [p.strip() for p in re.split(r'\n\s*\n', top['Today'].strip()) if p.strip()]
    stages, parts = [], []
    for part in re.split(r'^### ', top['The stages'], flags=re.M)[1:]:
        head, _, body = part.partition('\n')
        key, _, name = head.strip().partition(': ')
        got, rest = fields(body, key, ('Milestones',))
        stages.append({'key': key, 'name': name, 'text': rest,
                       'stones': numbers(got['Milestones'], 'stage "%s"' % key) if 'Milestones' in got else []})
    keys = [s['key'] for s in stages]
    for part in re.split(r'^### ', top['The parts'], flags=re.M)[1:]:
        head, _, body = part.partition('\n')
        name = head.strip()
        got, rest = fields(body, name, ['State', 'Detailed roadmap', 'Milestones', 'Today'] + keys)
        paras = [p.strip() for p in re.split(r'\n\s*\n', rest) if p.strip()]
        if not paras or 'State' not in got:
            stop('part "%s" of %s needs a first line that says what it is, and a "**State:**"' % (name, LOOM_ROADMAP))
        parts.append({'name': name, 'id': re.sub(r'[^a-z]+', '-', name.lower()).strip('-'), 'what': paras[0], 'more': '\n\n'.join(paras[1:]),
                      'state': got['State'], 'today': got.get('Today', ''), 'cells': {k: got.get(k, '') for k in keys},
                      'detail': numbers(got['Detailed roadmap'], name) if 'Detailed roadmap' in got else [],
                      'stones': numbers(got['Milestones'], name) if 'Milestones' in got else []})
    if not stages or not parts:
        stop('%s names no stage or no part' % LOOM_ROADMAP)
    return today, stages, parts


def day(date):
    y, m, d = date.split('-')
    return '%d %s %s' % (int(d), ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
                                   'October', 'November', 'December'][int(m) - 1], y)


ROADMAP_JS = """<script>
// The tabs of the roadmap. The address after # names a tab or a milestone,
// so a link to one milestone works and the Back button goes back.
(function () {
  var panels = document.querySelectorAll('.rm-panel');
  function show(id) {
    panels.forEach(function (p) { p.hidden = p.id !== id; });
    document.querySelectorAll('.rm-tabs a').forEach(function (a) {
      if (a.dataset.tab === id) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }
  function go() {
    var el = document.getElementById(location.hash.slice(1) || 'all');
    if (!el) return show('all');
    if (el.classList.contains('rm-panel')) return show(el.id);
    show(el.closest('.rm-panel').id);
    if (el.tagName === 'DETAILS') el.open = true;
    el.scrollIntoView({ block: 'start' });
  }
  // A tab changes what is shown and leaves the page where it is.
  document.querySelectorAll('.rm-tabs a').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); history.pushState(null, '', a.hash); show(a.dataset.tab); });
  });
  addEventListener('popstate', go);
  addEventListener('hashchange', go);
  go();
})();
</script>"""
COLOURS = ['--en', '--lb', '--ip', '--sf', '--aw', '--loop']
STATES = {'being built': 'built', 'being designed': 'design', 'by hand': 'hand'}


def build_roadmap(out, documents):
    """The roadmap page: where Loom is today, a table of the parts and the stages, and a tab for each part."""
    stones = engine_roadmap()
    today, stages, parts = loom_roadmap()
    e = html.escape
    for where, ns in [('stage "%s"' % s['key'], s['stones']) for s in stages] + [('part "%s"' % p['name'], p['stones'] + p['detail']) for p in parts]:
        for n in ns:
            if n not in stones:
                stop('%s of %s names milestone %d, which the roadmap of the engine does not have' % (where, LOOM_ROADMAP, n))
    stage_of = {n: s for s in stages for n in s['stones']}
    order = sorted(stones)
    # What is shown for each milestone: closed, in progress, next (the first that is not closed), or later.
    started = [n for n in order if stones[n]['status'] == 'started']
    still = [n for n in order if stones[n]['status'] != 'closed']
    nxt = started[0] if started else (still[0] if still else None)
    for n in order:
        s = stones[n]
        s['show'] = 'closed' if s['status'] == 'closed' else 'started' if s['status'] == 'started' else 'next' if n == nxt else 'later'
        s['short'] = s['title'].split(':')[0]
        s['label'] = {'closed': 'Closed on %s', 'started': 'In progress since %s'}[s['show']] % day(s['date']) if s['date'] else ('Next' if s['show'] == 'next' else 'Later')
    targets = {d['source']: d['target'] for d in documents}

    def text(md, block=False):
        md = re.sub(r'\b([Mm]ilestone) (\d+)\b', lambda m: '[%s %s](#m%s)' % (m.group(1), m.group(2), m.group(2)) if int(m.group(2)) in stones else m.group(0), md)
        return relink(markdown.markdown(md, extensions=['sane_lists']) if block else inline(md), LOOM_ROADMAP, 'roadmap/index.html', targets)

    def chip(n):
        s = stones[n]
        return '<a class="rm-chip %s" href="#m%d"><b>%d</b> %s</a>' % (s['show'], n, n, e(s['short']))

    def seg(n):
        s = stones[n]
        return '<a class="rm-seg %s" href="#m%d"><i></i><b>%d</b><span>%s</span></a>' % (s['show'], n, n, e(s['short']))

    def card(n):
        s = stones[n]
        body = '<h4>What it brings</h4><ul>%s</ul><h4>Done when</h4><p>%s</p>' % (''.join('<li>%s</li>' % inline(b) for b in s['brings']), inline(s['done']))
        if s['happened']:
            body += '<h4>What happened</h4><p>%s</p>' % inline(s['happened'])
        links = '<a href="%s/blob/HEAD/docs/roadmap.md#%s" target="_blank" rel="noopener">The full text, for the people who build it</a>' % (ENGINE, s['anchor'])
        if s['records']:
            links += '<a href="%s/tree/HEAD/%s" target="_blank" rel="noopener">Its records</a>' % (ENGINE, s['records'])
        return ('<li class="rm-ms %s"><span class="rm-dot" aria-hidden="true">%s</span><details class="rm-card" id="m%d">'
                '<summary><h3>%d. %s</h3><span class="rm-chip %s">%s</span><p>%s</p></summary>'
                '<div class="rm-body">%s<p class="rm-rec">%s</p></div></details></li>'
                % (s['show'], '&#10003;' if s['show'] == 'closed' else n, n, n, e(s['title']), s['show'], s['label'], inline(s['shows']), body, links))

    def line(ns):
        """The milestones as a list, with a mark before the first one that is not closed."""
        items = []
        for n in ns:
            if n == nxt:
                items.append('<li class="rm-here"><span>Now</span></li>')
            items.append(card(n))
        return '<ol class="rm-line">%s</ol>' % ''.join(items)

    # The card at the top.
    if nxt is None:
        count = 'All %d milestones are closed.' % len(order)
    else:
        stage = stage_of.get(nxt)
        inside = stage['stones'] if stage else order
        count = '%d of the %d milestones of %s are closed. ' % (sum(1 for n in inside if stones[n]['show'] == 'closed'), len(inside),
                                                              stage['key'].lower() if stage else 'the roadmap')
        count += ('Milestone %d, %s, is in progress.' if stones[nxt]['show'] == 'started' else 'Next is milestone %d, %s.') % (nxt, stones[nxt]['short'])
    track = ''.join('<div class="rm-stage" style="flex:%d"><p class="rm-eyebrow"><b>%s</b> %s</p><div class="rm-segs">%s</div></div>'
                    % (len(s['stones']), e(s['key']), e(s['name']), ''.join(seg(n) for n in s['stones'])) for s in stages if s['stones'])
    keys = ''.join('<span class="%s"><i></i>%s</span>' % (k, w) for k, w in (('closed', 'Closed'), ('started', 'In progress'), ('next', 'Next'), ('later', 'Later'))
                   if any(stones[n]['show'] == k for n in order))
    now = ('<section class="rm-now" aria-labelledby="now-h">\n<p class="rm-eyebrow">Where Loom is today</p>\n<h2 id="now-h">%s</h2>\n<p>%s</p>\n'
           '<div class="rm-track">%s</div>\n<p class="rm-key">%s<span>Choose a milestone to read it.</span></p>\n</section>'
           % (text(today[0]), ' '.join([e(count)] + [text(p) for p in today[1:]]), track, keys))

    # A milestone is listed in the tab of the part whose detailed roadmap names it, or else of the first part that names it.
    home = {}
    for p in parts:
        for n in p['detail']:
            home.setdefault(n, p['id'])
    for p in parts:
        for n in p['stones']:
            home.setdefault(n, p['id'])
    for n in order:
        home.setdefault(n, parts[0]['id'])

    tabs = ['<a href="#all" data-tab="all">All parts</a>']
    rows = ['<div class="rm-row rm-head" role="row"><span role="columnheader">Part of Loom</span><span role="columnheader">Today</span>%s</div>'
            % ''.join('<span role="columnheader">%s%s</span>' % (e(s['key']), ' <small>%s</small>' % e(s['name']) if s['name'] else '') for s in stages)]
    panels = []
    for i, p in enumerate(parts):
        colour = 'style="--c:var(%s)"' % COLOURS[i % len(COLOURS)]
        state = '<span class="rm-state %s">%s</span>' % (STATES.get(p['state'], ''), e(p['state'][0].upper() + p['state'][1:]))
        done = sum(1 for n in p['detail'] if stones[n]['show'] == 'closed')
        tabs.append('<a href="#%s" data-tab="%s" %s>%s <small>%s</small></a>'
                    % (p['id'], p['id'], colour, e(p['name']), '%d of %d' % (done, len(p['detail'])) if p['detail'] else 'no detail yet'))
        cells = []
        for s in stages:
            chips = ''.join(chip(n) for n in p['stones'] if stage_of.get(n) is s)
            words = p['cells'][s['key']]
            cells.append('<div role="cell" data-col="%s">%s%s</div>' % (e(s['key']), '<div class="rm-chips">%s</div>' % chips if chips else '',
                         '<p>%s</p>' % text(words) if words else '' if chips else '<p class="rm-none">Nothing planned.</p>'))
        rows.append('<div class="rm-row" role="row" %s><div role="rowheader"><h3>%s</h3><p>%s</p><a href="#%s">%s</a></div>'
                    '<div role="cell" data-col="Today">%s<p>%s</p></div>%s</div>'
                    % (colour, e(p['name']), text(p['what']), p['id'], 'Its roadmap' if p['detail'] else 'What exists', state, text(p['today']), ''.join(cells)))
        mine = [n for n in order if home[n] == p['id']]
        if p['detail']:
            body = '<div class="rm-lead">%s</div>' % text(p['more'] or p['what'], block=True)
            for s in stages:
                ns = [n for n in mine if stage_of.get(n) is s]
                if ns:
                    body += '<h2 class="rm-part">%s <small>%s</small></h2>%s' % (e(s['key']), e(s['name']), line(ns))
        else:
            body = ('<div class="rm-empty" %s>%s<h2>%s</h2><p>%s No detailed roadmap yet.</p>%s%s</div>'
                    % (colour, state, e(p['name']), text(p['what']), text(p['more'], block=True) if p['more'] else '',
                       '<h3>Where it comes in</h3><p class="rm-chips">%s</p>' % ''.join(chip(n) for n in p['stones']) if p['stones'] else ''))
            if mine:
                body += '<h2 class="rm-part">From the roadmap of the engine</h2>%s' % line(mine)
        panels.append('<section class="rm-panel" id="%s" hidden>\n%s\n</section>' % (p['id'], body))

    body = ('<h1>Roadmap</h1>\n<p class="intro">In what order Loom is built, and where it is today.</p>\n%s\n'
            '<nav class="rm-tabs" aria-label="The roadmaps">\n%s\n</nav>\n'
            '<section class="rm-panel" id="all">\n<div class="rm-grid" role="table" aria-label="What each stage brings to each part of Loom">\n%s\n</div>\n</section>\n%s\n'
            '<p class="made">This page is made from <a href="%s/blob/main/%s" target="_blank" rel="noopener"><code>%s</code></a> in this repo, '
            'and from <a href="%s/blob/HEAD/docs/roadmap.md" target="_blank" rel="noopener"><code>docs/roadmap.md</code></a> in loom-engine.</p>'
            % (now, '\n'.join(tabs), '\n'.join(rows), '\n'.join(panels), REPO, LOOM_ROADMAP, LOOM_ROADMAP, ENGINE))
    (out / 'roadmap').mkdir()
    head = '<meta name="description" content="The roadmap of Loom: in what order it is built, and where it is today.">'
    (out / 'roadmap' / 'index.html').write_text(page('Roadmap of Loom', 'Roadmap', '../', body, head, ROADMAP_JS))
    return '%s %s' % (re.sub(r'<[^>]+>', '', inline(today[0])), count)


def build(out):
    wrong = design_system.wrong()
    if wrong:
        stop('the Design System does not hold\n' + '\n'.join(wrong))
    d = DIAGRAM.read_text()
    parts = diagram_parts(d)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / 'diagram.css').write_text(parts['css'])
    shutil.copy(SITE / 'site.css', out / 'site.css')
    shutil.copy(SITE / 'site.js', out / 'site.js')
    documents = document_list()
    build_diagrams(out, d)
    build_documents(out, documents)
    mocks = build_mocks(out)
    build_design_system(out, parts['css'])
    today = build_roadmap(out, documents)
    build_front(out, parts, documents, today)
    (out / '.nojekyll').touch()
    print('built %s: the front page, the roadmap, %d diagrams, %d cards for the mocks, the Design System, %d documents' % (out, len(parts['keys']), mocks, len(documents)))


if __name__ == '__main__':
    build(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '_site').resolve())
