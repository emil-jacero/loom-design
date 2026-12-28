#!/usr/bin/env python3
"""Tries the check of the Design System, and looks at its page in a browser.

    python3 site/test_design_system.py

It changes nothing in the repo: what is made wrong on purpose is made wrong in a copy, in a temporary folder.
The colours that a person sees are read from Chromium without a window. It is taken from CHROMIUM, from the
path, or from the folder of Playwright. Without one, those tests are skipped, and the last line says so.
The site is built when the package markdown and a clone of loom-engine are there (see README.md), else skipped.
"""
import functools, html, importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

sys.dont_write_bytecode = True
import design_system

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOCK = 'mocks/factory-complete/index.html'
THEMES = ('great-grey-owl', 'tawny-owl', 'blue-green', 'forest')
FORMS = [(theme, mode) for theme in THEMES for mode in ('light', 'dark')]
# The drawing that the person picked for "At rest": the head of an agent asleep, with a Z.
ASLEEP = ['<rect width="16" height="11" x="2" y="10" rx="2">', '<path d="M10 10V7H7">', '<path d="M5.5 15q1.25 1.5 2.5 0">',
          '<path d="M12 15q1.25 1.5 2.5 0">', '<path d="M16 2h5l-5 5h5">']
# Every way that a thread can stand: data-level and data-by.
STANDS = [('working', ''), ('paused', ''), ('rest', ''), ('done', ''), ('dropped', '')] + \
         [('need', by) for by in ('you', 'agent', 'outside')] + [('blocked', by) for by in ('you', 'agent', 'outside', 'error')]


def chromium():
    for name in (os.environ.get('CHROMIUM'), 'chrome-headless-shell', 'chromium', 'chromium-browser', 'google-chrome'):
        if name and shutil.which(name):
            return shutil.which(name)
    kept = pathlib.Path.home() / '.cache/ms-playwright'
    found = sorted(kept.glob('chromium_headless_shell-*/*/chrome-headless-shell')) + sorted(kept.glob('chromium-*/*/chrome'))
    return str(found[-1]) if found else None


def seen(text, script, beside, hash=''):
    """Opens a page in the browser, runs a script in it when it has loaded, and gives back what the script returns.
    The page is a temporary file. `beside` is the folder that its links start from."""
    end = ('<script>addEventListener("load",()=>{let out;try{out=(()=>{%s})()}catch(e){out={broken:String(e)}}'
           'const at=document.createElement("pre");at.id="seen";at.textContent=JSON.stringify(out);document.documentElement.append(at)})</script>' % script)
    text = re.sub(r'(<head[^>]*>)', lambda m: m[1] + '<base href="%s/">' % beside.as_uri(), text, count=1)
    with tempfile.TemporaryDirectory() as folder:
        page = pathlib.Path(folder) / 'page.html'
        page.write_text(text + end)
        ran = subprocess.run([chromium(), '--headless', '--disable-gpu', '--no-sandbox', '--allow-file-access-from-files', '--user-data-dir=%s/profile' % folder,
                              '--window-size=1280,900', '--virtual-time-budget=4000', '--dump-dom', page.as_uri() + hash],
                             capture_output=True, text=True, timeout=60)
    found = re.search(r'<pre id="seen">(.*?)</pre>', ran.stdout, re.S)
    if not found:
        raise AssertionError('the browser gave nothing back: %s' % ran.stderr[-600:])
    out = json.loads(html.unescape(found[1]))
    if isinstance(out, dict) and 'broken' in out:
        raise AssertionError('the script in the page broke: ' + out['broken'])
    return out


def lines_of(drawing):
    """The shapes of an icon, however a browser or a file closes them."""
    return [re.sub(r'\s*/?>$', '>', x) for x in re.findall(r'<(?!/|svg)[^>]+>', drawing)]


