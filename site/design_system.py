#!/usr/bin/env python3
"""Checks the Design System, and keeps its copies the same as the original.

    python3 site/design_system.py           says what is wrong, and ends with 1 when something is
    python3 site/design_system.py --copy    writes the styles and the icons into the mock

design-system/loom.css holds every colour, letter, corner and movement of Loom. A mock is one file that
opens without a server, so it holds a copy, with the typeface inside. The copy stands between
"/* loom.css: begin" and "/* loom.css: end */". The icons that the mock draws stand between
"/* icons: begin" and "/* icons: end */", one line for each: its name, and the shapes of design-system/icons/<name>.svg.
To use one more icon, write a line with its name and '' there, and run --copy.

site/build.py does the same check first, so the site is never built from a copy that differs.
"""
import base64, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = ROOT / 'design-system'
# Where the copies stand. The page of the Design System reads loom.css itself, and holds only the icons that it shows.
COPIES = {'mocks/factory-complete/index.html': ('loom.css', 'icons'),
          'mocks/inbox/index.html': ('loom.css', 'icons'),
          'design-system/index.html': ('icons',)}
MARKS = {'loom.css': ('/* loom.css: begin', '/* loom.css: end */'), 'icons': ('/* icons: begin', '/* icons: end */')}

# A text, and the grounds that it stands on. Each pair needs 4.5 to 1, in every theme, light and dark.
READ = {
    'ink': 'ground surface list cards strip quiet-tint act-tint permit', 'ink-2': 'ground surface list cards strip quiet-tint act-tint', 'muted': 'ground surface list cards strip quiet-tint',
    'act-text': 'ground surface list cards act-tint', 'act-ink': 'act', 'quiet-ink': 'quiet',
    'you-text': 'ground surface list cards strip', 'you-ink': 'you', 'error': 'ground surface list cards strip error-tint', 'error-ink': 'error',
    'surface': 'muted done ink-2', 'nav': 'side', 'nav-on': 'side nav-ground', 'logo-ink': 'logo', 'count-ink': 'count',
    'code-keyword': 'surface list', 'code-text': 'surface list', 'code-number': 'surface list',
    'permit-ink': 'permit', 'bug-ink': 'bug', 'enhancement-ink': 'enhancement', 'docs-ink': 'docs', 'debt-ink': 'debt',
}
# The set of colours for diagrams. Words stand on each fill, and each frame lies on a sheet or on the page.
SET = ('blue', 'green', 'violet', 'olive', 'pink')
for own in ('ink', 'ink-2'):
    READ[own] += ''.join(' d-%s-fill' % name for name in SET)
# An outline, or the fill of something to press, and what it lies on. Each pair needs 2.5 to 1.
SEE = {'you-line': 'cards surface', 'you-edge': 'cards', 'quiet-line': 'cards list strip surface quiet-tint', 'permit-line': 'surface ground', 'error': 'cards surface', 'ink-2': 'surface', 'act': 'ground surface list cards',
       # The ring of the state circle lies on a box, on a sheet or on the page.
       'done': 'ground surface list cards'}
