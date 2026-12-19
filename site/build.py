#!/usr/bin/env python3
"""Builds the Loom design site into one folder, ready for GitHub Pages.

    pip install -r site/requirements.txt
    python3 site/build.py _site

What the site holds, and where each page comes from:

- index.html: the front page. Its body is site/front.html.
- diagrams/: the diagram page, diagrams/platform-architecture.html, with the header of the site on top.
- mocks/: one page with a card for each mock, and every mock in mocks/ as it is.
  A mock is a folder with an index.html. A file card.json beside it gives the card its title,
  its text and its pictures.
- documents/: one page for each markdown file in docs/ and research/, and one for GLOSSARY.md,
  made from the markdown. A link between two documents leads to the page on the site.

Every page has the same header. The styles and the colours of the diagram page are taken out of
that page into diagram.css, so the whole site keeps one look.
"""
import html, json, pathlib, posixpath, re, shutil, sys

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
DIAGRAM = ROOT / 'diagrams' / 'platform-architecture.html'
REPO = 'https://github.com/emil-jacero/loom-design'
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


def header(current, up, flow=False):
    """The header of every page. `up` leads from the page to the root of the site, such as '../'."""
    def tab(name, href):
        mark = ' aria-current="page"' if name == current else ''
        return '<a href="%s%s"%s>%s</a>' % (up, href, mark, name)
    return ('<header class="site%s">\n'
            '  <a class="brand" href="%s">%sLoom design</a>\n'
            '  <nav aria-label="Site">\n    %s\n    %s\n    %s\n'
            '    <a href="%s" target="_blank" rel="noopener">GitHub%s<span class="sr-only"> (opens in a new tab)</span></a>\n'
            '  </nav>\n</header>') % (' flow' if flow else '', up or './', MARK, tab('Architecture', 'diagrams/platform-architecture.html'),
                                       tab('Mocks', 'mocks/'), tab('Documents', 'documents/'), REPO, OUTSIDE)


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

def build_front(out, parts, documents):
    body = (SITE / 'front.html').read_text()
    fill = {'OVERVIEW': parts['figure'], 'W': parts['w'], 'H': parts['h'],
            'PARTS': str(len(parts['keys']) - 1), 'DOCS': str(sum(1 for d in documents if d['group'] == 'Design'))}
    for name, value in fill.items():
        mark = '{{%s}}' % name
        if mark not in body:
            stop('site/front.html has no %s' % mark)
        body = body.replace(mark, value)
    keys = json.dumps([k for k in parts['keys'] if k != 'overview'])
    head = ('<meta name="description" content="The high-level design of Loom: the architecture, the mocks and the documents.">\n'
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
    """Every mock as it is, with a line at its top that leads back, and one page with a card for each."""
    shutil.copytree(ROOT / 'mocks', out / 'mocks')
    bar = ('<div style="display:flex;gap:10px;align-items:center;padding:6px 20px;font:500 13px system-ui,sans-serif;background:#2f5b45;color:#f4eee3">'
           '<a href="../../" style="display:inline-flex;align-items:center;gap:8px;color:#f4eee3;font-weight:600;text-decoration:none">'
           '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
           '<path d="M5 4v16M12 4v16M19 4v16M3 9h18M3 15h18"/></svg>Loom design</a>'
           '<span>A mock, with invented data.</span>'
           '<a href="../" style="margin-left:auto;color:#f4eee3">Back to the mocks</a></div>')
    cards = []
    for folder in sorted(p for p in (ROOT / 'mocks').iterdir() if (p / 'index.html').is_file()):
        index = out / 'mocks' / folder.name / 'index.html'
        text = index.read_text()
        text, n = re.subn(r'(<body[^>]*>)', lambda m: m.group(1) + '\n' + bar, text, count=1)
        if not n:
            stop('mocks/%s/index.html has no body' % folder.name)
        index.write_text(text)

        card = json.loads((folder / 'card.json').read_text()) if (folder / 'card.json').is_file() else {}
        title = card.get('title')
        if not title:
            m = re.search(r'<title>(.*?)</title>', text, re.S)
            title = html.unescape(m.group(1).strip()) if m else folder.name
        pics = ''
        if card.get('picture'):
            alt = html.escape(card.get('alt', title), quote=True)
            pics = ('<span class="shot2"><img class="light-only" src="%s/%s" alt="%s" loading="lazy">'
                    '<img class="dark-only" src="%s/%s" alt="%s" loading="lazy"></span>'
                    % (folder.name, card['picture'], alt, folder.name, card.get('picture_dark', card['picture']), alt))
        cards.append('<a class="tile" href="%s/">%s<div><h2>%s</h2><p>%s</p><span class="go">Open the mock</span></div></a>'
                     % (folder.name, pics, html.escape(title), html.escape(card.get('text', ''))))
    body = ('<h1>Mocks</h1>\n<p class="intro">Screens you can click through. They test the design on a real screen, with invented data.</p>\n'
            '<div class="cards">\n%s\n</div>' % '\n'.join(cards))
    (out / 'mocks' / 'index.html').write_text(page('Mocks of Loom', 'Mocks', '../', body))
    return len(cards)


# ---- the documents ----

def document_list():
    """Every markdown file that becomes a page: where it is in the repo, and where it goes on the site."""
    docs = []
    for path in sorted((ROOT / 'docs').glob('*.md')):
        docs.append({'source': 'docs/' + path.name, 'target': 'documents/%s.html' % path.stem, 'group': 'Design'})
    # The heading of the glossary is the name of the repo, so its name in the list is set here.
    docs.append({'source': 'GLOSSARY.md', 'target': 'documents/glossary.html', 'group': 'Words',
                 'name': 'Glossary', 'about': 'The words of the design, each with one meaning.'})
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
        elif repo.split('/')[0] in ('diagrams', 'mocks') and (ROOT / repo).exists():
            site = repo + ('/' if folder else '')
        else:
            # Not on the site: the link leads to the file on GitHub.
            return '%s="%s/%s/main/%s%s"' % (attr, REPO, 'tree' if folder else 'blob', repo, '#' + frag if frag else '')
        rel = posixpath.relpath(site, posixpath.dirname(target)) + ('/' if site.endswith('/') else '')
        return '%s="%s%s"' % (attr, rel, '#' + frag if frag else '')
    return re.sub(r'\b(href|src)="([^"]*)"', fix, text)


MERMAID = '''<script type="module">
// A diagram written as mermaid text in the document is drawn here.
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
var blocks = document.querySelectorAll('pre.mermaid');
blocks.forEach(function (b) { b.dataset.text = b.textContent; });
function dark() { var t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; }
function draw() {
  blocks.forEach(function (b) { b.removeAttribute('data-processed'); b.textContent = b.dataset.text; });
  mermaid.initialize({ startOnLoad: false, theme: dark() ? 'dark' : 'neutral', fontFamily: 'IBM Plex Sans, system-ui, sans-serif' });
  mermaid.run({ nodes: blocks });
}
document.addEventListener('loom-theme', draw);
draw();
</script>'''


def build_documents(out, documents):
    targets = {d['source']: d['target'] for d in documents}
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
        target.write_text(page(d['title'] + ' · Loom design', 'Documents', up, body, tail=MERMAID if has_mermaid else ''))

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


def build(out):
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
    build_front(out, parts, documents)
    (out / '.nojekyll').touch()
    print('built %s: the front page, %d diagrams, %d mocks, %d documents' % (out, len(parts['keys']), mocks, len(documents)))


if __name__ == '__main__':
    build(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '_site').resolve())