class TheCheck(unittest.TestCase):
    """python3 site/design_system.py, on a copy in which something was made wrong."""

    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = pathlib.Path(held.name)
        shutil.copytree(ROOT / 'design-system', self.root / 'design-system')
        for file in ('site/design_system.py', MOCK):
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / file, self.root / file)
        self.css = (ROOT / 'design-system/loom.css').read_text()

    def run_on(self, css):
        """What the check says when loom.css reads so. The copies are made new first, so they are never what is wrong."""
        (self.root / 'design-system/loom.css').write_text(css)
        ran = subprocess.run([sys.executable, 'site/design_system.py', '--copy'], cwd=self.root, capture_output=True, text=True, timeout=60)
        self.assertNotIn('Traceback', ran.stderr, 'the check broke, and said nothing')
        return ran.returncode, (ran.stdout + ran.stderr).strip()

    def rest(self, css):
        """The rule that gives the words of "At rest" their colour: one of its own when there is one, else that of every status."""
        rules = [m for m in re.finditer(r'(?m)^(\.status[^{}\n]*)\{[^{}]*?(?<![\w-])color:([^;}]+)[^{}]*\}', css)]
        own = [m for m in rules if re.search(r'\.status\[data-level=["\']?rest["\']?\](?=,|$)', m[1])]
        every = [m for m in rules if m[1] == '.status']
        self.assertTrue(own or every, 'no rule in loom.css gives "At rest" a colour')
        return (own or every)[-1]

    def coloured(self, colour):
        """loom.css, with another colour for the words of "At rest"."""
        rule = self.rest(self.css)
        return self.css[:rule.start(2)] + colour + self.css[rule.end(2):]

    def with_rule(self, rule):
        """loom.css, with one more rule in the section of the status, behind the one for "At rest"."""
        at = self.rest(self.css).end()
        return self.css[:at] + '\n' + rule + self.css[at:]

    def stops(self, css, name=r'\.status|at rest'):
        code, says = self.run_on(css)
        self.assertNotEqual(code, 0, 'the check passed, and says: ' + says)
        self.assertTrue([x for x in says.split('\n') if re.search(name, x, re.I)], 'no line names the text (%s): %s' % (name, says))

    def test_passes_as_it_is(self):
        """Guard."""
        code, says = self.run_on(self.css)
        self.assertEqual(code, 0, says)

    def test_every_copy_is_the_same(self):
        """Guard. Nothing is made new here: it is the repo as it stands."""
        self.assertEqual(design_system.wrong(), [])

    def test_a_text_that_is_too_pale(self):
        self.stops(self.coloured('var(--quiet-line)'))

    def test_a_text_that_is_too_pale_in_some_themes_only(self):
        """A colour that can be read in one form and not in another. Each of the eight forms is the reason once."""
        values = design_system.forms(self.css)
        fails = {}
        for name in set.intersection(*(set(v) for v in values.values())):
            in_forms = {form for form, v in values.items() if design_system.contrast(v[name], v['quiet']) < 4.5}
            if 0 < len(in_forms) < 8:
                fails[name] = in_forms
        for form in FORMS:
            names = sorted((n for n in fails if form in fails[n]), key=lambda n: (len(fails[n]), n))
            self.assertTrue(names, 'no colour to try %s, %s with' % form)
            with self.subTest(form=form, colour=names[0]):
                self.stops(self.coloured('var(--%s)' % names[0]))

    def test_a_colour_that_the_check_does_not_know(self):
        for colour in ('var(--not-a-colour)', '#8a8a8a'):
            with self.subTest(colour=colour):
                self.stops(self.coloured(colour))

    def test_a_rule_that_is_gone(self):
        rule = self.rest(self.css)
        self.stops(self.css[:rule.start()] + self.css[rule.end():])

    def test_a_rule_without_its_colour(self):
        rule = self.rest(self.css)
        self.stops(self.css[:rule.start(2) - len('color:')] + self.css[rule.end(2):].lstrip(';'))

    def test_a_rule_that_the_list_does_not_hold(self):
        """Also when its colour can be read: nobody has said on which ground it stands."""
        self.stops(self.with_rule('.status[data-level=rest] .since{color:var(--ink)}'), r'\.status\[data-level=rest\] \.since')

    def test_a_rule_that_the_list_does_not_hold_on_a_phone(self):
        self.stops(self.with_rule('@media (max-width:600px){.status[data-level=rest] .since{color:var(--ink)}}'), r'\.status\[data-level=rest\] \.since')

    def test_the_same_rule_twice(self):
        """The later one is what a person sees."""
        self.stops(self.with_rule(self.rest(self.css)[1] + '{color:var(--quiet-line)}'))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheHead(unittest.TestCase):
    """The colours in the head of a page."""

    @classmethod
    def setUpClass(cls):
        badge = lambda level, by: ('<span class="status" data-level="%s"%s><svg></svg><span class="phase">Build</span> <span class="cut">Words</span></span>'
                                   % (level, ' data-by="%s"' % by if by else ''))
        badges = ''.join(badge(*s) for s in STANDS)
        part = ('<div data-theme="%s" data-mode="%s"><p class="ref" style="color:var(--muted)"></p><div class="out">' + badges + '</div>'
                '<div class="head"><h1>Title</h1><span class="word">11 items</span><span class="word"><span class="word">3</span> repos</span>' + badges +
                '<span class="word">after it</span><span class="word around">asks ' + badge('blocked', 'you') + '</span></div></div>')
        cls.forms = dict(zip(FORMS, seen(
            '<!DOCTYPE html><html><head><link rel="stylesheet" href="loom.css"></head><body>' + ''.join(part % f for f in FORMS) + '</body></html>', '''
            const colour = e => getComputedStyle(e).color, each = e => [e, ...e.querySelectorAll('*')].map(colour);
            return [...document.querySelectorAll('[data-theme]')].map(d => ({
              muted: colour(d.querySelector('.ref')), title: colour(d.querySelector('h1')), ink: colour(d),
              out: [...d.querySelectorAll('.out>.status')].map(each), head: [...d.querySelectorAll('.head>.status')].map(each),
              around: each(d.querySelector('.around .status')), words: [...d.querySelectorAll('.word')].map(colour)}));''', ROOT / 'design-system')))

    def test_a_status_keeps_its_colours(self):
        """The badge, its icon, its phase and its words look as they do outside a head."""
        for form, was in self.forms.items():
            grey = [' '.join(s).strip() for s, out, head in zip(STANDS, was['out'], was['head'], strict=True) if head != out]
            with self.subTest(form=form):
                self.assertEqual(grey, [], 'these have other colours in a head')

    def test_a_status_inside_muted_words_keeps_its_colours(self):
        for form, was in self.forms.items():
            with self.subTest(form=form):
                self.assertEqual(was['around'], was['out'][STANDS.index(('blocked', 'you'))])

    def test_the_words_beside_it_stay_muted(self):
        """Guard. Also a span inside a span, and words that stand behind a status or around one."""
        for form, was in self.forms.items():
            with self.subTest(form=form):
                self.assertEqual(was['words'], [was['muted']] * 5)
                self.assertEqual(was['title'], was['ink'])
                self.assertNotEqual(was['muted'], was['ink'])

    def test_the_words_in_the_mock_stay_muted(self):
        """Guard. The mock has its own copy of the styles, and styles of its own behind it."""
        for page in ('home', 'board', 'table', 'timeline', 'settings'):
            with self.subTest(page=page):
                was = seen((ROOT / MOCK).read_text(), '''
                    const head = document.querySelector('.head'), ref = head.appendChild(document.createElement('p')); ref.style.color = 'var(--muted)';
                    return {title: head.querySelector('h1').textContent, muted: getComputedStyle(ref).color,
                      words: [...head.querySelectorAll('span')].filter(e => !e.closest('.status')).map(e => getComputedStyle(e).color)};''',
                    (ROOT / MOCK).parent, '#' + page)
                if page != 'home':
                    self.assertEqual(was['title'].lower(), page, 'the mock did not open this page')
                self.assertTrue(was['words'], 'the head has no words beside its title')
                self.assertEqual(set(was['words']), {was['muted']})