# The words on the finished bar of a gantt.
READ['ink'] += ' quiet'
SEE.update({'d-' + name: 'ground surface' for name in SET})
# The pale fill of a quiet button. Its words say what it does, and the fill only says that it can be pressed. Each pair needs 1.07 to 1.
FILL = {'quiet-tint': 'ground surface'}
# The sections of loom.css in which each rule with a colour of its own is listed below. A new part goes in here.
LISTED = ('card', 'choice', 'picker', 'status', 'state circle', 'graph', 'files', 'code', 'two versions', 'figures', 'files that go along', 'document', 'steps', 'notice', 'field that searches', 'terminal', 'diagram')
# Such a rule, by its selector, and the grounds that its text stands on. The colour is read from the rule itself, and needs 4.5 to 1 too.
# The check does not see `opacity`, and it believes this list. site/test_design_system.py measures each text on the page where it stands.
TEXTS = {
    '.head span:where(:not(.status,.status *))': 'ground',
    # "Working", "Paused" and "At rest" have the look of every status.
    '.status': 'quiet',
    '.status[data-level=need]': 'ground surface strip', '.status[data-level=need][data-by=you]': 'ground surface strip',
    '.status[data-level=blocked]': 'muted', '.status[data-level=blocked][data-by=you]': 'you', '.status[data-level=blocked][data-by=error]': 'error',
    '.standing': 'ground surface list cards', '.standing:has(>[data-state=planned])': 'ground surface list cards', '.standing:has(>[data-state=error])': 'ground surface list cards',
    '.standing[data-in=colour]:has(>[data-state=work])': 'surface', '.standing[data-in=colour]:has(>[data-state=you])': 'you',
    '.standing[data-in=colour]:has(>[data-state=stopped])': 'ink-2', '.standing[data-in=colour]:has(>[data-state=done])': 'done',
    '.standing[data-in=colour]:has(>[data-state=error])': 'error',
    '.graph .is': 'surface', '.graph .is b': 'surface', '.plot': 'surface', '.graph .marks': 'surface',
    '.path': 'ground surface', '.path b': 'ground surface',
    '.folder svg': 'surface quiet-tint', '.folder :is(small,time)': 'surface quiet-tint act-tint', '.folder [aria-current]': 'act-tint',
    '.framed>header small': 'surface', '.framed>p': 'surface', '.code [data-n]::before': 'surface', '.code [data-word=comment]': 'surface',
    '.code [data-word=keyword]': 'surface', '.code [data-word=text]': 'surface', '.code [data-word=number]': 'surface',
    '.figures': 'side', '.figures b': 'side', '.figures[data-full] .says-it span': 'side',
    '.along small': 'surface', '.along .button': 'surface', '.drop>.here': 'surface',
    '.document li::marker': 'surface', '.document a': 'surface quiet-tint', '.document blockquote': 'surface',
    '.steps svg': 'surface', '.steps small': 'surface', 
    '.steps li:is([data-step=later],[data-step=dropped])': 'surface', '.steps [data-step=asks]>span': 'surface',
    '.notice': 'quiet-tint', '.notice[data-by=error]': 'error-tint',
    'a.card h3 svg': 'surface', '.finds [role=option] b': 'surface quiet-tint', '.terminal': 'terminal',
    '.cards>header span': 'cards', '.card': 'surface', '.about': 'surface', '.about b': 'surface', '.tags': 'surface',
    '.tick': 'act', '.choice small': 'quiet-tint', '.choice:is([aria-pressed=true],[aria-checked=true]) small': 'act-tint', '.choice em': 'surface', '.choice:is([aria-pressed=true],[aria-checked=true]) :is(.key,.box)': 'act',
    '.choice:disabled': 'surface', '.choice:disabled:hover': 'surface',
    '.theme small': 'surface', '.menu .mode': 'surface', '.mode': 'surface', '.menu .mode[aria-checked=true]': 'surface', '.mode[aria-checked=true]': 'surface',
    # The words of a drawing have a fill and no colour, so site/test_diagrams.py measures them.
    '.diagram .key': 'surface', '.diagram pre.mermaid': 'surface', '.diagram .map .name': 'list act-tint', '.diagram .map .more': 'list',
    '.diagram .map .box:is([data-is=main],[data-is=work],[data-colour]) .more': 'act-tint', '.diagram .map .box[data-is=planned] .name': 'list',
}

# The thin edge of something to press, by its selector, and what it lies on. The colour is read from its box-shadow, and needs 2.5 to 1.
EDGES = {'.side>.button.strong': 'side'}