class TheIcon(unittest.TestCase):
    def test_it_is_the_agent_asleep(self):
        """The drawing that the person picked, with nothing added and nothing missing."""
        self.assertEqual(sorted(lines_of(design_system.shapes('own-agent-asleep'))), sorted(ASLEEP))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class ThePage(unittest.TestCase):
    """What the page of the Design System shows and says about "At rest"."""

    @staticmethod
    @functools.lru_cache
    def page():
        return seen((ROOT / 'design-system/index.html').read_text(), '''
            const topic = document.querySelector('#status'), icons = document.querySelector('#icons'), R = document.documentElement;
            const shown = [...topic.querySelectorAll('.status')].map(e => ({level: e.dataset.level, by: e.dataset.by || '', card: !!e.closest('.card'),
              group: e.closest('.shown>div').querySelector('h3').textContent, phase: e.querySelector('.phase')?.textContent, words: e.querySelector('.cut')?.textContent,
              icon: e.querySelector('svg')?.innerHTML || '', wide: e.scrollWidth > e.clientWidth + 1}));
            const look = l => { const e = topic.querySelector(`.row .status[data-level=${l}]`), s = e && getComputedStyle(e); return s && [s.color, s.backgroundColor, s.borderTopWidth, s.height]; };
            const looks = ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest'].flatMap(theme => ['light', 'dark'].map(mode => {
              R.dataset.theme = theme; R.dataset.mode = mode; return [look('rest'), look('paused')]; }));
            return {shown, looks, says: topic.textContent.replace(/\\s+/g, ' '), html: topic.querySelector('.how pre').textContent,
              icons: [...icons.querySelectorAll('li[data-ui=icon]')].map(e => ({name: e.dataset.id, group: e.closest('div').querySelector('h3').textContent,
                means: e.querySelector('small')?.textContent || '', icon: e.querySelector('svg')?.innerHTML || ''}))};''', ROOT / 'design-system')

    def at_rest(self, card):
        found = [s for s in self.page()['shown'] if s['level'] == 'rest' and s['card'] == card]
        self.assertEqual(len(found), 1, 'the topic Status shows "At rest" %d times as a %s' % (len(found), 'strip on a card' if card else 'badge'))
        return found[0]

    def test_a_badge_shows_it(self):
        s = self.at_rest(card=False)
        self.assertEqual((s['words'], s['group'], s['by']), ('At rest', 'Nothing is needed', ''))
        self.assertTrue(s['phase'], 'it does not say in which phase the thread is')
        self.assertFalse(s['wide'], 'its words are cut')

    def test_a_card_shows_it(self):
        self.assertEqual(self.at_rest(card=True)['words'], 'At rest')

    def test_it_has_the_agent_asleep(self):
        for card in (False, True):
            with self.subTest(card=card):
                self.assertEqual(sorted(lines_of(self.at_rest(card)['icon'])), sorted(ASLEEP))

    def test_it_is_as_pale_as_paused(self):
        for form, (rest, paused) in zip(FORMS, self.page()['looks'], strict=True):
            with self.subTest(form=form):
                self.assertIsNotNone(rest, 'no badge says "At rest"')
                self.assertEqual(rest, paused)

    def test_the_other_ways_of_a_thread_are_still_shown(self):
        """Guard."""
        for card in (False, True):
            there = {(s['level'], s['by']) for s in self.page()['shown'] if s['card'] == card}
            self.assertEqual(set(STANDS) - {('rest', '')} - there, set())

    def test_the_text_tells_it_from_paused(self):
        """The words that the person approved. The old ones are gone."""
        says = self.page()['says']
        self.assertIn('A pale fill means that nothing is needed. "Paused" says that the person stopped the thread. '
                      '"At rest" says that the agent is idle and asks nothing.', says)
        self.assertNotIn('also when the person paused the thread', says)

    def test_the_html_names_it(self):
        lines = self.page()['html'].split('\n')
        self.assertRegex(next(x for x in lines if x.startswith('data-level:')), r'\brest\b')
        self.assertRegex(next(x for x in lines if x.startswith('The icon:')), r'(?i)own-agent-asleep \([^)]*rest[^)]*\)')

    def test_the_icon_has_its_one_meaning(self):
        found = [i for i in self.page()['icons'] if i['name'] == 'own-agent-asleep']
        self.assertEqual(len(found), 1, 'the topic Icons lists own-agent-asleep %d times' % len(found))
        self.assertTrue(found[0]['means'], 'it has no meaning')
        self.assertNotIn('Free', found[0]['group'])
        self.assertEqual(sorted(lines_of(found[0]['icon'])), sorted(ASLEEP))


class TheSite(unittest.TestCase):
    def test_it_can_be_built(self):
        """Guard."""
        engine = pathlib.Path(os.environ.get('LOOM_ENGINE') or ROOT.parent / 'loom-engine')
        if not importlib.util.find_spec('markdown') or not (engine / 'docs/roadmap.md').exists():
            self.skipTest('the package markdown or a clone of loom-engine is missing')
        with tempfile.TemporaryDirectory() as folder:
            ran = subprocess.run([sys.executable, '-B', str(ROOT / 'site/build.py'), folder + '/site'], capture_output=True, text=True, timeout=120)
            self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
            self.assertTrue((pathlib.Path(folder) / 'site/design-system/index.html').exists())


if __name__ == '__main__':
    unittest.main()