def forms(css):
    """The value of every name, for each theme in light and in dark: {(theme, mode): {name: '#rrggbb'}}."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    every, themes = {}, {}
    for chosen, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        values = dict(re.findall(r'--([\w-]+):\s*([^;]+)', body))
        name = re.search(r'''\[data-theme=["']?([\w-]+)["']?\]''', chosen)
        if name:
            themes.setdefault(name[1], {}).update(values)
        elif chosen.strip() == ':root':
            every.update(values)
    out = {}
    for theme, own in themes.items():
        for i, mode in enumerate(('light', 'dark')):
            out[theme, mode] = {}
            for name, value in {**every, **own}.items():
                two = re.fullmatch(r'light-dark\(\s*(#\w+)\s*,\s*(#\w+)\s*\)', value.strip())
                value = two[i + 1] if two else value.strip()
                if re.fullmatch(r'#\w{3}|#\w{6}', value):
                    out[theme, mode][name] = value if len(value) == 7 else '#' + ''.join(c * 2 for c in value[1:])
    return out


def contrast(a, b):
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]
        return .2126 * r + .7152 * g + .0722 * b
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + .05) / (low + .05)


def pale(css):
    """A line for each pair that is too close, and for each theme whose colours were not found."""
    known = {theme for theme, mode in forms(css)}
    named = set(re.findall(r'''data-theme[^\]\w]*=\s*["\']?([\w-]+)''', re.sub(r'/\*.*?\*/', '', css, flags=re.S)))
    out = ['loom.css: the colours of the theme "%s" cannot be read' % name for name in sorted(named - known)]
    if not known:
        out.append('loom.css: there is no theme')
    for (theme, mode), value in forms(css).items():
        for pairs, needs, what in ((READ, 4.5, 'is too pale on'), (SEE, 2.5, 'is hard to see on'), (FILL, 1.07, 'cannot be told from')):
            for name, grounds in pairs.items():
                for ground in grounds.split():
                    if name not in value or ground not in value:
                        out.append('loom.css: --%s or --%s has no colour in %s, %s' % (name, ground, theme, mode))
                    elif contrast(value[name], value[ground]) < needs:
                        out.append('loom.css: --%s %s %s --%s %s in %s, %s: %.2f to 1, and it needs %s'
                                   % (name, value[name], what, ground, value[ground], theme, mode, contrast(value[name], value[ground]), needs))
    return out


def apart(chosen):
    """The selectors of a rule. A comma inside brackets does not part them."""
    out, deep = [''], 0
    for c in chosen:
        deep += (c in '([') - (c in ')]')
        if c == ',' and not deep:
            out.append('')
        else:
            out[-1] += c
    return [' '.join(one.split()) for one in out]


def coloured(css):
    """Each selector whose rule has a colour for its text: (section, selector, colour)."""
    out, parts = [], re.split(r'/\* -{10} (.+?) -{10} \*/', css)
    for section, body in zip([''] + parts[1::2], parts[::2]):
        for chosen, rule in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', body, flags=re.S)):
            for colour in re.findall(r'(?:^|;)\s*color\s*:\s*([^;]+)', rule):
                out += [(section, one, colour.strip()) for one in apart(chosen.split(';')[-1])]
    return out


def faint(css):
    """A line for each listed text that is too pale on its ground, or gone, and for each colour that nobody listed."""
    found, out = coloured(css), []
    for section in LISTED:
        if '/* ---------- %s ---------- */' % section not in css:
            out.append('loom.css: the section "%s" is gone' % section)
    for section, one, colour in found:
        if section in LISTED and one not in TEXTS and colour != 'inherit':
            out.append('loom.css: the text %s has a colour, and TEXTS in site/design_system.py does not say on which ground it stands' % one)
    for one, grounds in TEXTS.items():
        colours = [colour for _, name, colour in found if name == one]
        if not colours:
            out.append('loom.css: the text %s has no rule with a colour any more' % one)
        for colour in colours:
            name = re.fullmatch(r'var\(--([\w-]+)\)', colour)
            for (theme, mode), value in forms(css).items():
                if not name or name[1] not in value:
                    out.append('loom.css: the text %s has the colour %s, which is no name with a value in %s, %s' % (one, colour, theme, mode))
                    continue
                for ground in grounds.split():
                    if ground not in value:
                        out.append('loom.css: the text %s stands on --%s, which has no colour in %s, %s' % (one, ground, theme, mode))
                    elif contrast(value[name[1]], value[ground]) < 4.5:
                        out.append('loom.css: the text %s is too pale: --%s %s on --%s %s in %s, %s: %.2f to 1, and it needs 4.5'
                                   % (one, name[1], value[name[1]], ground, value[ground], theme, mode, contrast(value[name[1]], value[ground])))
    return out


def edges(css):
    """A line for each listed edge that is hard to see, or gone."""
    out, bare = [], re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    for one, ground in EDGES.items():
        rules = [rule for chosen, rule in re.findall(r'([^{}]+)\{([^{}]*)\}', bare) if one in apart(chosen)]
        names = re.findall(r'box-shadow:[^;]*var\(--([\w-]+)\)', ';'.join(rules))
        if not names:
            out.append('loom.css: the button %s has no edge any more' % one)
        for name in names:
            for (theme, mode), value in forms(css).items():
                if name not in value or ground not in value:
                    out.append('loom.css: the edge of the button %s, --%s, has no colour in %s, %s' % (one, name, theme, mode))
                elif contrast(value[name], value[ground]) < 2.5:
                    out.append('loom.css: the edge of the button %s is hard to see: --%s %s on --%s %s in %s, %s: %.2f to 1, and it needs 2.5'
                               % (one, name, value[name], ground, value[ground], theme, mode, contrast(value[name], value[ground])))
    return out


def pointed(css):
    """A line for each button whose words are too pale while the pointer is on it. Its fill is then a mix of two colours."""
    css, out = re.sub(r'/\*.*?\*/', '', css, flags=re.S), []
    words = dict(re.findall(r'\.button\.([\w.]+)\{background:[^;}]+;color:var\(--([\w-]+)\)', css))
    fills = re.findall(r'\.button\.([\w.]+):where\(:hover\)\{background:color-mix\(in srgb,var\(--([\w-]+)\) (\d+)%,var\(--([\w-]+)\)\)', css)
    for rank, a, share, b in fills:
        for (theme, mode), value in forms(css).items():
            if rank not in words or not {a, b, words[rank]} <= value.keys():
                out.append('loom.css: the button "%s" under the pointer has no colour in %s, %s' % (rank, theme, mode))
                continue
            one, two = ([int(value[n][i:i + 2], 16) for i in (1, 3, 5)] for n in (a, b))
            fill = '#' + ''.join('%02x' % round((x * int(share) + y * (100 - int(share))) / 100) for x, y in zip(one, two))
            if contrast(value[words[rank]], fill) < 4.5:
                out.append('loom.css: --%s %s is too pale on the button "%s" under the pointer, %s, in %s, %s: %.2f to 1, and it needs 4.5'
                           % (words[rank], value[words[rank]], rank, fill, theme, mode, contrast(value[words[rank]], fill)))
    return out if fills else ['loom.css: no button has a fill under the pointer']


def alone(css):
    """The styles with the typeface inside, so that they need no other file."""
    def inside(found):
        return 'url(data:font/woff2;base64,%s)' % base64.b64encode((HOME / found[1]).read_bytes()).decode()
    return re.sub(r'url\((fonts/[\w.-]+)\)', inside, css)


def shapes(name):
    """What stands inside the <svg> of an icon, in one line."""
    file = HOME / 'icons' / (name + '.svg')
    if not file.exists():
        return None
    inner = re.search(r'<svg[^>]*>(.*)</svg>', file.read_text(), re.S)[1]
    return re.sub(r'\s*/>', '/>', re.sub(r'>\s+<', '><', inner.strip()))


def part(text, which, where):
    """Where the copy of the styles or of the icons begins and ends in a file."""
    start, end = MARKS[which]
    i, j = text.find(start), text.find(end)
    if i < 0 or j < i:
        return None
    return text.index('*/', i) + 2, j


def copies(write=False):
    """A line for each copy that differs. With write, the copies are made new instead."""
    out, css = [], alone((HOME / 'loom.css').read_text())
    for where, holds in COPIES.items():
        file = ROOT / where
        text = old = file.read_text()
        for which in holds:
            at = part(text, which, where)
            if not at:
                out.append('%s: the marks of the copy of %s are missing' % (where, which))
                continue
            now = text[at[0]:at[1]]
            if which == 'loom.css':
                then = '\n' + css
                if now != then and not write:
                    a, b = now.split('\n'), then.split('\n')
                    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                    line = text[:at[0]].count('\n') + n + 1
                    out.append('%s, line %d: the copy of loom.css differs from design-system/loom.css, line %d. Change loom.css, and run python3 site/design_system.py --copy' % (where, line, n))
            else:
                then = '\n'
                for name, has in re.findall(r"^\s*'?([\w-]+)'?:'(.*)',?$", now, re.M):
                    shape = shapes(name)
                    if shape is None:
                        out.append('%s: there is no design-system/icons/%s.svg' % (where, name))
                    elif shape != has and not write:
                        out.append('%s: the icon %s differs from design-system/icons/%s.svg. Run python3 site/design_system.py --copy' % (where, name, name))
                    then += "  '%s':'%s',\n" % (name, has if shape is None else shape)
            if write:
                text = text[:at[0]] + then + text[at[1]:]
        if write and text != old:
            file.write_text(text)
    return out


def mermaid_names():
    """The names of loom.css that mermaid.js uses."""
    js = re.sub(r'/\*.*?\*/', '', (HOME / 'mermaid.js').read_text(), flags=re.S)
    ties = re.search(r'var names = \{(.*?)\};', js, re.S)
    tied = set(re.findall(r"^\s*'([\w-]+)':", ties[1], re.M)) if ties else set()
    return tied | {n for n in re.findall(r'var\(--([\w-]+)\)', js) if not n.startswith('mermaid-')}


def state_names():
    """The names of loom.css that state.js uses."""
    return set(re.findall(r'var\(--([\w-]+)\)', re.sub(r'/\*.*?\*/', '', (HOME / 'state.js').read_text(), flags=re.S)))


def unknown(css):
    """A line for each name in mermaid.js and state.js that loom.css does not have. The browser would say nothing, and take another colour or none."""
    has = set(re.findall(r'--([\w-]+)\s*:', re.sub(r'/\*.*?\*/', '', css, flags=re.S)))
    return ['%s: loom.css has no name --%s' % (file, n) for file, names in (('mermaid.js', mermaid_names()), ('state.js', state_names())) for n in sorted(names - has)]


def wrong():
    """Everything that is wrong with the Design System and its copies, a line each."""
    css = (HOME / 'loom.css').read_text()
    return pale(css) + faint(css) + edges(css) + pointed(css) + unknown(css) + copies()


if __name__ == '__main__':
    if sys.argv[1:] == ['--copy']:
        copies(write=True)
    elif sys.argv[1:]:
        sys.exit(__doc__)
    lines = wrong()
    if lines:
        sys.exit('\n'.join(lines))
    print('The Design System holds: every text can be read, and every copy is the same.')
