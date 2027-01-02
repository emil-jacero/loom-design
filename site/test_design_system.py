#!/usr/bin/env python3
"""Tries the check of the Design System, and looks at its page in a browser.

    python3 site/test_design_system.py

It changes nothing in the repo: what is made wrong on purpose is made wrong in a copy, in a temporary folder.
The colours that a person sees are read from Chromium without a window. It is taken from CHROMIUM, from the
path, or from the folder of Playwright. Without one, those tests are skipped, and the last line says so.
The site is built when the package markdown and a clone of loom-engine are there (see README.md), else skipped.
"""
import base64, fcntl, functools, html, importlib.util, json, math, os, pathlib, re, select, shutil, subprocess, sys, tempfile, time, unittest

sys.dont_write_bytecode = True
import design_system

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOCK = 'mocks/factory-complete/index.html'
THEMES = ('great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite')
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


class Browser:
    """A Chromium without a window, for what one page load cannot show: a pointer that moves, a finger, and keys.
    It is told what to do through two pipes (the DevTools protocol), so nothing has to be installed for it."""

    def __init__(self):
        self.folder, self.count, self.rest = tempfile.mkdtemp(), 0, b''
        (theirs, ours), (mine, their) = os.pipe(), os.pipe()
        # The browser reads from 3 and writes to 4. High numbers first, so that neither is taken already.
        high = [fcntl.fcntl(fd, fcntl.F_DUPFD, 10) for fd in (theirs, their)]
        self.ran = subprocess.Popen(['sh', '-c', 'exec "$@" 3</dev/fd/%d 4>/dev/fd/%d' % tuple(high), 'sh', chromium(), '--headless', '--disable-gpu', '--no-sandbox',
                                     '--remote-debugging-pipe', '--user-data-dir=' + self.folder, 'about:blank'],
                                    pass_fds=high, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for fd in (theirs, their, *high):
            os.close(fd)
        self.to, self.back = ours, mine
        self.page, self.down = None, False
        target = self.send('Target.createTarget', url='about:blank')['targetId']
        self.page = self.send('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
        self.send('Page.enable')

    def close(self):
        try:
            self.page = None
            self.send('Browser.close')
            self.ran.wait(10)
        except (OSError, AssertionError, subprocess.TimeoutExpired):
            self.ran.kill()
            self.ran.wait()
        os.close(self.to)
        os.close(self.back)
        shutil.rmtree(self.folder, ignore_errors=True)

    def hear(self, until):
        """The next message that is wanted. Each one ends with a zero byte."""
        end = time.monotonic() + 30
        while True:
            while b'\0' in self.rest:
                one, self.rest = self.rest.split(b'\0', 1)
                one = json.loads(one)
                if until(one):
                    return one
            if not select.select([self.back], [], [], max(0, end - time.monotonic()))[0]:
                raise AssertionError('the browser does not answer')
            more = os.read(self.back, 1 << 20)
            if not more:
                raise AssertionError('the browser has ended')
            self.rest += more

    def send(self, method, **params):
        self.count += 1
        number = self.count
        os.write(self.to, json.dumps({'id': number, 'method': method, 'params': params, **({'sessionId': self.page} if self.page else {})}).encode() + b'\0')
        got = self.hear(lambda m: m.get('id') == number)
        if 'error' in got:
            raise AssertionError('%s: %s' % (method, got['error']))
        return got['result']

    def open(self, address, width, finger=False, height=900):
        if self.down:  # a test that failed did not lift it
            self.finger('touchEnd')
        self.send('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=finger)
        self.send('Emulation.setTouchEmulationEnabled', enabled=finger)
        self.send('Input.dispatchMouseEvent', type='mouseMoved', x=1, y=1)
        self.send('Page.navigate', url=address)
        self.hear(lambda m: m.get('method') == 'Page.loadEventFired')
        self.run('return document.fonts.ready.then(() => 0)')

    def run(self, script, *given):
        """Runs a script in the page after it was drawn again, and gives back what the script returns."""
        got = self.send('Runtime.evaluate', awaitPromise=True, returnByValue=True, expression='''
            new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))).then(() => ((...given) => {%s})(...%s))''' % (script, json.dumps(given)))
        if 'exceptionDetails' in got:
            raise AssertionError('the script in the page broke: ' + json.dumps(got['exceptionDetails'])[:600])
        return got['result'].get('value')

    def pointer(self, x, y, does='mouseMoved', **more):
        self.send('Input.dispatchMouseEvent', type=does, x=x, y=y, **more)

    def press(self, x, y):
        self.pointer(x, y)
        for does in ('mousePressed', 'mouseReleased'):
            self.pointer(x, y, does, button='left', clickCount=1)

    def finger(self, does, *at):
        self.down = does != 'touchEnd'
        self.send('Input.dispatchTouchEvent', type=does, touchPoints=[{'x': at[0], 'y': at[1]}] if at else [])

    def key(self, name):
        code = {'End': 35, 'Home': 36, 'ArrowLeft': 37, 'ArrowUp': 38, 'ArrowRight': 39, 'ArrowDown': 40, 'Tab': 9, 'Enter': 13, 'Escape': 27}[name]
        for does in ('rawKeyDown', 'keyUp'):
            self.send('Input.dispatchKeyEvent', type=does, key=name, code=name, windowsVirtualKeyCode=code)

    def picture(self, x, y, width, height):
        return base64.b64decode(self.send('Page.captureScreenshot', format='png', clip={'x': x, 'y': y, 'width': width, 'height': height, 'scale': 1})['data'])


class OnACopy(unittest.TestCase):
    """python3 site/design_system.py, on a copy in which something was made wrong."""

    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = pathlib.Path(held.name)
        shutil.copytree(ROOT / 'design-system', self.root / 'design-system')
        for file in ('site/design_system.py', *design_system.COPIES):
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / file, self.root / file)
        self.css = (ROOT / 'design-system/loom.css').read_text()

    def run_on(self, css):
        """What the check says when loom.css reads so. The copies are made new first, so they are never what is wrong."""
        (self.root / 'design-system/loom.css').write_text(css)
        ran = subprocess.run([sys.executable, 'site/design_system.py', '--copy'], cwd=self.root, capture_output=True, text=True, timeout=60)
        self.assertNotIn('Traceback', ran.stderr, 'the check broke, and said nothing')
        return ran.returncode, (ran.stdout + ran.stderr).strip()

    def stops(self, css, name=r'\.status|at rest'):
        code, says = self.run_on(css)
        self.assertNotEqual(code, 0, 'the check passed, and says: ' + says)
        self.assertTrue([x for x in says.split('\n') if re.search(name, x, re.I)], 'no line names the text (%s): %s' % (name, says))


class TheCheck(OnACopy):
    """The words of "At rest"."""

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
        """A colour that can be read in one form and not in another. Each of the ten forms is the reason once."""
        values = design_system.forms(self.css)
        fails = {}
        for name in set.intersection(*(set(v) for v in values.values())):
            in_forms = {form for form, v in values.items() if design_system.contrast(v[name], v['quiet']) < 4.5}
            if 0 < len(in_forms) < len(FORMS):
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

    def test_every_section_of_the_additions_is_held(self):
        self.assertLessEqual({'card', 'choice', 'picker', 'status', 'graph', 'files', 'code', 'two versions', 'figures', 'files that go along', 'document', 'steps', 'notice', 'field that searches', 'terminal'}, set(design_system.LISTED))

    def test_the_second_uses_are_held_too(self):
        """Card, choice and picker, which the page had before."""
        for one in ('a.card .tags', '.choice[role=radio] b', '.modes:not(:has(svg))>.mode'):
            with self.subTest(rule=one):
                at = self.css.index('/* ---------- %s ---------- */' % {'a': 'card', '.c': 'choice', '.m': 'picker'}[one[:1] if one[0] == 'a' else one[:2]])
                self.stops(self.css[:at] + self.css[at:].replace('*/\n', '*/\n%s{color:var(--line)}\n' % one, 1), re.escape(one))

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
            const looks = ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite'].flatMap(theme => ['light', 'dark'].map(mode => {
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


class TheGraphInTheCheck(OnACopy):
    """Each text of a graph can be read, and the check stops when one cannot."""
    SECTION, UNKNOWN = 'graph', '.graph .is .since'

    def section(self):
        """Where the styles of the part begin and end in loom.css."""
        found = re.search(r'/\* -{10} %s -{10} \*/(.*?)(?=/\* -{10} |\Z)' % self.SECTION, self.css, re.S)
        self.assertIsNotNone(found, 'loom.css has no section "%s"' % self.SECTION)
        return found.span(1)

    def rules(self):
        """Each rule in there that gives a text its colour: (where the rule is, where its colour is, its first selector)."""
        start, end = self.section()
        out = [(m.span(), m.span(2), design_system.apart(m[1])[0]) for m in
               re.finditer(r'(?m)^([^{}/\n][^{}\n]*)\{(?:[^{}]*;)?color:([^;}]+)[^{}]*\}', self.css[:end]) if m.start() >= start and m[2] != 'inherit']
        self.assertTrue(out, 'no rule in the section "%s" gives a text its colour' % self.SECTION)
        return out

    def test_a_text_that_is_too_pale(self):
        for _, (start, end), name in self.rules():
            with self.subTest(text=name):
                self.stops(self.css[:start] + 'var(--hair)' + self.css[end:], re.escape(name))

    def test_a_colour_that_the_check_does_not_know(self):
        for _, (start, end), name in self.rules():
            with self.subTest(text=name):
                self.stops(self.css[:start] + '#8a8a8a' + self.css[end:], re.escape(name))

    def test_a_rule_that_is_gone(self):
        for (start, end), _, name in self.rules():
            with self.subTest(text=name):
                self.stops(self.css[:start] + self.css[end:], re.escape(name))

    def test_a_rule_that_the_list_does_not_hold(self):
        end = self.section()[1]
        self.stops(self.css[:end] + self.UNKNOWN + '{color:var(--ink)}\n' + self.css[end:], re.escape(self.UNKNOWN))


class TheFiguresInTheCheck(TheGraphInTheCheck):
    """The same for the figures in the side."""
    SECTION, UNKNOWN = 'figures', '.figures .says-it .since'


class TwoVersionsInTheCheck(OnACopy):
    def test_a_rule_that_the_list_does_not_hold(self):
        """The section may have no colour of its own today. The check looks at it all the same."""
        mark = '/* ---------- two versions ---------- */\n'
        self.assertIn(mark, self.css)
        self.stops(self.css.replace(mark, mark + '.pair .since{color:var(--ink)}\n'), r'\.pair \.since')


# What a graph says, in the page: the large number, the words beside it, the line of the moment, and its points.
# Places are in percent of the area. Something that cannot be seen is not there.
READING = '''
    const graphs = [...document.querySelectorAll('#graph .shown .graph')], g = graphs[given[0]], area = g.querySelector('.area').getBoundingClientRect();
    const there = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && s.visibility === 'visible' && +s.opacity > 0; };
    const at = e => { const r = e.getBoundingClientRect(); return {left: (r.x + r.width / 2 - area.x) / area.width * 100, top: (r.y + r.height / 2 - area.y) / area.height * 100}; };
    const read = g => { const is = g.querySelector('.is'), b = is.querySelector('b'), all = is.textContent, clean = t => t.replace(/\\s+/g, ' ').trim();
      return {number: clean(b.textContent), beside: clean(all.slice(0, all.indexOf(b.textContent)) + ' ' + all.slice(all.indexOf(b.textContent) + b.textContent.length)),
        hairs: [...g.querySelectorAll('.area .hair')].filter(there).map(e => at(e).left),
        points: [...g.querySelectorAll('.area .dot:not([data-by=error])')].filter(there).map(at)}; };
'''
MOMENT = {'hour': r'\d\d:\d\d', 'day': r'(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d\d:\d\d',
          'disk': r'\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)'}


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheGraph(unittest.TestCase):
    """The examples on the page, with a real pointer, a finger and keys. What a graph has to say comes from its own table."""
    PAGE, PAGE_TEXT = (ROOT / 'design-system/index.html').as_uri(), (ROOT / 'design-system/index.html').read_text()

    @classmethod
    def setUpClass(cls):
        cls.browser, cls.walked = Browser(), {}
        cls.addClassCleanup(cls.browser.close)

    def open(self, width=1280, finger=False):
        self.browser.open(self.PAGE, width, finger)
        self.count = self.browser.run('return document.querySelectorAll("#graph .shown .graph").length')
        self.assertTrue(self.count, 'the page shows no graph')

    def read(self, n):
        return self.browser.run(READING + 'return read(g)', n)

    def area(self, n):
        """Brings a graph into the middle of the window, and says where its area is."""
        box = self.browser.run(READING + '''g.querySelector('.area').scrollIntoView({block: 'center', behavior: 'instant'});
            const r = g.querySelector('.area').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]''', n)
        self.assertGreater(min(box[2:]), 20, 'the area of graph %d has no size' % n)
        return box

    def spot(self, n, share, height=.5):
        x, y, w, h = self.area(n)
        return x + w * share / 100, y + h * height

    @staticmethod
    def moment(reading):
        found = re.fullmatch('at (.+)', reading['beside'])
        return found and found[1]

    def focus(self, n):
        self.browser.run(READING + 'g.querySelector(".area").focus({preventScroll: true})', n)

    def walk(self, n):
        """Goes through all moments of a graph with the arrow keys: first back, then to the end. In the order of time.
        Once for each graph, because what is found does not hang on the width. The graph is left again."""
        if n in self.walked:
            return self.walked[n]
        self.focus(n)
        seen_so_far = {}
        for key in ('ArrowLeft', 'ArrowRight'):
            last = None
            for _ in range(2000):
                self.browser.key(key)
                now = self.read(n)
                says = (now['number'], now['beside'])
                if says == last or (key == 'ArrowLeft' and says in seen_so_far):
                    break
                if self.moment(now):
                    seen_so_far.setdefault(says, now)
                last = says
        out = list(seen_so_far.values())
        self.assertGreater(len(out), 2, 'the arrow keys go through no moments of graph %d' % n)
        for one in out:
            self.assertEqual(len(one['hairs']), 1, 'no line shows where "%(number)s %(beside)s" is' % one)
        self.browser.run('document.activeElement.blur()')
        self.walked[n] = sorted(out, key=lambda r: r['hairs'][0])
        return self.walked[n]

    def rows(self, n):
        return [tuple(r) for r in self.browser.run(READING + '''return [...g.querySelectorAll('details table tbody tr')].map(r =>
            [...r.children].slice(0, 2).map(c => c.textContent.replace(/\\s+/g, ' ').trim()))''', n)]

    def every(self):
        for n in range(self.count):
            yield n, self.subTest(graph=n)

    # What it says

    def test_the_four_ways_to_say_a_moment(self):
        """ "43% at 16:16", "Not measured at 16:16", "at Tue 16:16" for a day or a week, and "at 3 Dec" for the disks."""
        self.open()
        kinds, gaps = set(), 0
        for n, on in self.every():
            with on:
                said = self.walk(n)
                kind = [k for k, form in MOMENT.items() if all(re.fullmatch(form, self.moment(r)) for r in said)]
                self.assertEqual(len(kind), 1, 'its moments have no one form: %s' % sorted({r['beside'] for r in said})[:5])
                kinds.update(kind)
                for r in said:
                    self.assertRegex(r['number'], r'^(\d.*|Not measured)$')
                gaps += any(r['number'] == 'Not measured' for r in said)
        self.assertEqual(kinds, set(MOMENT), 'not each of the forms is shown')
        self.assertTrue(gaps, 'no graph on the page has a gap')

    def test_the_table_holds_the_same_figures(self):
        self.open()
        for n, on in self.every():
            with on:
                rows, now = self.rows(n), self.read(n)
                table = dict(rows)
                self.assertTrue(rows, 'the table has no figures')
                self.assertEqual(len(table), len(rows), 'a moment stands twice in the table')
                said = {self.moment(r): r['number'] for r in self.walk(n)}
                for moment, number in said.items():
                    if number != 'Not measured' or moment in table:
                        self.assertEqual(table.get(moment), number, 'at ' + moment)
                # The last figure is the one of now, and may have no moment of its own.
                left = [row for row in rows if row[0] not in said]
                self.assertLessEqual(len(left), 1, 'the graph does not say these: %s' % left[:5])
                for row in left:
                    self.assertEqual(row[1], now['number'])

    def test_the_table_opens_below(self):
        self.open()
        for n, on in self.every():
            with on:
                self.browser.run(READING + 'g.querySelector("summary").scrollIntoView({block: "center", behavior: "instant"})', n)
                look = READING + '''const d = g.querySelector('details'), t = d.querySelector('table').getBoundingClientRect(), s = d.querySelector('summary').getBoundingClientRect();
                    return {open: d.open, x: s.x + 4, y: s.y + s.height / 2, top: t.top, height: t.height, plot: g.querySelector('.plot').getBoundingClientRect().bottom}'''
                was = self.browser.run(look, n)
                self.assertFalse(was['open'])
                self.browser.press(was['x'], was['y'])
                now = self.browser.run(look, n)
                self.assertTrue(now['open'], 'a press on its words does not open it')
                self.assertGreater(now['height'], 0)
                self.assertGreaterEqual(now['top'], now['plot'])

    # The line

    def test_the_line_says_what_the_number_says(self):
        """At each moment the point is where the scale has the number, and it lies on the line."""
        self.open()
        for n, on in self.every():
            with on:
                said = [r for r in self.walk(n) if r['number'] != 'Not measured']
                scale = [float(re.search(r'[\d.]+', t)[0]) for t in self.browser.run(READING + 'return [...g.querySelectorAll(".scale>*")].map(e => e.textContent)', n)]
                line = self.browser.run(READING + '''return given[1].map(x => [...g.querySelectorAll('.area path.run')].flatMap(p => {
                    const b = p.getBBox(); if (x < b.x - .3 || x > b.x + b.width + .3) return [];
                    let a = 0, z = p.getTotalLength(); for (let i = 0; i < 30; i++) { const m = (a + z) / 2; if (p.getPointAtLength(m).x < x) a = m; else z = m; }
                    return [p.getPointAtLength(a).y]; }))''', n, [r['hairs'][0] for r in said])
                for r, y in zip(said, line, strict=True):
                    says = '%(number)s %(beside)s' % r
                    self.assertEqual(len(r['points']), 1, says)
                    self.assertAlmostEqual(r['points'][0]['left'], r['hairs'][0], delta=.6, msg=says)
                    want = (scale[0] - float(re.match(r'[\d.]+', r['number'])[0])) / (scale[0] - scale[-1]) * 100
                    self.assertAlmostEqual(r['points'][0]['top'], want, delta=1.5, msg=says)
                    self.assertEqual(len(y), 1, 'the line is not there at ' + says)
                    self.assertAlmostEqual(y[0], r['points'][0]['top'], delta=1.5, msg=says)

    def test_a_gap_stays_a_gap(self):
        self.open()
        gaps = 0
        for n, on in self.every():
            with on:
                runs, fills = self.browser.run(READING + '''return ['run', 'under'].map(c => [...g.querySelectorAll('.area path.' + c)].map(p => { const b = p.getBBox(); return [b.x, b.x + b.width]; }))''', n)
                self.assertTrue(runs, 'it has no line')
                self.assertEqual(len(fills), len(runs), 'each stretch has one line and one fill')
                for r in self.walk(n):
                    if r['number'] != 'Not measured':
                        continue
                    gaps += 1
                    x = r['hairs'][0]
                    self.assertEqual(r['points'], [], 'a point says that something was measured %(beside)s' % r)
                    self.assertFalse([s for s in runs + fills if s[0] + .01 < x < s[1] - .01], 'the line goes on over the gap %(beside)s' % r)
        self.assertTrue(gaps, 'no graph on the page has a gap')

    # The pointer, a finger, the keys

    def nearest(self, said, now, share):
        """What may be said at a place: the moment that is nearest, and both when the place is between two."""
        far = [(abs(r['hairs'][0] - share), r['number'], r['beside']) for r in said]
        if not any(abs(r['hairs'][0] - 100) < .3 for r in said):
            far.append((abs(100 - share), now['number'], now['beside']))
        least = min(far)[0]
        return {x[1:] for x in far if x[0] < least + .5}

    def test_a_figure_alone_between_two_gaps_is_seen(self):
        """The same page, with one figure more in the middle of the first gap."""
        self.assertEqual(self.PAGE_TEXT.count(', 22: null, 23: null,'), 1, 'the example has another gap now')
        with tempfile.TemporaryDirectory() as folder:
            page = pathlib.Path(folder) / 'page.html'
            page.write_text(self.PAGE_TEXT.replace(', 22: null, 23: null,', ', 22: 56, 23: null,').replace('<head>', '<head><base href="%s/">' % (ROOT / 'design-system').as_uri(), 1))
            self.browser.open(page.as_uri(), 1280)
            self.assertEqual(self.rows(0)[22][1], '56%')
            piece = []
            for k in (22, 23):  # the figure alone, and the gap beside it
                x, y = self.spot(0, k / 59 * 100, .44)
                piece.append(self.browser.picture(round(x) - 3, round(y + self.browser.run('return scrollY')) - 3, 6, 6))
        self.assertNotEqual(*piece, 'nothing is drawn where the figure stands')

    def test_the_pointer_reads_it(self):
        for width in (1280, 390):
            self.open(width)
            for n in range(self.count):
                with self.subTest(width=width, graph=n):
                    now = self.read(n)
                    said = self.walk(n)
                    for share in [.3, *range(3, 100, 6), 99.7]:
                        self.browser.pointer(*self.spot(n, share))
                        r = self.read(n)
                        self.assertIn((r['number'], r['beside']), self.nearest(said, now, share), 'at %s percent of the width' % share)
                    self.browser.pointer(1, 1)
                    self.assertEqual(self.read(n), now, 'the pointer has left')

    def test_the_height_of_the_pointer_does_not_matter(self):
        self.open()
        for n, on in self.every():
            with on:
                now, said = self.read(n), []
                for height in (.05, .5, .95):
                    self.browser.pointer(*self.spot(n, 30, height))
                    said.append(self.read(n))
                self.assertNotEqual(said[0], now, 'the pointer says nothing')
                self.assertEqual(said, said[:1] * 3)
                self.browser.pointer(1, 1)

    def test_a_press_keeps_nothing(self):
        """A press gives the graph the focus. The number still goes back when the pointer has left."""
        self.open()
        for n, on in self.every():
            with on:
                now = self.read(n)
                self.browser.press(*self.spot(n, 30))
                self.assertNotEqual(self.read(n), now, 'the pointer says nothing')
                self.browser.pointer(1, 1)
                self.assertEqual(self.read(n), now)

    def test_a_finger_reads_it(self):
        """Under the finger stands what the table has for this place, and nothing stays when it has gone."""
        self.open(390, finger=True)
        for n, on in self.every():
            with on:
                now, rows = self.read(n), self.rows(n)
                under = lambda share: rows[round(share / 100 * (len(rows) - 1))]
                for share in (8, 37, 62, 91):
                    self.browser.finger('touchStart', *self.spot(n, share))
                    says = self.read(n)
                    self.assertEqual((self.moment(says), says['number']), under(share), 'a finger at %d%%' % share)
                    self.browser.finger('touchEnd')
                x, y = self.spot(n, 20)
                self.browser.finger('touchStart', x, y)
                first = self.read(n)
                self.assertTrue(self.moment(first), 'a finger on it says "%(number)s %(beside)s"' % first)
                for step in range(1, 9):
                    self.browser.finger('touchMove', x + step * 15, y)
                then = self.read(n)
                self.assertTrue(self.moment(then), 'a finger that moves sideways says "%(number)s %(beside)s"' % then)
                self.assertGreater(then['hairs'][0], first['hairs'][0] + 10, 'it does not follow the finger')
                self.browser.finger('touchEnd')
                self.assertEqual(self.read(n), now, 'the finger is gone')

    def test_a_tap_keeps_nothing(self):
        """After a tap the browser also sends what a mouse would do, some time later."""
        self.open(390, finger=True)
        for n, on in self.every():
            with on:
                now, at = self.read(n), self.spot(n, 30)
                self.browser.finger('touchStart', *at)
                self.assertNotEqual(self.read(n), now, 'the finger says nothing')
                self.browser.finger('touchEnd')
                time.sleep(.6)
                self.assertEqual(self.read(n), now)

    def test_a_finger_that_goes_up_scrolls_the_page(self):
        self.open(390, finger=True)
        now, (x, y) = self.read(0), self.spot(0, 30)
        was = self.browser.run('return scrollY')
        self.browser.finger('touchStart', x, y)
        self.assertNotEqual(self.read(0), now, 'the finger says nothing')
        for step in range(1, 11):
            self.browser.finger('touchMove', x, y - step * 20)
        self.assertGreater(self.browser.run('return scrollY'), was + 50, 'the page stays where it is')
        self.browser.finger('touchEnd')
        time.sleep(.6)
        self.assertEqual(self.read(0), now)

    def test_the_keys_read_it(self):
        self.open()
        for n, on in self.every():
            with on:
                now = self.read(n)
                self.assertGreaterEqual(self.browser.run(READING + 'return g.querySelector(".area").tabIndex', n), 0, 'Tab does not come to it')
                self.focus(n)
                places = []
                for key in ['ArrowLeft'] * 4 + ['ArrowRight'] * 2:
                    self.browser.key(key)
                    r = self.read(n)
                    self.assertTrue(r['hairs'], '%s says "%s %s", and shows no place' % (key, r['number'], r['beside']))
                    places.append(r['hairs'][0])
                self.assertEqual(places[:4], sorted(set(places[:4]), reverse=True), 'the left arrow goes back')
                self.assertEqual([round(p, 2) for p in places[4:]], [round(p, 2) for p in places[2:0:-1]], 'the right arrow goes the same way again')
                self.browser.key('Tab')
                self.assertEqual(self.read(n), now, 'the keyboard has gone on')

    def test_it_is_said_to_somebody_who_cannot_see_it(self):
        """The value of the graph has the number and its moment, and Home and End go to the ends."""
        self.open()
        said = "return document.querySelectorAll('#graphs .area')[0].getAttribute('aria-valuetext')"
        self.assertRegex(self.browser.run(said), r'^38% now$')
        self.focus(0)
        self.browser.key('Home')
        self.assertRegex(self.browser.run(said), r'^\d+% at 15:33$')
        self.browser.key('End')
        self.assertRegex(self.browser.run(said), r'^38% at 16:32$')

    def test_a_mouse_that_passes_leaves_the_keyboard_its_moment(self):
        self.open()
        self.focus(0)
        for _ in range(5):
            self.browser.key('ArrowLeft')
        kept = self.read(0)
        self.browser.pointer(*self.spot(0, 30))
        self.assertNotEqual(self.read(0), kept, 'the pointer says nothing')
        self.browser.pointer(1, 1)
        self.assertEqual(self.read(0), kept)

    def test_only_one_graph_answers(self):
        self.open()
        self.assertGreater(self.count, 1, 'the page shows one graph only')
        now = [self.read(n) for n in range(self.count)]
        for n, on in self.every():
            with on:
                self.browser.pointer(*self.spot(n, 30))
                self.assertEqual([k for k in range(self.count) if self.read(k) != now[k]], [n])
                self.browser.pointer(1, 1)

    def test_nothing_floats_at_the_pointer(self):
        """The number is the only word on the page that changes, and the browser has no words of its own to show."""
        self.open()
        words = '''const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('.graph .is, script')) e.remove(); return c.textContent.replace(/\\s+/g, ' ');'''
        for n, on in self.every():
            with on:
                was, now = self.browser.run(words), self.read(n)
                self.browser.pointer(*self.spot(n, 30))
                self.assertNotEqual(self.read(n), now, 'the pointer says nothing')
                self.assertEqual(self.browser.run(words), was)
                self.assertEqual(self.browser.run(READING + 'return g.querySelectorAll("[title], svg title").length', n), 0)
                self.browser.pointer(1, 1)

    # How it looks

    def test_everything_has_its_place(self):
        """At rest and at each moment nothing sticks out or is cut, and the plot does not move below the number."""
        look = READING + '''const box = g.getBoundingClientRect(), out = [];
            if (document.documentElement.scrollWidth > innerWidth) out.push('the page is wider than the window');
            for (const e of g.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (!r.width || e.closest('svg') || e.closest('.table')) continue;
              if (r.left < box.left - .5 || r.right > box.right + .5) out.push('sticks out: ' + (e.className || e.tagName));
              if (e.clientWidth && e.scrollWidth > e.clientWidth + 1 && !e.matches('.area, .plot')) out.push('is cut: ' + (e.className || e.tagName)); }
            return {out, plot: g.querySelector('.plot').getBoundingClientRect().top - box.top, high: g.querySelector('.area').getBoundingClientRect().height}'''
        for width in (1280, 390):
            self.open(width)
            for n in range(self.count):
                with self.subTest(width=width, graph=n):
                    rest = self.browser.run(look, n)
                    self.assertGreater(rest['high'], 40, 'the plot has no height')
                    self.assertEqual(rest['out'], [])
                    for share in (.3, 15, 30, 45, 60, 75, 99.7):
                        self.browser.pointer(*self.spot(n, share))
                        self.assertEqual(self.browser.run(look, n), rest, 'at %s percent of the width' % share)
                        if share < 99:
                            self.assertTrue(self.moment(self.read(n)), 'the pointer says nothing at %s percent of the width' % share)
                    self.browser.pointer(1, 1)

    def test_its_colours_in_every_form(self):
        """Quiet: the line has the colour of what is used in a meter. Red is only for an error, whose meaning stands below in words."""
        self.open()
        looks = self.browser.run('''
            const R = document.documentElement, topic = document.querySelector('#graph .shown'), S = getComputedStyle, out = {};
            const ref = topic.appendChild(document.createElement('div')); ref.innerHTML = '<span class="meter"><i></i></span><u style="color:var(--error)"></u>';
            const ground = e => { for (; e; e = e.parentElement) { const c = S(e).backgroundColor; if (!/^rgba.*, 0\\)$/.test(c)) return c; } };
            for (const d of topic.querySelectorAll('details')) d.open = true;
            for (const theme of ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite']) for (const mode of ['light', 'dark']) { R.dataset.theme = theme; R.dataset.mode = mode;
              out[theme + ' ' + mode] = {used: S(ref.querySelector('i')).backgroundColor, error: S(ref.querySelector('u')).color,
                runs: [...topic.querySelectorAll('.run')].map(e => [S(e).stroke, ground(e.closest('.area'))]), fill: [...topic.querySelectorAll('.run')].map(e => S(e).fill),
                red: [...topic.querySelectorAll('.dot[data-by=error]')].map(e => [S(e).backgroundColor, ground(e.closest('.area')), e.closest('.graph').querySelector('.marks')?.textContent.trim() || '']),
                texts: [...topic.querySelectorAll('.graph *')].filter(e => [...e.childNodes].some(c => c.nodeType === 3 && c.data.trim())).map(e => [e.className || e.localName, S(e).color, ground(e)])}; }
            return out;''')
        hexed = lambda c: '#%02x%02x%02x' % tuple(int(x) for x in re.findall(r'\d+', c)[:3])
        self.assertEqual(len(looks), len(FORMS))
        for form, was in looks.items():
            with self.subTest(form=form):
                self.assertTrue(was['runs'], 'there is no line')
                self.assertEqual({r[0] for r in was['runs']}, {was['used']})
                self.assertEqual(set(was['fill']), {'none'})
                self.assertTrue(was['red'], 'no graph shows an error')
                for colour, ground, says in was['red']:
                    self.assertEqual(colour, was['error'])
                    self.assertTrue(says, 'no words below the graph say what the red point is')
                    self.assertGreaterEqual(design_system.contrast(hexed(colour), hexed(ground)), 2.5)
                for colour, ground in was['runs']:
                    self.assertGreaterEqual(design_system.contrast(hexed(colour), hexed(ground)), 2.5)
                for name, colour, ground in was['texts']:
                    self.assertGreaterEqual(design_system.contrast(hexed(colour), hexed(ground)), 4.5, name)

    def test_the_topic_says_how(self):
        self.open()
        was = self.browser.run('''const t = document.querySelector('#graph'); return {title: t.querySelector('h2').textContent, linked: !!document.querySelector('.contents a[href="#graph"]'),
            texts: ['does', 'behaves', 'looks'].map(k => t.querySelectorAll(`[data-ui=part-${k}] li`).length), html: t.querySelector('.how pre').textContent}''')
        self.assertEqual(was['title'], 'Graph')
        self.assertTrue(was['linked'], 'the list at the top of the page does not name it')
        self.assertNotIn(0, was['texts'], 'one of the three texts is empty: does, behaves, looks')
        for name in ('sheet graph', 'is', 'plot', 'scale', 'area', 'times', 'under', 'run', 'dot', 'hair', 'marks'):
            self.assertRegex(was['html'], r'class="%s"' % name)
        self.assertIn('data-by="error"', was['html'])
        self.assertIn('<details', was['html'])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheStylesOfAGraph(unittest.TestCase):
    """loom.css alone, on a page of another product that places the point and the line of the moment itself."""
    PLOT = ('<!DOCTYPE html><html data-theme="forest" data-mode="light"><head><meta charset="utf-8"><link rel="stylesheet" href="%s"></head><body style="margin:0">'
            '<figure class="sheet graph" style="margin:20px;width:300px"><p class="is"><b>43%%</b>at 16:16</p><div class="plot"><div class="scale"><span>100%%</span><span>0%%</span></div>'
            '<div class="area" tabindex="0"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="under" d="M0 90L20 90L20 100L0 100Z"/><path class="run" d="M0 90L20 90"/></svg>'
            '<i class="hair" style="left:80%%"></i><i class="dot" style="left:40%%;top:25%%"></i><i class="dot" data-by="error" style="left:60%%;top:25%%"></i></div>'
            '<div class="times"><span>15:32</span><span>now</span></div></div><p class="marks"><i></i>At 16:10 memory was full</p></figure></body></html>')

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.browser = Browser()
        self.addCleanup(self.browser.close)
        page = pathlib.Path(folder.name) / 'page.html'
        page.write_text(self.PLOT % (ROOT / 'design-system/loom.css').as_uri())
        self.address = page.as_uri()
        self.browser.open(self.address, 500)

    def test_what_the_product_places_is_shown(self):
        """Without a pointer on it: Towpath keeps a moment after a press, and loom.css must not hide it."""
        was = self.browser.run('''const a = document.querySelector('.area').getBoundingClientRect(), p = s => { const e = document.querySelector(s), r = e.getBoundingClientRect(), c = getComputedStyle(e);
            return {x: (r.x + r.width / 2 - a.x) / a.width * 100, y: (r.y + r.height / 2 - a.y) / a.height * 100, w: r.width, h: r.height, seen: c.visibility === 'visible' && c.opacity === '1'}; };
            return {area: a.height, dot: p('.dot'), red: p('.dot[data-by=error]'), hair: p('.hair'), svg: p('svg'), line: [getComputedStyle(document.querySelector('.run')).vectorEffect, getComputedStyle(document.querySelector('.run')).strokeWidth]}''')
        self.assertGreater(was['area'], 40, 'the area has no height')
        for name, x in (('dot', 40), ('red', 60)):
            with self.subTest(point=name):
                self.assertTrue(was[name]['seen'] and was[name]['w'] > 0 and was[name]['h'] > 0, 'it cannot be seen')
                self.assertAlmostEqual(was[name]['x'], x, delta=.5)
                self.assertAlmostEqual(was[name]['y'], 25, delta=.7)
        self.assertTrue(was['hair']['seen'] and was['hair']['w'] > 0, 'the line of the moment cannot be seen')
        self.assertAlmostEqual(was['hair']['x'], 80, delta=.5)
        self.assertAlmostEqual(was['hair']['h'], was['area'], delta=1)
        self.assertAlmostEqual(was['svg']['h'], was['area'], delta=1)
        self.assertEqual(was['line'][0], 'non-scaling-stroke', 'the line gets thicker when the drawing stretches')

    def test_a_point_is_seen_with_high_contrast(self):
        """The setting of a computer that takes the colours away. What is there looks other than where it is not."""
        self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'forced-colors', 'value': 'active'}])
        self.browser.open(self.address, 500)
        self.assertTrue(self.browser.run('return matchMedia("(forced-colors: active)").matches'))
        for what in ('.dot:not([data-by])', '.dot[data-by=error]', '.hair', '.marks i'):
            with self.subTest(what=what):
                x, y, w, h = self.browser.run('const r = document.querySelector(given[0]).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]', what)
                self.assertGreater(min(w, h), 0, 'it has no size')
                clip = (int(x) - 1, int(y) - 1, int(w) + 3, int(h) + 3)
                there = self.browser.picture(*clip)
                self.browser.run('document.querySelector(given[0]).style.visibility = "hidden"', what)
                self.assertNotEqual(there, self.browser.picture(*clip))


# What can be seen, in the page. Something that cannot be seen is not there.
SEEN = """
    const there = e => { const r = e.getBoundingClientRect(); if (r.width <= 1 || r.height <= 1) return false;
      for (; e; e = e.parentElement) { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility !== 'visible' || +s.opacity === 0) return false; } return true; };
    const box = e => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; };
    /* Each piece of text, where it stands, and how many lines it takes. */
    const words = from => { const out = [], walk = document.createTreeWalker(from, NodeFilter.SHOW_TEXT);
      while (walk.nextNode()) { const n = walk.currentNode, e = n.parentElement; if (!n.data.trim() || !there(e)) continue;
        const range = document.createRange(); range.selectNodeContents(n);
        out.push({text: n.data.replace(/\\s+/g, ' ').trim(), weight: +getComputedStyle(e).fontWeight, lines: new Set([...range.getClientRects()].map(r => Math.round(r.top))).size, ...box(range)}); }
      return out; };
    /* What sticks out of a box, and what is cut in it. */
    const bad = from => { const b = box(from), out = []; if (document.documentElement.scrollWidth > innerWidth) out.push('the page is wider than the window');
      for (const w of words(from)) if (w.left < b.left - .5 || w.right > b.right + .5 || w.top < b.top - .5 || w.bottom > b.bottom + .5) out.push('sticks out: ' + w.text);
      for (const e of from.querySelectorAll('*')) if (!e.closest('svg') && there(e)) { const r = box(e), name = e.className || e.localName;
        if (r.left < b.left - .5 || r.right > b.right + .5) out.push('sticks out: ' + name);
        if (e.clientWidth && e.scrollWidth > e.clientWidth + 1) out.push('is cut: ' + name); }
      return out; };
    /* A colour as numbers, on what lies below it. */
    const paint = (...L) => { const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true}); for (const x of L) { c.fillStyle = x; c.fillRect(0, 0, 1, 1); }
      return '#' + [...c.getImageData(0, 0, 1, 1).data].slice(0, 3).map(x => x.toString(16).padStart(2, '0')).join(''); };
    const named = n => { const e = document.body.appendChild(document.createElement('u')); e.style.color = `var(--${n})`; const c = getComputedStyle(e).color; e.remove(); return paint(c); };
    /* Everything in a part that has the orange of what needs the person, or the red of an error. */
    const loud = from => { const not = new Map(['you', 'you-text', 'you-line', 'you-edge', 'error', 'error-tint'].map(n => [named(n), n])), out = [];
      for (const e of [from, ...from.querySelectorAll('*')]) { const s = getComputedStyle(e);
        for (const k of ['color', 'backgroundColor', 'borderTopColor', 'borderLeftColor', 'fill', 'stroke']) { const c = s[k]; if (c === 'none' || /^rgba.*, 0\\)$/.test(c)) continue;
          if (not.has(paint(c))) out.push(`${e.className || e.localName}: ${k} is --${not.get(paint(c))}`); } }
      return out; };
    const inEveryForm = look => { const R = document.documentElement, out = {}; for (const theme of ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite'])
      for (const mode of ['light', 'dark']) { R.dataset.theme = theme; R.dataset.mode = mode; out[theme + ' ' + mode] = look(); } return out; };
"""


class OnThePage(unittest.TestCase):
    """A topic of the page in a real browser, and its examples alone, on the page of another product."""
    PAGE = (ROOT / 'design-system/index.html').as_uri()
    # Nothing moves while it is measured.
    PRODUCT = ('<!DOCTYPE html><html data-theme="forest" data-mode="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
               '<link rel="stylesheet" href="%s"><style>*{transition:none!important}</style></head><body>%s</body></html>')

    @classmethod
    def setUpClass(cls):
        cls.browser = Browser()
        cls.addClassCleanup(cls.browser.close)
        held = tempfile.TemporaryDirectory()
        cls.addClassCleanup(held.cleanup)
        cls.folder = pathlib.Path(held.name)

    def product(self, name, body):
        """A page that loads loom.css alone: no style and no script of the page of the Design System. Gives back its address."""
        page = self.folder / (name + '.html')
        page.write_text(self.PRODUCT % ((ROOT / 'design-system/loom.css').as_uri(), body))
        return page.as_uri()

    def says_how(self, id, title, holds):
        self.browser.open(self.PAGE, 1280)
        was = self.browser.run("""const t = document.getElementById(given[0]); return {title: t.querySelector('h2').textContent, linked: !!document.querySelector(`.contents a[href="#${given[0]}"]`),
            texts: ['does', 'behaves', 'looks'].map(k => t.querySelectorAll(`[data-ui=part-${k}] li`).length), html: t.querySelector('.how pre').textContent}""", id)
        self.assertEqual(was['title'], title)
        self.assertTrue(was['linked'], 'the list at the top of the page does not name it')
        self.assertNotIn(0, was['texts'], 'one of the three texts is empty: does, behaves, looks')
        for part in holds:
            self.assertRegex(was['html'], part)


@unittest.skipUnless(chromium(), 'there is no Chromium')
class EveryText(OnThePage):
    """The check reads loom.css, and somebody wrote down there on which ground a text stands. This looks at the ground that it has."""
    TOPICS = ('card', 'status', 'choice', 'way', 'side', 'bar', 'picker', 'finds', 'along', 'files', 'code', 'versions', 'terminal', 'notice', 'graph', 'figures', 'document', 'steps', 'state')

    def test_it_can_be_read_where_it_stands(self):
        """In every form, on a computer and on a phone, also when it is made pale with opacity."""
        self.look()

    def test_it_can_be_read_under_the_pointer(self):
        """The same page, where each rule for the pointer holds all the time."""
        text = (ROOT / 'design-system/index.html').read_text()
        self.assertEqual(text.count('<link rel="stylesheet" href="loom.css">'), 1)
        css = (ROOT / 'design-system/loom.css').read_text()
        self.assertIn(':hover', css)
        page = self.folder / 'hovered.html'
        page.write_text(text.replace('<link rel="stylesheet" href="loom.css">', '<style>%s</style>' % css.replace(':hover', ':not(.never)')))
        self.look(page.as_uri())

    def look(self, page=OnThePage.PAGE):
        for width in (1280, 390):
            self.browser.open(page, width)
            self.browser.run("document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important}</style>')")
            for topic in self.TOPICS:
                looks = self.browser.run(SEEN + """const S = getComputedStyle, from = document.querySelector(`#${given[0]} .shown`), kept = {}, mixed = (...L) => kept[L] ??= paint(...L); for (const d of from.querySelectorAll('details')) d.open = true;
                    const over = e => { const L = []; for (; e; e = e.parentElement) L.unshift(e); return L; };
                    const seen = (e, name, last = []) => { const L = [...over(e).map(x => S(x)), ...last], ground = L.map(s => s.backgroundColor), pale = L.reduce((p, s) => p * s.opacity, 1);
                      return [name, mixed(...ground, `color-mix(in srgb, ${L.at(-1).color} ${pale * 100}%, transparent)`), mixed(...ground)]; };
                    return inEveryForm(() => [...from.querySelectorAll('*')].filter(there).flatMap(e => {
                      const own = [...e.childNodes].filter(c => c.nodeType === 3 && c.data.trim()).map(c => c.data.trim()).join(' '), number = S(e, '::before');
                      return [...(own ? [seen(e, own)] : []), ...(/[a-z0-9]/i.test(number.content.replace(/^(none|normal)$/, '')) ? [seen(e, 'number ' + number.content, [number])] : [])]; }))""", topic)
                for form, texts in looks.items():
                    with self.subTest(topic=topic, width=width, form=form):
                        self.assertTrue(texts, 'it says nothing')
                        pale = sorted({'%s: %s on %s, %.2f' % (name[:40], colour, ground, design_system.contrast(colour, ground)) for name, colour, ground in texts if design_system.contrast(colour, ground) < 4.5})
                        self.assertEqual(pale, [])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheSizes(OnThePage):
    """What the page says in words about sizes and letters, measured in its own examples. The rest of the look is not held by a test."""

    def test_they_are_as_the_page_says(self):
        read = SEEN + """const e = [...document.querySelectorAll(given[0])].find(there); if (!e) return null; const s = getComputedStyle(e), of = n => { const u = document.body.appendChild(document.createElement('u')); u.style.font = `400 var(--${n})/1 var(--code)`; const v = getComputedStyle(u); const out = [v.fontSize, v.fontFamily]; u.remove(); return out; };
            return {size: ['small', 'second', 'body', 'lead', 'title', 'big'].filter(n => of(n)[0] === s.fontSize)[0], code: s.fontFamily === of('body')[1], strong: +s.fontWeight >= 600, height: Math.round(e.getBoundingClientRect().height), width: Math.round(e.getBoundingClientRect().width), round: s.borderTopLeftRadius};"""
        holds = {1280: {'#document .document h1': {'size': 'big', 'strong': True}, '#document .document h2': {'size': 'title', 'strong': True}, '#document .document h3': {'size': 'lead', 'strong': True},
                        '#document .document h4': {'size': 'body', 'strong': True}, '#document .document': {'width': 700}, '#graph .graph .is b': {'size': 'big', 'strong': True}, '#code .code': {'code': True}, '#terminal .terminal': {'code': True},
                        '#document .document pre': {'code': True}, '#files .folder a': {'height': 40}, '#along .along .button': {'width': 26}, '#notice .notice': {'round': '10px'}, '#side .figures .meter': {'height': 6}, '#meter .meter': {'height': 8}},
                 390: {'#files .folder a': {'height': 44}, '#document .document h1': {'size': 'big'}}}
        for width, parts in holds.items():
            self.browser.open(self.PAGE, width)
            for find, says in parts.items():
                with self.subTest(width=width, part=find):
                    was = self.browser.run(read, find)
                    self.assertIsNotNone(was, 'the page has no such part')
                    self.assertEqual({k: was[k] for k in says}, says)


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheCode(OnThePage):
    """The numbers of the lines, when a product shows a long file and somebody slides it."""

    def slid(self, width, inside, wrap):
        lines = ''.join('<div data-n="%d"><span>%s</span></div>' % (n, 'x' * long) for n, long in ((1, 20), (2, 400), (3, 0), (4, 20)))
        page = self.product('code', '<section class="sheet framed"><div class="code%s">%s</div></section>' % (' wrap' if wrap else '', inside % lines))
        self.browser.open(page, width)
        return self.browser.run("""const c = document.querySelector('.code'), box = c.getBoundingClientRect(); c.scrollLeft = 99999;
            const rows = [...c.querySelectorAll('[data-n]')];
            return {slid: c.scrollLeft, wide: box.width, page: document.documentElement.scrollWidth, end: rows[1].firstElementChild.getBoundingClientRect().right - box.right,
              /* A number stays at the left for as long as its line reaches there. */
              numbers: rows.map(r => r.getBoundingClientRect().right - box.left - parseFloat(getComputedStyle(r, '::before').width))}""")

    def test_the_numbers_stay_when_the_lines_slide(self):
        for width in (1280, 390):
            for name, inside in (('plain', '%s'), ('in sections', '<section style="content-visibility:auto">%s</section>')):
                with self.subTest(width=width, lines=name):
                    was = self.slid(width, inside, False)
                    self.assertGreater(was['slid'], was['wide'], 'it did not slide by more than its own width, so this shows nothing')
                    self.assertGreaterEqual(min(was['numbers']), 0, 'the number of a short line slides away')
                    self.assertLessEqual(was['end'], .5, 'the end of the long line cannot be reached')
                    self.assertLessEqual(was['page'], width)

    def test_the_number_itself_is_seen(self):
        """Not only its line: the same picture at the left edge before and after the lines slide."""
        for width in (1280, 390):
            with self.subTest(width=width):
                self.slid(width, '%s', False)
                x, y = self.browser.run("const c = document.querySelector('.code'), r = c.querySelector('[data-n]').getBoundingClientRect(); return [c.getBoundingClientRect().left, r.top]")
                edge = (round(x) + 2, round(y), 42, 20)
                slid = self.browser.picture(*edge)
                self.browser.run("document.querySelector('.code').scrollLeft = 0")
                there = self.browser.picture(*edge)
                self.assertEqual(slid, there, 'the number is not where it was')
                self.browser.run("document.querySelector('.code [data-n]').dataset.n = ''")
                self.assertNotEqual(self.browser.picture(*edge), there, 'there is no number to see')

    def test_each_kind_of_word_has_a_colour_of_its_own(self):
        """A comment is muted and slanted. The three others differ from the text and from each other."""
        kinds = ('comment', 'keyword', 'text', 'number')
        self.browser.open(self.product('words', '<div class="code"><div data-n="1"><span>x%s</span></div></div>' % ''.join('<i data-word="%s">w</i>' % k for k in kinds)), 1280)
        for form, was in self.browser.run(SEEN + "return inEveryForm(() => ({ink: paint(getComputedStyle(document.querySelector('.code')).color), muted: named('muted'), words: [...document.querySelectorAll('[data-word]')].map(e => [paint(getComputedStyle(e).color), getComputedStyle(e).fontStyle])}))").items():
            with self.subTest(form=form):
                self.assertEqual(was['words'][0], [was['muted'], 'italic'])
                self.assertEqual([w[1] for w in was['words'][1:]], ['normal'] * 3)
                self.assertEqual(len({was['ink'], *(w[0] for w in was['words'])}), 5)

    def test_lines_that_wrap_do_not_slide(self):
        for width in (1280, 390):
            for name, inside in (('plain', '%s'), ('in sections', '<section style="content-visibility:auto">%s</section>')):
                with self.subTest(width=width, lines=name):
                    was = self.slid(width, inside, True)
                    self.assertEqual(was['slid'], 0)
                    self.assertLessEqual(was['end'], .5, 'the long line is cut')


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheFiles(OnThePage):
    LONG = 'a-very-long-name-' * 12
    ROWS = ('<li><a href="#"><i></i><span class="name">pictures</span><small>4 items</small><time>yesterday</time></a></li>'
            '<li><a href="#" aria-current="true"><i></i><span class="name">%s</span><small>6 KB</small><time>2 h ago</time></a></li>'
            '<li><span class="no"><i></i><span class="name">.env</span><small>1 KB</small><time>3 Dec</time></span></li>') % LONG
    LOOK = SEEN + """return [...document.querySelectorAll('.folder li>*')].map(e => { const n = e.querySelector('.name'), b = box(e); return {size: there(e.querySelector(':scope>small')), time: there(e.querySelector('time')), cut: n.scrollWidth > n.clientWidth + 1 || n.scrollHeight > n.clientHeight + 1,
        out: box(n).right > b.right, fill: getComputedStyle(e).backgroundColor}; })"""

    def look(self, narrow, width):
        self.browser.open(self.product('files', '<ul class="folder%s"%s>%s</ul>' % (' narrow' if narrow else '', ' style="width:220px"' if narrow else '', self.ROWS)), width)
        self.assertLessEqual(self.browser.run('return document.documentElement.scrollWidth'), width)
        return self.browser.run(self.LOOK)

    def test_what_each_width_shows(self):
        """All of it on a computer, no time on a phone, and only the names beside an open file. A long name is never cut."""
        for narrow, width, size, when in ((False, 1280, True, True), (False, 390, True, False), (True, 1280, False, False), (True, 390, False, False)):
            with self.subTest(narrow=narrow, width=width):
                for row in self.look(narrow, width):
                    self.assertEqual((row['size'], row['time'], row['cut'], row['out']), (size, when, False, False))

    def test_the_open_file_is_marked(self):
        first, on, third = self.look(True, 1280)
        self.assertEqual(first['fill'], third['fill'])
        self.assertNotEqual(on['fill'], first['fill'])
        self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'forced-colors', 'value': 'active'}])
        self.addCleanup(self.browser.send, 'Emulation.setEmulatedMedia', features=[])
        self.look(True, 1280)
        self.assertEqual(self.browser.run("return [...document.querySelectorAll('.folder li>*')].map(e => getComputedStyle(e).outlineStyle)"), ['none', 'solid', 'none'], 'with high contrast nobody sees which one is open')

    def test_the_open_file_keeps_its_mark_under_the_pointer(self):
        fill = "return getComputedStyle(document.querySelector('.folder [aria-current]')).backgroundColor"
        self.look(False, 1280)
        was = self.browser.run(fill)
        self.browser.pointer(*self.browser.run("const r = document.querySelector('.folder [aria-current]').getBoundingClientRect(); return [r.x + 40, r.y + 10]"))
        self.assertTrue(self.browser.run("return document.querySelector('.folder [aria-current]').matches(':hover')"))
        self.assertEqual(self.browser.run(fill), was)

    def test_a_long_time_stays_in_the_sheet(self):
        for time_ in ('2025-12-28 16:02', 'a few seconds ago'):
            for width in (1280, 821):
                with self.subTest(time=time_, width=width):
                    self.browser.open(self.product('times', '<ul class="folder">%s</ul>' % self.ROWS.replace('2 h ago', time_)), width)
                    self.assertEqual(self.browser.run(SEEN + "return bad(document.querySelector('.folder'))"), [])
                    sizes = self.browser.run(SEEN + "return [...document.querySelectorAll('.folder :is(a,.no)>small')].map(e => box(e).right)")
                    self.assertEqual(len(set(sizes)), 1, 'the sizes do not stand below each other any more')

    def test_a_locked_file_is_no_link(self):
        self.browser.open(self.PAGE, 1280)
        locked = self.browser.run("return [...document.querySelectorAll('#files .folder .no')].map(e => [e.localName, !!e.closest('a'), e.tabIndex])")
        self.assertTrue(locked)
        for name, link, tab in locked:
            self.assertEqual((name in ('a', 'button'), link, tab), (False, False, -1))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class WhatIsReadOnly(OnThePage):
    """Document, steps, notice, and files that go along."""
    LOUD = {'document': {}, 'steps': {'[data-step=asks]': 'you'}, 'notice': {'[data-by=error]': 'error'}, 'along': {}, 'files': {}, 'code': {}, 'finds': {}, 'terminal': {}}

    def test_orange_and_red_have_their_one_meaning(self):
        """Orange only at the step that asks the person, red only at an error, and there they are."""
        self.browser.open(self.PAGE, 1280)
        for id, may in self.LOUD.items():
            for form, was in self.browser.run(SEEN + """return inEveryForm(() => [...document.querySelectorAll(`#${given[0]} .shown *`)].flatMap(e => {
                    const own = loud(e).filter(x => x.startsWith(`${e.className || e.localName}:`)); return own.length ? [[given[1].find(s => e.closest(s)) || e.outerHTML.slice(0, 80), own[0].replace(/.*is --(you|error).*/, '$1')]] : []; }))""", id, list(may)).items():
                with self.subTest(topic=id, form=form):
                    self.assertEqual({tuple(w) for w in was}, set(may.items()))

    def test_steps_and_files_show_what_they_are(self):
        """A dropped step is crossed out and the one at work strong. A long name of a file ends after two lines, and a picture fills its place."""
        self.browser.open(self.PAGE, 1280)
        line, now, later = self.browser.run("const s = k => getComputedStyle(document.querySelector(`#steps .shown .steps .steps [data-step=${k}]>span`)); return [s('dropped').textDecorationLine, +s('now').fontWeight, +s('later').fontWeight]")
        self.assertEqual(line, 'line-through')
        self.assertGreater(now, later)
        high, fit, around = self.browser.run("""const n = document.querySelector('#along .name'); n.textContent = 'rules'.repeat(40); return [n.getBoundingClientRect().height / parseFloat(getComputedStyle(n).lineHeight), getComputedStyle(document.querySelector('#along img')).objectFit,
            parseFloat(getComputedStyle(document.querySelector('.along .button'), '::before').top)]""")
        self.assertEqual((round(high), fit, around), (2, 'cover', -9))
        self.assertEqual(self.browser.run("return getComputedStyle(document.querySelector('#along .drop')).borderTopStyle"), 'dashed')

    def test_what_is_wide_slides_in_its_own_frame(self):
        """A table with many columns, long code and a long address do not make the text wider, and their end can be reached."""
        row = ''.join('<td>a-long-cell-%d</td>' % n for n in range(14))
        page = self.product('document', '<div class="document"><p>%s</p><p><code>%s</code></p><div class="sheet table"><table><tbody><tr>%s</tr></tbody></table></div><pre><code>%s</code></pre></div>' % ('x' * 300, 'y' * 300, row, 'z' * 300))
        for width in (1280, 390):
            with self.subTest(width=width):
                self.browser.open(page, width)
                was = self.browser.run("""const d = document.querySelector('.document'), r = d.getBoundingClientRect(); return {page: document.documentElement.scrollWidth, wide: r.width,
                    text: [...d.querySelectorAll('p')].map(p => p.scrollWidth - p.clientWidth), frames: [...d.querySelectorAll('.table,pre')].map(e => { e.scrollLeft = 99999; const i = e.querySelector('td:last-child,code');
                      return {out: e.getBoundingClientRect().right - r.right, slid: e.scrollLeft, end: i.getBoundingClientRect().right - e.getBoundingClientRect().right}; })}""")
                self.assertLessEqual(was['page'], width)
                self.assertLessEqual(was['wide'], 700)
                self.assertEqual(was['text'], [0, 0])
                self.assertEqual(len(was['frames']), 2)
                for frame in was['frames']:
                    self.assertLessEqual(frame['out'], .5)
                    self.assertGreater(frame['slid'], 0)
                    self.assertLessEqual(frame['end'], .5, 'its end cannot be reached')

    def test_paragraphs_inside_a_part_have_a_gap(self):
        """A quote, an item of a list and a part that opens can hold several paragraphs, as Markdown gives them. The first one stands at the top."""
        held = '<p>a</p><p>b</p><pre><code>c</code></pre><p>d</p>'
        self.browser.open(self.product('inside', '<div class="document"><p>x</p><blockquote>%s</blockquote><ul><li>%s</li><li>e<ul><li>f</li></ul></li></ul><details open><summary>S</summary>%s</details></div>' % ((held,) * 3)), 1280)
        for find in ('blockquote', '.document>ul>li', 'details'):
            with self.subTest(part=find):
                gaps = self.browser.run("const p = document.querySelector(given[0]), r = [...p.children].map(e => e.getBoundingClientRect()); return [Math.round(r[0].top - p.getBoundingClientRect().top), ...r.slice(1).map((x, n) => Math.round(x.top - r[n].bottom))]", find)
                self.assertEqual(gaps, [0] + [12] * (len(gaps) - 1))

    def test_small_headings_and_a_line_across(self):
        """Level 4, 5 and 6 are as large as the text and strong, and stand closer to what they are about. A line is as pale as every other line."""
        self.browser.open(self.product('small', '<div class="document">%s<hr><p>z</p></div>' % ''.join('<p>a</p><h%d>H</h%d><p>b</p>' % (n, n) for n in (4, 5, 6))), 1280)
        for form, was in self.browser.run(SEEN + """return inEveryForm(() => { const S = getComputedStyle, r = e => e.getBoundingClientRect(), text = S(document.querySelector('p')), line = document.querySelector('hr');
                return {heads: [...document.querySelectorAll('h4,h5,h6')].map(h => ({same: S(h).fontSize === text.fontSize && S(h).color === text.color, weight: +S(h).fontWeight, above: r(h).top - r(h.previousElementSibling).bottom, below: r(h.nextElementSibling).top - r(h).bottom})),
                  line: [r(line).height, paint(S(line).borderTopColor) === named('line'), r(line).top - r(line.previousElementSibling).bottom, r(line.nextElementSibling).top - r(line).bottom]}; })""").items():
            with self.subTest(form=form):
                self.assertEqual(was['heads'], [{'same': True, 'weight': 600, 'above': 16, 'below': 8}] * 3)
                self.assertEqual(was['line'], [1, True, 12, 12])

    def test_a_text_in_sections_has_the_same_gaps(self):
        """A product may cut a long text into sections, so that it stays quick. Nobody sees where it was cut."""
        text = ['<h1>T</h1>', '<p>a</p>', '<p>b</p>', '<h2>H</h2>', '<p>c</p>', '<ul><li>x</li></ul>', '<h3>K</h3>', '<p>d</p>', '<pre><code>e</code></pre>', '<p>f</p>']
        def gaps(cut, style):
            parts = [''.join(text[i:i + cut]) for i in range(0, len(text), cut)]
            body = parts[0] if cut >= len(text) else ''.join('<section%s>%s</section>' % (style, p) for p in parts)
            self.browser.open(self.product('sections', '<div class="document">%s</div>' % body), 1280)
            return self.browser.run("const r = [...document.querySelectorAll('.document>:not(section),.document>section>*')].map(e => e.getBoundingClientRect()), top = document.querySelector('.document').getBoundingClientRect().top; return r.map((x, n) => Math.round(x.top - (n ? r[n - 1].bottom : top)))")
        whole = gaps(99, '')
        self.assertEqual(whole[:4], [0, 8, 12, 28])
        for cut in (3, 5):
            for style in ('', ' style="content-visibility:auto"'):
                with self.subTest(blocks=cut, style=style):
                    self.assertEqual(gaps(cut, style), whole)

    def test_a_long_name_leaves_the_kind_in_sight(self):
        page = self.product('along', '<div class="composer"><ul class="along">%s</ul><textarea></textarea></div>' % ('<li><span class="name">%s.pdf</span><small>PDF · 240 KB</small><button class="button" aria-label="Take it away">x</button></li>' % ('rules' * 40) * 6))
        self.browser.open(page, 390)
        for name, kind, file, button in self.browser.run("return [...document.querySelectorAll('.along li')].map(e => [e.querySelector('.name'), e.querySelector('small'), e, e.querySelector('.button')].map(x => { const r = x.getBoundingClientRect(); return [r.top, r.bottom, r.right]; }))"):
            self.assertLessEqual(name[1], kind[0] + .5)
            self.assertLessEqual(kind[1], file[1])
            self.assertLessEqual(button[2], 390)


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TwoVersions(OnThePage):
    """Beside each other on a computer, and on a phone one at a time with a switch above them."""
    LOOK = SEEN + """
        const pair = [...document.querySelectorAll(given[0])][given[1] || 0], either = pair.previousElementSibling;
        if (!either?.matches('.either')) throw 'no switch stands above the two versions';
        return {sheets: [...pair.querySelectorAll(':scope>.sheet.framed')].map(e => ({head: (e.querySelector('header .select>b') || e.querySelector('header')).textContent.trim(), there: there(e), ...box(e)})), pair: box(pair),
          either: {there: there(either), ...box(either)}, picks: [...either.querySelectorAll('[role=radio]')].map(e => ({says: e.textContent.trim(), on: e.getAttribute('aria-checked') === 'true', ...box(e)})),
          bad: [...bad(pair), ...(there(either) ? bad(either) : [])]};"""
    ON_PAGE = '#versions .shown .pair'

    def look(self, where=ON_PAGE):
        return self.browser.run(self.LOOK, where)

    def one(self, was):
        """On a phone: exactly one version, and it is the one that the switch says. Gives back its words."""
        shown = [s for s in was['sheets'] if s['there']]
        self.assertEqual(len(shown), 1, 'so many versions are shown on a phone')
        self.assertTrue(was['either']['there'], 'the switch cannot be seen')
        self.assertLessEqual(was['either']['bottom'], shown[0]['top'], 'the switch does not stand above the version')
        on = [p['says'] for p in was['picks'] if p['on']]
        self.assertEqual(len(on), 1, 'so many are picked')
        self.assertEqual(on[0], shown[0]['head'], 'the switch says another version than the one that is shown')
        return on[0]

    def both(self, was):
        """On a computer: both, beside each other and equally wide, and nothing to switch."""
        one, two = was['sheets']
        self.assertTrue(one['there'] and two['there'], 'one of the versions is hidden')
        self.assertAlmostEqual(one['top'], two['top'], delta=1, msg='they do not begin at the same height')
        self.assertLess(one['right'], two['left'], 'they do not stand beside each other')
        self.assertAlmostEqual(one['right'] - one['left'], two['right'] - two['left'], delta=1)
        self.assertFalse(was['either']['there'], 'there is a switch, and nothing to switch')

    def press(self, n, finger=False):
        x, y = self.browser.run("""const e = document.querySelectorAll('#versions .shown .either [role=radio]')[given[0]]; e.scrollIntoView({block: 'center', behavior: 'instant'});
            const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]""", n)
        if finger:
            self.browser.finger('touchStart', x, y)
            self.browser.finger('touchEnd')
            time.sleep(.6)
        else:
            self.browser.press(x, y)

    def test_a_computer_shows_both(self):
        self.browser.open(self.PAGE, 1280)
        self.both(self.look())

    def test_a_phone_shows_one(self):
        self.browser.open(self.PAGE, 390)
        self.one(self.look())

    def test_the_switch_shows_the_other_one(self):
        """With the pointer and with a finger: each of the two, there and back. A second press on the same one changes nothing."""
        for finger in (False, True):
            with self.subTest(finger=finger):
                self.browser.open(self.PAGE, 390, finger)
                picks = [p['says'] for p in self.look()['picks']]
                self.assertEqual(len(set(picks)), 2)
                for n in (0, 0, 1, 1, 0):
                    self.press(n, finger)
                    self.assertEqual(self.one(self.look()), picks[n])

    def test_the_keys_switch_too(self):
        self.browser.open(self.PAGE, 390)
        picks = [p['says'] for p in self.look()['picks']]
        self.press(0)
        for key, n in (('ArrowRight', 1), ('ArrowLeft', 0)):
            self.browser.key(key)
            self.assertEqual(self.one(self.look()), picks[n], key)

    def test_the_switch_stays_in_sight(self):
        """On a phone the page scrolls below it, and somebody switches at the place where they are. On a computer nothing stays."""
        self.browser.open(self.PAGE, 1280)
        html = self.browser.run("const p = document.querySelector('#versions .shown .pair'); return p.previousElementSibling.outerHTML + p.outerHTML")
        script = ("<script>for (const s of document.querySelectorAll('.pair>section')) s.insertAdjacentHTML('beforeend', '<div class=\"long\" style=\"height:3000px;background:linear-gradient(red,blue)\"></div>');"
                  "document.querySelector('.either').onclick = e => { const L = [...e.currentTarget.children], n = L.indexOf(e.target.closest('button')); [...document.querySelector('.pair').children].forEach((x, k) => x.toggleAttribute('data-off', k !== n)); }</script>")
        for name, style in (('plain', ''), ('grid', 'display:grid;gap:12px')):
            with self.subTest(around=name):
                page = self.product('long', '<div class="around" style="padding:16px;%s"><h1>A mock</h1>%s</div>%s' % (style, html, script))
                self.browser.open(page, 390)
                look = """const e = document.querySelector('.either'), r = e.getBoundingClientRect(), b = [...e.children].map(x => { const q = x.getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2, !!document.elementFromPoint(q.x + q.width / 2, q.y + q.height / 2)?.closest('.either')]; });
                    return {top: r.top, high: r.height, buttons: b, at: scrollY, shown: [...document.querySelectorAll('.pair>section')].map(x => !x.hasAttribute('data-off')), ground: getComputedStyle(e).backgroundColor, wide: document.documentElement.scrollWidth}"""
                self.browser.run("scrollTo({top: 1500, behavior: 'instant'})")
                was = self.browser.run(look)
                self.assertTrue(0 <= was['top'] < 24, 'the switch has scrolled away')
                self.assertLess(was['high'], 60)
                self.assertLessEqual(was['wide'], 390)
                self.assertTrue(all(b[2] for b in was['buttons']), 'something lies over it')
                self.assertNotIn(was['ground'], ('rgba(0, 0, 0, 0)', 'transparent'), 'what scrolls below it shines through')
                self.browser.press(*was['buttons'][0][:2])
                now = self.browser.run(look)
                self.assertEqual((now['shown'], now['at']), ([True, False], 1500), 'it does not switch at the same place')
                self.browser.open(page, 1280)
                self.assertFalse(self.browser.run(SEEN + "return there(document.querySelector('.either'))"))

    def test_the_list_shows_the_version_that_was_picked(self):
        self.browser.open(self.PAGE, 1280)
        was = self.browser.run("""const s = document.querySelector('#versions .shown .select'), l = s.querySelector('select'); l.selectedIndex = 2; l.dispatchEvent(new Event('change', {bubbles: true})); return [s.querySelector('b').textContent, l.value]""")
        self.assertEqual(was[0], was[1])

    def test_the_switch_has_the_name_of_what_it_shows(self):
        """On a phone, also after another version was picked in the one that is open."""
        names = """const p = document.querySelector('#versions .shown .pair'), x = [...p.children].find(e => e.offsetWidth), s = x.querySelector('select'); if (given[0]) { s.selectedIndex = 2; s.dispatchEvent(new Event('change', {bubbles: true})); }
            return [x.querySelector('header b').textContent.trim(), p.previousElementSibling.querySelector('[aria-checked=true]').textContent.trim()]"""
        self.browser.open(self.PAGE, 390)
        for pick in (False, True):
            shown, switch = self.browser.run(names, pick)
            self.assertEqual(shown, switch)
        self.assertEqual(shown, 'Revision 2')

    def test_the_pick_does_not_matter_on_a_computer(self):
        """Somebody who turns the tablet sees both, and then again the one that was picked."""
        self.browser.open(self.PAGE, 390)
        self.press(0)
        picked = self.one(self.look())
        for width in (1280, 390):
            self.browser.send('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=False)
            if width == 1280:
                self.both(self.look())
        self.assertEqual(self.one(self.look()), picked)

    def test_it_needs_loom_css_alone(self):
        """The HTML of the example, copied into a product. "data-off" stands on the one that a phone hides."""
        self.browser.open(self.PAGE, 1280)
        copied = self.browser.run("const p = document.querySelector('#versions .shown .pair'); return p.previousElementSibling.outerHTML + p.outerHTML")
        self.assertEqual(copied.count('data-off'), 1)
        address = self.product('versions', copied)
        for width, holds in ((1280, self.both), (390, self.one)):
            with self.subTest(width=width):
                self.browser.open(address, width)
                was = self.look('.pair')
                holds(was)
                self.assertEqual(was['bad'], [])

    def test_everything_has_its_place(self):
        """Guard, on the page: nothing sticks out, and nothing is cut. On a phone for each of the two."""
        for width, picks in ((1280, (None,)), (390, (0, 1))):
            for n in picks:
                with self.subTest(width=width, version=n):
                    self.browser.open(self.PAGE, width)
                    if n is not None:
                        self.press(n)
                    self.assertEqual(self.look()['bad'], [])

    def test_nothing_is_orange_or_red(self):
        """Guard."""
        self.browser.open(self.PAGE, 1280)
        for form, was in self.browser.run(SEEN + "return inEveryForm(() => [...document.querySelectorAll('#versions .shown :is(.either,.pair)')].flatMap(loud))").items():
            with self.subTest(form=form):
                self.assertEqual(was, [])

    def test_the_topic_says_how(self):
        self.says_how('versions', 'Two versions', ('class="either"', 'class="pair"', 'class="sheet framed"', 'data-off', 'role="radiogroup"', 'aria-checked'))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheFigures(OnThePage):
    """Processor, memory and disk: at the foot of the side, and on a phone in the row at the top. The HTML of the examples
    on the page is put into the side of a product, once for each state, and is the same for every width."""
    STATES = ('room', 'tight', 'none')
    BODY = ('<div class="shell"><nav class="side" aria-label="Towpath"><a class="logo" href="#"><i>T</i><span><b>Towpath</b><small>towpath-vm</small></span></a>'
            '<a class="entry" href="#"><span>Inbox</span><span class="count">2</span></a><div class="pages">%s</div>%s'
            '<div class="pop you"><button class="entry" aria-label="You"><i class="av">Y</i><span>You</span></button></div></nav>'
            '<div class="main"><div class="head"><h1>Work</h1><span>6 threads</span></div></div><nav class="bar" aria-label="Pages"><a class="place" href="#">Work</a></nav></div>')
    LOOK = SEEN + """
        const side = document.querySelector('.side'), f = side.querySelector('.figures');
        return {side: box(side), figures: {there: there(f), ...box(f)}, logo: box(side.querySelector('.logo i')), you: box(side.querySelector('.you')), av: box(side.querySelector('.av')),
          pages: box(side.querySelector('.pages')), words: words(side), said: words(f), bad: bad(side), window: innerHeight,
          meters: [...f.querySelectorAll('.meter')].filter(there).map(e => { const i = e.querySelector('i').getBoundingClientRect(), r = box(e); return {...r, used: i.width / (r.right - r.left) * 100}; })};"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.browser.open(cls.PAGE, 1280)
        cls.found = cls.browser.run("return [...document.querySelectorAll('#figures .shown .side .figures')].map(e => ({html: e.outerHTML, full: e.hasAttribute('data-full'), measured: /\\d%/.test(e.textContent)}))")

    def example(self, state):
        """The HTML of a state, from the page. "data-full" says that its word matters."""
        want = {'room': (False, True), 'tight': (True, True), 'none': (True, False)}[state]
        got = [f['html'] for f in self.found if (f['full'], f['measured']) == want]
        self.assertTrue(got, 'the page does not show this state: ' + state)
        return got[0]

    def open(self, state, width, html=None, height=900):
        pages = ''.join('<a class="entry" href="#">%s</a>' % n for n in ('Work', 'Artifacts', 'VM', 'Files', 'Editor'))
        self.browser.open(self.product(state, self.BODY % (pages, html or self.example(state))), width, height=height)
        return self.browser.run(self.LOOK)

    def each(self, *widths):
        for state in self.STATES:
            for width in widths:
                yield state, width, self.subTest(state=state, width=width)

    def holds(self, was):
        """Nothing sticks out of the side or is cut, no words lie over others, and each stands in one line."""
        self.assertTrue(was['figures']['there'], 'the figures cannot be seen')
        self.assertEqual(was['bad'], [])
        for i, a in enumerate(was['words']):
            self.assertEqual(a['lines'], 1, '"%s" is broken into lines' % a['text'])
            for b in was['words'][i + 1:]:
                over = min(a['right'], b['right']) - max(a['left'], b['left']) > .5 and min(a['bottom'], b['bottom']) - max(a['top'], b['top']) > 1
                self.assertFalse(over, '"%s" lies over "%s"' % (a['text'], b['text']))

    @staticmethod
    def middle(one):
        return (one['top'] + one['bottom']) / 2

    def lines(self, said):
        """The words as they stand: a list for each line, from the left."""
        out = []
        for w in sorted(said, key=self.middle):
            if out and self.middle(w) - self.middle(out[-1][0]) < 6:
                out[-1].append(w)
            else:
                out.append([w])
        return [sorted(line, key=lambda w: w['left']) for line in out]

    # On a computer

    def test_the_side_says_them_in_full(self):
        """First how the VM is, then a line for each: its name, a bar as long as its number says, and the number."""
        for state, width, on in self.each(1280, 821):
            with on:
                was = self.open(state, width)
                lines = self.lines(was['said'])
                word = {'room': 'Has room', 'tight': '(Tight|Busy)', 'none': 'Not measured'}[state]
                self.assertRegex(' '.join(w['text'] for w in lines[0]), r'^\w+ %s$' % word)
                if state == 'none':
                    self.assertEqual((len(lines), was['meters']), (1, []), 'there are figures, and nothing was measured')
                    continue
                self.assertEqual([line[0]['text'] for line in lines[1:]], ['Processor', 'Memory', 'Disk'])
                self.assertEqual(len(was['meters']), 3)
                for line, meter in zip(lines[1:], was['meters'], strict=True):
                    self.assertEqual(len(line), 2, 'not only a name and a number: %s' % [w['text'] for w in line])
                    name, number = line
                    self.assertRegex(number['text'], r'^\d+%$')
                    self.assertAlmostEqual(self.middle(meter), self.middle(name), delta=3, msg='the bar does not stand in the line of its name')
                    self.assertTrue(name['right'] < meter['left'] < meter['right'] < number['left'], 'the bar does not stand between the name and the number')
                    self.assertAlmostEqual(meter['used'], int(number['text'][:-1]), delta=1.5)
                    self.assertAlmostEqual(meter['bottom'] - meter['top'], 6, delta=.1, msg='the bars in the side are 6 px high')

    def test_they_stand_at_the_foot_of_the_side(self):
        for state, width, on in self.each(1280):
            with on:
                was = self.open(state, width)
                self.assertLess(was['pages']['bottom'], was['figures']['top'], 'they stand below the pages')
                self.assertLessEqual(was['figures']['bottom'], was['you']['top'], '"You" stands below them')
                self.assertLess(was['you']['top'] - was['figures']['bottom'], 24, 'there is a hole between them and "You"')
                self.assertLess(was['side']['bottom'] - was['you']['bottom'], 24, '"You" is no longer at the foot')

    PROJECT = '<div class="pop"><button class="entry" aria-expanded="false"><span class="cut">Laundry booking</span><svg width="16" height="16"></svg></button></div>'

    def test_a_project_keeps_its_name_on_a_phone(self):
        """Beside a Project the numbers are left out there, and only the word stands in the row, when it matters. The side of a computer has both in full."""
        body = self.BODY.replace('<div class="pages">', self.PROJECT + '<div class="pages">')
        for state, width, on in self.each(1280, 390, 360):
            with on:
                self.browser.open(self.product('project', body % ('', self.example(state))), width)
                was = self.browser.run(self.LOOK)
                name, tab, right = self.browser.run("const n = document.querySelector('.side .cut'), f = document.querySelector('.figures'), y = document.querySelector('.you').getBoundingClientRect(); f.focus(); return [n.scrollWidth <= n.clientWidth, document.activeElement === f, document.querySelector('.side').getBoundingClientRect().right - y.right]")
                self.assertTrue(name, 'the name of the Project is cut')
                self.assertEqual(was['bad'], [])
                if width == 1280:
                    self.assertEqual(len(was['meters']), 0 if state == 'none' else 3)
                    continue
                says = ' '.join(w['text'] for w in sorted(was['said'], key=lambda w: w['left']))
                self.assertRegex(says, {'room': r'^$', 'tight': r'^(Tight|Busy)$', 'none': r'^Not measured$'}[state])
                self.assertEqual(tab, state != 'room', 'the keyboard goes to something that nobody sees' if state == 'room' else 'the keyboard does not reach it')
                self.assertLess(right, 24, '"You" does not stand at the right')
                self.assertLessEqual(max((w['right'] for w in was['said']), default=0), was['av']['left'])

    def test_a_low_window_keeps_them_in_sight(self):
        """Guard. Only the pages scroll, as before."""
        for state in self.STATES:
            with self.subTest(state=state):
                was = self.open(state, 1280, height=400)
                for name in ('figures', 'you'):
                    self.assertGreaterEqual(was[name]['top'], 0)
                    self.assertLessEqual(was[name]['bottom'], was['window'], '%s is out of sight' % name)
                self.assertLessEqual(was['pages']['bottom'], was['figures']['top'] + .5)

    # On a phone

    def test_a_phone_says_them_briefly(self):
        """In the row at the top: short names and numbers, no bars, and the word only when it matters."""
        for state, width, on in self.each(820, 390, 360):
            with on:
                was = self.open(state, width)
                says = ' '.join(w['text'] for w in sorted(was['said'], key=lambda w: w['left']))
                self.assertRegex(says, {'room': r'^CPU \d+% Mem \d+% Disk \d+%$', 'tight': r'^CPU \d+% Mem \d+% Disk \d+% (Tight|Busy)$', 'none': r'^Not measured$'}[state])
                self.assertEqual(was['meters'], [], 'a bar has no room there')
                self.assertGreater(was['figures']['left'], was['logo']['right'], 'they do not stand behind the sign')
                self.assertLess(was['figures']['right'], was['av']['left'], 'they do not stand before "You"')
                for w in was['said']:
                    self.assertAlmostEqual(self.middle(w), self.middle(was['logo']), delta=3, msg='"%s" does not stand in the row' % w['text'])

    # At every width

    def test_everything_has_its_place(self):
        """Guard."""
        for state, width, on in self.each(1280, 390, 360):
            with on:
                was = self.open(state, width)
                self.holds(was)

    def test_the_longest_numbers_have_their_place(self):
        """Guard. Everything is full."""
        html = re.sub(r'(?<=>)\d+%(?=<)', '100%', self.example('tight'))
        self.assertGreaterEqual(html.count('100%'), 3)
        for width in (1280, 390, 360):
            with self.subTest(width=width):
                self.holds(self.open('full', width, html))

    def test_the_word_is_strong_when_it_matters(self):
        """The side and the row of a phone. With room it is as quiet as the names."""
        for state, width, on in self.each(1280, 390):
            with on:
                was = self.open(state, width)
                word = [w for w in was['said'] if re.fullmatch('Has room|Tight|Busy|Not measured', w['text'])]
                if state == 'room':
                    self.assertLess(max([w['weight'] for w in word], default=400), 600)
                else:
                    self.assertEqual(len(word), 1)
                    self.assertGreaterEqual(word[0]['weight'], 600)

    def test_their_colours_in_every_form(self):
        """Every word can be read on the side, and every bar can be seen. Nothing is orange or red, also when the VM is full, and the bars look as they do with room."""
        look = SEEN + """return inEveryForm(() => { const f = document.querySelector('.figures'), S = getComputedStyle, side = S(document.querySelector('.side')).backgroundColor, own = S(f).backgroundColor;
            return {ground: paint(side, own), loud: loud(f), texts: [...f.querySelectorAll('*')].filter(e => there(e) && [...e.childNodes].some(c => c.nodeType === 3 && c.data.trim())).map(e => [e.textContent, paint(side, own, S(e).color)]),
              bars: [...f.querySelectorAll('.meter')].filter(there).map(e => [paint(side, own, S(e).backgroundColor, S(e.firstElementChild).backgroundColor), paint(side, own, S(e).backgroundColor)])}; })"""
        bars = {}
        for state, width, on in self.each(1280, 390):
            with on:
                self.open(state, width)
                looks = self.browser.run(look)
                self.assertEqual(len(looks), len(FORMS))
                for form, was in looks.items():
                    with self.subTest(state=state, width=width, form=form):
                        self.assertEqual(was['loud'], [])
                        self.assertTrue(was['texts'], 'it says nothing')
                        for text, colour in was['texts']:
                            self.assertGreaterEqual(design_system.contrast(colour, was['ground']), 4.5, text)
                        for used, rest in was['bars']:
                            self.assertGreaterEqual(design_system.contrast(used, was['ground']), 2.5, 'what is used is hard to see')
                            self.assertNotEqual(used, rest, 'what is used cannot be told from what is left')
                            self.assertEqual(bars.setdefault(form, (used, rest)), (used, rest), 'the bars change their colour')

    def test_the_bars_are_seen_with_high_contrast(self):
        """Guard. The setting of a computer that takes the colours away. The bars of the side have colours of their own, which must not stay there."""
        address = self.product('tight', self.BODY % ('', self.example('tight')))
        self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'forced-colors', 'value': 'active'}])
        self.addCleanup(self.browser.send, 'Emulation.setEmulatedMedia', features=[])
        self.browser.open(address, 1280)
        self.assertTrue(self.browser.run('return matchMedia("(forced-colors: active)").matches'))
        for form, bars in self.browser.run(SEEN + """return inEveryForm(() => { const e = document.body.appendChild(document.createElement('u')); e.style.cssText = 'forced-color-adjust:none;background:Canvas';
                const ground = getComputedStyle(e).backgroundColor; e.remove(); return [...document.querySelectorAll('.figures .meter')].filter(there).map(m => [paint(ground), paint(ground, getComputedStyle(m.firstElementChild).backgroundColor)]); })""").items():
            with self.subTest(form=form):
                self.assertEqual(len(bars), 3)
                for ground, used in bars:
                    self.assertGreaterEqual(design_system.contrast(ground, used), 2.5, 'what is used cannot be seen')

    # The page of the Design System

    def test_the_page_shows_each_state(self):
        """Guard. With room, tight, and not measured. Nothing sticks out of the side there either."""
        for state in self.STATES:
            self.example(state)
        for width in (1280, 390):
            self.browser.open(self.PAGE, width)
            for n, was in enumerate(self.browser.run(SEEN + "return [...document.querySelectorAll('#figures .shown .side')].map(e => ({there: there(e.querySelector('.figures')), bad: bad(e)}))")):
                with self.subTest(width=width, example=n):
                    self.assertTrue(was['there'])
                    self.assertEqual(was['bad'], [])

    def test_the_topic_says_how(self):
        self.says_how('figures', 'Figures', ('class="side"', 'class="figures"', 'class="says-it"', 'class="full"', 'class="brief"', 'class="meter"', 'data-full'))

    def test_the_text_on_the_meter_stays_true(self):
        """It says that a bar is 8 px high. In the side it is 6."""
        self.browser.open(self.PAGE, 1280)
        self.assertRegex(self.browser.run("return document.querySelector('#meter [data-ui=part-looks]').textContent"), r'\b6 px\b')


class TheEdgeOfTheButtonInTheCheck(OnACopy):
    """The strong button in the side is seen by its edge. The check holds the colour of it against the side."""
    RULE = r'(?m)^[^{}\n]*\.side ?>? ?\.button\.strong(?![.:\w])[^{}\n]*\{[^{}]*?var\(--([\w-]+)\)[^{}]*\}'

    def edge(self):
        found = re.search(self.RULE, self.css)
        self.assertIsNotNone(found, 'loom.css gives the strong button in the side no edge')
        return found

    def test_an_edge_that_is_hard_to_see(self):
        """In every form, and in three of the light ones only: there the fill itself has too little against the side."""
        start, end = self.edge().span(1)
        for name in ('side', 'act'):
            with self.subTest(colour=name):
                self.stops(self.css[:start] + name + self.css[end:], r'button|edge|--side')

    def test_an_edge_that_is_gone(self):
        found = self.edge()
        self.stops(self.css[:found.start()] + self.css[found.end():], r'button|edge')


class TheFieldThatSearchesInTheCheck(TheGraphInTheCheck):
    """The same as for the graph: what was typed, and the kind, can be read also on the line that is picked."""
    SECTION, UNKNOWN = 'field that searches', '.finds .since'


class TheTerminalInTheCheck(OnACopy):
    def test_a_rule_that_the_list_does_not_hold(self):
        mark = '/* ---------- terminal ---------- */\n'
        self.assertIn(mark, self.css)
        self.stops(self.css.replace(mark, mark + '.terminal .since{color:var(--ink)}\n'), r'\.terminal \.since')


class SecondUse(OnThePage):
    """What the parts of today do for Towpath. The examples of Loom stay beside them."""

    def says(self, topic):
        return self.browser.run("return document.getElementById(given[0]).querySelector('.texts').textContent.replace(/\\s+/g, ' ')", topic)

    def copied(self, find):
        """The HTML of an example on the page, for a product that loads loom.css alone."""
        self.browser.open(self.PAGE, 1280)
        got = self.browser.run("return document.querySelector(given[0])?.outerHTML", find)
        self.assertTrue(got, 'the page has no such example: ' + find)
        return got

    def middle(self, find, n=0):
        """Brings something into the middle of the window, and says where its middle is."""
        return self.browser.run("""const e = document.querySelectorAll(given[0])[given[1]]; e.scrollIntoView({block: 'center', behavior: 'instant'});
            const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]""", find, n)

    def press_on(self, find, n=0):
        self.browser.press(*self.middle(find, n))

    def pixels(self, x, y, width, height):
        """The colours of a piece of the window, a list for each row."""
        return self.browser.run("""const i = new Image(); i.src = 'data:image/png;base64,' + given[0]; return i.decode().then(() => {
            const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0);
            const d = g.getImageData(0, 0, c.width, c.height).data; return Array.from({length: c.height}, (_, y) => Array.from({length: c.width}, (_, x) =>
              '#' + [0, 1, 2].map(k => d[(y * c.width + x) * 4 + k].toString(16).padStart(2, '0')).join(''))); })""", base64.b64encode(self.browser.picture(x, y, width, height)).decode())


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheSide(SecondUse):
    """A strong button at the top, and the pages of Towpath."""
    SIDE = '#side .shown .side:has(>.button.strong)'

    def open_side(self, width):
        page = self.product('side', '<div class="shell">%s<div class="main"></div></div>' % self.copied(self.SIDE))
        self.browser.open(page, width)

    def test_its_button_has_a_thin_edge(self):
        """Seen from above: the side, one or two pixels with at least 2.5 to 1 against it, then the fill of every strong button."""
        self.open_side(1280)
        x, y, w = self.browser.run("const r = document.querySelector('.side>.button.strong').getBoundingClientRect(); return [r.x, r.y, r.width]")
        for theme, mode in FORMS:
            with self.subTest(form=(theme, mode)):
                side, act = self.browser.run(SEEN + "const R = document.documentElement; R.dataset.theme = given[0]; R.dataset.mode = given[1]; return [named('side'), named('act')]", theme, mode)
                column = [row[0] for row in self.pixels(round(x + w / 2), round(y) - 5, 1, 14)]
                self.assertEqual((column[0], column[-1]), (side, act))
                edge = [c for c in column if c not in (side, act)]
                self.assertIn(len(edge), (1, 2), 'there is no thin edge: %s' % column)
                self.assertGreaterEqual(max(design_system.contrast(c, side) for c in edge), 2.5)

    def test_its_button_stands_at_the_top(self):
        """Guard. Below the name of the product and above all pages, as wide as they are."""
        self.open_side(1280)
        was = self.browser.run(SEEN + "const s = document.querySelector('.side'); return ['.logo', '.button.strong', '.entry'].map(k => box(s.querySelector(k)))")
        logo, button, entry = was
        self.assertLessEqual(logo['bottom'], button['top'])
        self.assertLessEqual(button['bottom'], entry['top'])
        self.assertAlmostEqual(button['left'], entry['left'], delta=2)
        self.assertAlmostEqual(button['right'], entry['right'], delta=2)

    def test_its_button_is_not_in_the_row_of_a_phone(self):
        """There the product puts it into the head of a page, as the topic says."""
        for width, there in ((1280, True), (821, True), (820, False), (390, False)):
            with self.subTest(width=width):
                self.open_side(width)
                self.assertEqual(self.browser.run(SEEN + "return there(document.querySelector('.side>.button.strong'))"), there)

    def test_everything_has_its_place(self):
        """With the button, the pages and the figures: nothing sticks out, is cut, or lies over something else."""
        for width in (1280, 390, 360):
            with self.subTest(width=width):
                self.open_side(width)
                was = self.browser.run(SEEN + """const s = document.querySelector('.side'); return {bad: bad(s), words: words(s),
                    parts: [...s.children].filter(there).map(e => ({name: e.className, ...box(e)}))};""")
                self.assertEqual(was['bad'], [])
                self.assertEqual({w['text']: w['lines'] for w in was['words'] if w['lines'] != 1}, {})
                for i, a in enumerate(was['parts']):
                    for b in was['parts'][i + 1:]:
                        over = min(a['right'], b['right']) - max(a['left'], b['left']) > .5 and min(a['bottom'], b['bottom']) - max(a['top'], b['top']) > .5
                        self.assertFalse(over, '%s lies over %s' % (a['name'], b['name']))

    def test_the_page_shows_both_products(self):
        """Guard. The pages of Loom in their order, and those of Towpath with the figures at the foot."""
        self.browser.open(self.PAGE, 1280)
        was = self.browser.run("""return [...document.querySelectorAll('#side .shown .side')].map(s => ({button: !!s.querySelector(':scope>.button.strong'), figures: !!s.querySelector('.figures'),
            pages: [...s.querySelectorAll('.pages a')].map(a => a.textContent.trim())}))""")
        self.assertIn({'button': False, 'figures': False, 'pages': ['Home', 'Board', 'Table', 'Timeline', 'Charts', 'Editor', 'Settings']}, was)
        self.assertIn({'button': True, 'figures': True, 'pages': ['Work', 'Artifacts', 'VM', 'Files', 'Editor']}, was)

    def test_the_text_has_the_rule(self):
        """Word for word, as the person approved it."""
        self.browser.open(self.PAGE, 1280)
        self.assertIn('It is for the one thing that is started from every page.', self.says('side'))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheBar(SecondUse):
    """A product with five pages or fewer."""
    BAR = '#bar .shown .bar:not(:has(button))'

    def test_each_page_has_a_place(self):
        """Guard. Five places, no "More", all equally wide, and no word is cut."""
        page = self.product('bar', '<div class="shell"><div class="main"></div>%s</div>' % self.copied(self.BAR))
        for width in (390, 360):
            with self.subTest(width=width):
                self.browser.open(page, width)
                was = self.browser.run(SEEN + "const b = document.querySelector('.bar'); return {bad: bad(b), said: words(b).map(w => w.text), places: [...b.children].map(e => ({link: e.matches('a[href]'), ...box(e)}))}")
                self.assertEqual(was['bad'], [])
                self.assertNotIn('More', was['said'])
                self.assertEqual(len(was['places']), 5)
                self.assertTrue(all(p['link'] for p in was['places']))
                wide = [p['right'] - p['left'] for p in was['places']]
                self.assertAlmostEqual(min(wide), max(wide), delta=1)

    def test_the_bar_of_loom_is_still_shown(self):
        """Guard."""
        self.assertIn('More', self.copied('#bar .shown .bar:has(button)'))

    def test_the_text_has_the_rule(self):
        """Word for word, as the person approved it."""
        self.browser.open(self.PAGE, 1280)
        self.assertIn('A product with five pages or fewer gives each a place, and has no More. Such a bar may also stay inside a thread.', self.says('bar').replace('"', ''))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheCardThatOpensAPage(SecondUse):
    CARD = '#card .shown a.card'

    def setUp(self):
        self.browser.open(self.PAGE, 1280)

    def leads(self):
        """Gives the card of the example a place to lead to, and says what the page looks like."""
        self.assertTrue(self.browser.run("const a = document.querySelector(given[0]); if (!a?.hasAttribute('href')) return false; a.href = '#a-page'; return true", self.CARD), 'the page has no card that leads to a page')

    def now(self):
        return self.browser.run("const a = document.querySelector(given[0]); return {at: location.hash, open: [...document.querySelectorAll('.card[aria-expanded=true]')].map(e => e.textContent), says: a.getAttribute('aria-expanded')}", self.CARD)

    def test_a_press_leads_to_the_page(self):
        """With the pointer, and with Enter. No details open, and it does not say that it has some."""
        for way in ('pointer', 'Enter'):
            with self.subTest(way=way):
                self.browser.open(self.PAGE, 1280)
                self.leads()
                if way == 'pointer':
                    self.press_on(self.CARD)
                else:
                    self.browser.run('document.querySelector(given[0]).focus()', self.CARD)
                    self.browser.key('Enter')
                self.assertEqual(self.now(), {'at': '#a-page', 'open': [], 'says': None})

    def test_a_card_of_loom_still_opens_its_details(self):
        """Guard. A second press or Escape closes them, and the page stays."""
        find = '#some-cards .card'
        opened = lambda: self.browser.run("return document.querySelector(given[0]).getAttribute('aria-expanded')", find)
        self.press_on(find)
        self.assertEqual(opened(), 'true')
        self.press_on(find)
        self.assertEqual(opened(), 'false')
        self.browser.run('document.querySelector(given[0]).focus()', find)
        self.browser.key('Enter')
        self.assertEqual(opened(), 'true')
        self.browser.key('Escape')
        self.assertEqual(opened(), 'false')
        self.assertEqual(self.now()['at'], '')

    def test_it_never_says_that_it_is_shut(self):
        """Also when somebody opens and closes a card of Loom beside it."""
        self.press_on('#some-cards .card')
        self.assertIsNone(self.now()['says'])
        self.browser.key('Escape')
        self.assertIsNone(self.now()['says'])

    def test_a_title_with_code_in_it_stays_one_line_of_words(self):
        html = re.sub(r'<h3>[^<]*', '<h3>The rules in <code>docs/rules.md</code> are <b>not</b> read', self.copied(self.CARD))
        self.browser.open(self.product('parts', '<div class="cards wide">%s</div>' % html), 1280)
        was = self.browser.run(SEEN + "const c = document.querySelector('.card'); return {bad: bad(c), lines: new Set(words(c.querySelector('h3')).map(w => Math.round((w.top + w.bottom) / 2 / 6))).size, arrow: box(c.querySelector('h3 svg')), title: box(c.querySelector('h3')), card: box(c)}")
        self.assertEqual((was['bad'], was['lines']), ([], 1))
        self.assertLess(was['arrow']['bottom'], was['title']['top'] + 24)
        self.assertLess(was['card']['right'] - was['arrow']['right'], 24)

    def test_an_arrow_stands_beside_its_title(self):
        """The arrow of the collection, at the right. A card that opens its details has none."""
        was = self.browser.run("""return [...document.querySelectorAll('#card .shown .card')].map(c => ({leads: c.matches('a[href]'), arrow: c.querySelector('h3 svg')?.innerHTML || null}))""")
        self.assertTrue([c for c in was if c['leads']] and [c for c in was if not c['leads']], 'the page does not show both kinds of cards')
        for card in was:
            with self.subTest(leads=card['leads']):
                if card['leads']:
                    self.assertIsNotNone(card['arrow'], 'it has no arrow')
                    self.assertEqual(lines_of(card['arrow']), lines_of(design_system.shapes('arrow-right')))
                else:
                    self.assertIsNone(card['arrow'])

    def test_a_long_title_leaves_the_arrow_its_place(self):
        """In a narrow window too, also when the title is one long word."""
        html = self.copied(self.CARD)
        self.assertRegex(html, '<h3>.*<svg.*</h3>', 'the card has no arrow')
        for name, title in (('words', 'Tenants get a mail the evening before their hour, and can say in it that they do not come'), ('one word', 'remind' * 20)):
            page = self.product('card', '<div class="cards">%s</div>' % re.sub(r'(<h3>(?:<span[^>]*>)?)[^<]*', lambda m: m[1] + title, html))
            for width in (1280, 360, 230):
                with self.subTest(title=name, width=width):
                    self.browser.open(page, width)
                    was = self.browser.run(SEEN + """const c = document.querySelector('.card'), h = c.querySelector('h3'), a = h.querySelector('svg'), r = document.createRange();
                        r.setStart(h, 0); r.setEndBefore(a); return {bad: bad(c), card: box(c), arrow: box(a), title: box(r), wide: a.getBoundingClientRect().width}""")
                    self.assertEqual(was['bad'], [])
                    self.assertGreaterEqual(was['wide'], 14, 'the arrow was pressed together')
                    self.assertLessEqual(was['title']['right'], was['arrow']['left'] + .5, 'the title runs into the arrow')
                    self.assertLess(was['card']['right'] - was['arrow']['right'], 24, 'the arrow does not stand at the right')
                    self.assertGreaterEqual(was['arrow']['top'], was['title']['top'] - 2)
                    self.assertLessEqual(was['arrow']['bottom'], was['title']['bottom'] + 2)

    def test_a_long_project_leaves_the_time_in_sight(self):
        html = self.copied(self.CARD).replace('<b>laundry</b>', '<b>%s</b>' % ('infrastructure-and-monitoring-' * 3))
        for width in (1280, 390, 230):
            with self.subTest(width=width):
                self.browser.open(self.product('project', '<div class="cards wide">%s</div>' % html), width)
                left, card, name = self.browser.run(SEEN + "const c = document.querySelector('.card'); return [box(c.querySelector('.left')), box(c), box(c.querySelector('.about b'))]")
                self.assertLessEqual(left['right'], card['right'] - 8)
                self.assertLessEqual(name['right'], card['right'] - 8)
                self.assertTrue(name['right'] <= left['left'] + .5 or name['bottom'] <= left['top'] + .5, 'the name lies over the time')

    def test_the_text_says_which_is_which(self):
        self.assertRegex(self.says('card'), r'(?i)\barrow\b')


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheWayByPhase(SecondUse):
    """Points on a line: full is done, a ring with a dot is at work, empty comes later. The time is not estimated."""
    POINTS = '#way .shown .points'
    ROW = '<div class="cards" style="width:%dpx"><div class="card"><h3>New calendar</h3><div class="points" role="img" aria-label="x">%s</div></div></div>'

    def row(self, wide, *steps, zoom=1):
        page = self.product('points', '<div style="zoom:%d">%s</div>' % (zoom, self.ROW % (wide, ''.join('<i data-step="%s"></i>' % s for s in steps))))
        self.browser.open(page, 1280)
        return self.browser.run(SEEN + "return {card: box(document.querySelector('.card')), bad: bad(document.querySelector('.card')), points: [...document.querySelectorAll('.points>[data-step]')].map(e => ({there: there(e), ...box(e)}))}")

    def test_the_three_points_in_every_form(self):
        """Told apart by their shape, not by a colour alone. From the left to the right through the middle of each, four times as large."""
        want = {'done': 'full', 'now': 'full empty full empty full', 'later': 'full empty full'}
        was = self.row(200, *want, zoom=4)
        self.assertTrue(all(p['there'] for p in was['points']), 'the points cannot be seen')
        for theme, mode in FORMS:
            ground = self.browser.run(SEEN + "const R = document.documentElement; R.dataset.theme = given[0]; R.dataset.mode = given[1]; return named('surface')", theme, mode)
            for (step, shape), p in zip(want.items(), was['points'], strict=True):
                with self.subTest(form=(theme, mode), step=step):
                    left, wide = round(p['left']), round(p['right'] - p['left'])
                    row = self.pixels(left + 2, round((p['top'] + p['bottom']) / 2), wide - 4, 1)[0]
                    seen = ['full' if design_system.contrast(c, ground) >= 2 else 'empty' for c in row]
                    self.assertEqual(' '.join(s for i, s in enumerate(seen) if not i or s != seen[i - 1]), shape)

    def test_high_contrast_tells_them_apart(self):
        """The setting of a computer that takes the fills away. Then full, ring with a dot, and empty still differ."""
        self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'forced-colors', 'value': 'active'}])
        self.addCleanup(self.browser.send, 'Emulation.setEmulatedMedia', features=[])
        points = self.row(200, 'done', 'now', 'later', zoom=4)['points']
        self.assertTrue(self.browser.run('return matchMedia("(forced-colors: active)").matches'))
        for p, shape in zip(points, ('full', 'full empty full empty full', 'full empty full'), strict=True):
            left, wide = round(p['left']), round(p['right'] - p['left'])
            row = self.pixels(left + 2, round((p['top'] + p['bottom']) / 2), wide - 4, 1)[0]
            seen = ['full' if design_system.contrast(c, '#ffffff') >= 4.5 else 'empty' for c in row]
            with self.subTest(shape=shape):
                self.assertEqual(' '.join(s for i, s in enumerate(seen) if not i or s != seen[i - 1]), shape)

    def test_they_stand_equally_far_apart(self):
        """Four phases, and one point for each part of large work. Nothing sticks out, also in a narrow card."""
        for wide in (330, 220):
            for steps in (['done', 'now', 'later', 'later'], ['done'] * 3 + ['now'] * 2 + ['later'] * 3, ['done'] * 5 + ['later'] * 7):
                with self.subTest(wide=wide, points=len(steps)):
                    was = self.row(wide, *steps)
                    self.assertTrue(all(p['there'] for p in was['points']), 'the points cannot be seen')
                    self.assertEqual(was['bad'], [])
                    for p in was['points']:
                        self.assertAlmostEqual(p['right'] - p['left'], p['bottom'] - p['top'], delta=.1, msg='a point is not round')
                        self.assertAlmostEqual(p['top'], was['points'][0]['top'], delta=.5)
                    gaps = [b['left'] - a['right'] for a, b in zip(was['points'], was['points'][1:])]
                    self.assertGreater(min(gaps), 0)
                    self.assertAlmostEqual(min(gaps), max(gaps), delta=1)
                    self.assertGreater(was['points'][-1]['right'] - was['points'][0]['left'], (was['card']['right'] - was['card']['left']) * .8, 'the line does not go through the card')

    def test_a_line_goes_through_them(self):
        was = self.row(330, 'done', 'now', 'later', 'later')
        self.assertTrue(all(p['there'] for p in was['points']), 'the points cannot be seen')
        for a, b in zip(was['points'], was['points'][1:]):
            x, top, high = round((a['right'] + b['left']) / 2), round(a['top']), round(a['bottom'] - a['top'])
            column = [row[0] for row in self.pixels(x, top, 1, high)]
            self.assertGreater(len(set(column)), 1, 'there is no line between two points')

    def test_the_page_shows_it_beside_the_way_by_time(self):
        """Its words are the label, because it has none of its own. Nothing in it is orange or red."""
        self.browser.open(self.PAGE, 1280)
        was = self.browser.run(SEEN + """return {time: document.querySelectorAll('#way .shown .way').length, points: [...document.querySelectorAll(given[0])].map(p => ({there: [...p.querySelectorAll('[data-step]')].every(there),
            role: p.getAttribute('role'), label: p.getAttribute('aria-label') || '', steps: [...p.querySelectorAll('[data-step]')].map(e => e.dataset.step)}))}""", self.POINTS)
        self.assertGreaterEqual(was['time'], 2)
        self.assertTrue(was['points'])
        self.assertLessEqual({'done', 'now', 'later'}, {s for p in was['points'] for s in p['steps']})
        for p in was['points']:
            self.assertTrue(p['there'], 'the points cannot be seen')
            self.assertEqual(p['role'], 'img')
            self.assertTrue(p['label'])
        for form, loud in self.browser.run(SEEN + 'return inEveryForm(() => [...document.querySelectorAll(given[0])].flatMap(loud))', self.POINTS).items():
            with self.subTest(form=form):
                self.assertEqual(loud, [])

    def test_the_text_has_the_rule(self):
        self.browser.open(self.PAGE, 1280)
        self.assertRegex(self.says('way'), r'(?i)by time when .*estimated, by phase when it is not.* never both in one list')


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheChoice(SecondUse):
    """Where something always has to be picked, and where nothing has to be."""
    ALWAYS, FREE = '#choice .shown .choices .choice[role=radio]', '#choice .shown .choices:first-child .choice'

    def setUp(self):
        self.browser.open(self.PAGE, 1280)

    def picked(self, find=ALWAYS):
        """The numbers of the picked ones. Each of them has a tick, and no other one has."""
        was = self.browser.run("""return [...document.querySelectorAll(given[0])].map(e => ({on: (e.getAttribute('aria-checked') ?? e.getAttribute('aria-pressed')) === 'true', ticks: e.querySelectorAll('.tick').length,
            both: e.hasAttribute('aria-checked') && e.hasAttribute('aria-pressed')}))""", find)
        self.assertTrue(was)
        for c in was:
            self.assertEqual(c['ticks'], int(c['on']), 'the tick does not stand at the picked one')
            self.assertFalse(c['both'], 'it says twice whether it is picked')
        return [n for n, c in enumerate(was) if c['on']]

    def test_one_is_picked_from_the_start(self):
        """Guard."""
        self.assertEqual(len(self.picked()), 1)
        self.assertTrue(self.browser.run("return [...document.querySelectorAll(given[0])].every(e => e.closest('[role=radiogroup][aria-label]'))", self.ALWAYS))

    def test_a_second_press_does_not_take_it_back(self):
        first = self.picked()[0]
        for n in (first, first, 1 - first, 1 - first, first):
            self.press_on(self.ALWAYS, n)
            self.assertEqual(self.picked(), [n])

    def test_the_keys_pick_too(self):
        self.press_on(self.ALWAYS, 0)
        for key, n in (('ArrowRight', 1), ('ArrowLeft', 0)):
            self.browser.key(key)
            self.assertEqual(self.picked(), [n], key)

    def test_the_keys_pass_over_one_that_cannot_be_picked(self):
        self.browser.run("const L = document.querySelectorAll(given[0]), x = L[0].cloneNode(true); x.disabled = true; x.setAttribute('aria-checked', false); x.querySelector('.tick')?.remove(); L[0].after(x)", self.ALWAYS)
        self.press_on(self.ALWAYS, 0)
        for key, n in (('ArrowRight', 2), ('ArrowLeft', 0), ('ArrowLeft', 2)):
            self.browser.key(key)
            self.assertEqual(self.picked(), [n], key)

    def test_an_answer_can_still_be_taken_back(self):
        """Guard. The answers to a question, as before."""
        self.press_on(self.FREE, 1)
        self.assertEqual(self.picked(self.FREE), [1])
        self.press_on(self.FREE, 1)
        self.assertEqual(self.picked(self.FREE), [])

    def test_one_that_cannot_be_picked(self):
        """Muted words, and no fill. The pointer changes nothing, and a press picks nothing."""
        find = '#choice .shown .choice:disabled'
        look = SEEN + "const e = document.querySelector(given[0]), s = getComputedStyle(e), b = getComputedStyle(e.querySelector('b')); return [paint(s.backgroundColor) === named('surface'), paint(b.color) === named('muted'), s.cursor, s.boxShadow, e.offsetHeight, e.querySelectorAll('.tick').length]"
        at = self.middle(find)
        was = self.browser.run(look, find)
        self.assertEqual(was[:4], [True, True, 'default', 'none'])
        self.assertTrue(self.browser.run("return document.querySelector(given[0]).querySelector('small').textContent", find), 'it does not say why')
        self.browser.pointer(*at)
        time.sleep(.3)
        self.assertEqual(self.browser.run(look, find), was)
        self.browser.press(*at)
        self.assertEqual(self.browser.run(look, find), was)
        self.assertRegex(self.says('choice'), r'cannot be picked')

    def test_the_picked_one_looks_like_a_picked_answer(self):
        """In loom.css alone: the same frame, and the size stays."""
        body = '<div class="choices">%s</div>' % ''.join('<button class="choice" %s="%s"><b>Claude Code</b></button>' % (a, v) for a in ('aria-pressed', 'aria-checked') for v in ('true', 'false'))
        self.browser.open(self.product('choice', body), 1280)
        looks = self.browser.run(SEEN + """return inEveryForm(() => [...document.querySelectorAll('.choice')].map(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
            return [s.borderTopColor, s.borderTopWidth, s.boxShadow, s.backgroundColor, r.width, r.height]; }))""")
        for form, (pressed, not_pressed, checked, not_checked) in looks.items():
            with self.subTest(form=form):
                self.assertNotEqual(pressed, not_pressed)
                self.assertEqual(checked, pressed)
                self.assertEqual(not_checked, not_pressed)

    def test_the_choices_stand_out_from_the_card(self):
        """In every form, in the dark too: their fill is not the one of the card that they lie on."""
        self.browser.open(self.PAGE, 1280)
        for form, two in self.browser.run(SEEN + "return inEveryForm(() => [paint(getComputedStyle(document.querySelector('#question .choice')).backgroundColor), named('surface')])").items():
            with self.subTest(form=form):
                hexes = ['#%02x%02x%02x' % tuple(int(n) for n in re.findall(r'\d+', c)[:3]) if not c.startswith('#') else c for c in two]
                self.assertGreaterEqual(design_system.contrast(*hexes), 1.15)

    def test_several_can_be_picked(self):
        """A press picks one more or takes one back. A box says it, and no tick beside it."""
        find = '#choice .shown .choice[role=checkbox]'
        on = lambda: self.browser.run("return [...document.querySelectorAll(given[0])].map(e => [e.getAttribute('aria-checked'), e.querySelectorAll('.box svg').length, e.querySelectorAll('.tick').length])", find)
        self.assertEqual(on(), [['true', 1, 0], ['false', 0, 0]])
        self.press_on(find, 1)
        self.assertEqual(on(), [['true', 1, 0], ['true', 1, 0]])
        self.press_on(find, 0)
        self.assertEqual(on(), [['false', 0, 0], ['true', 1, 0]])

    def test_pictures_stand_beside_each_other(self):
        """On a phone one below the other."""
        for width, beside in ((1280, True), (390, False)):
            with self.subTest(width=width):
                self.browser.open(self.PAGE, width)
                a, b = self.browser.run("return [...document.querySelectorAll('#choice .shown .pictures .choice')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top]; })")
                self.assertEqual((a[1] == b[1], a[0] == b[0]), (beside, not beside))

    def test_a_permission_looks_different_from_a_question(self):
        """A frame and a band in a colour of their own, in every form, and words that say it."""
        self.browser.open(self.PAGE, 1280)
        self.assertEqual(self.browser.run("return document.querySelector('#question .question[data-asks=permission]').firstElementChild.textContent.trim()"), 'Asks for your permission')
        for form, (one, line, other, band, fill) in self.browser.run(SEEN + """return inEveryForm(() => { const [q, p] = document.querySelectorAll('#question .question');
            return [paint(getComputedStyle(p).borderTopColor), named('permit-line'), paint(getComputedStyle(q).borderTopColor), paint(getComputedStyle(p.querySelector('.permit')).backgroundColor), named('permit')]; })""").items():
            with self.subTest(form=form):
                self.assertEqual((one, band), (line, fill))
                self.assertNotEqual(one, other)

    def test_the_text_has_the_rule(self):
        """Word for word, as the person approved it."""
        self.assertIn('Where something always has to be picked, one is picked from the start, and a second press does not take it back.', self.says('choice'))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class ThePickerOfWords(SecondUse):
    """Two or three short words, in the look of light and dark."""
    WORDS = '#picker .shown .modes:not(:has(svg))'

    def test_a_press_and_the_keys_pick_one(self):
        """Guard. A second press does not take it back."""
        self.browser.open(self.PAGE, 1280)
        many = self.browser.run('return [...document.querySelectorAll(given[0])].map(e => e.children.length)', self.WORDS)
        self.assertEqual(set(many), {2, 3}, 'the page does not show two words and three words')
        for k, count in enumerate(many):
            on = lambda: self.browser.run("return [...document.querySelectorAll(given[0])[given[1]].children].map(e => e.getAttribute('aria-checked')).join(' ')", self.WORDS, k)
            only = lambda n: ' '.join('true' if i == n else 'false' for i in range(count))
            first = sum(many[:k])
            for n in (count - 1, count - 1, 0):
                self.press_on(self.WORDS + '>.mode', first + n)
                self.assertEqual(on(), only(n))
            self.browser.key('ArrowRight')
            self.assertEqual(on(), only(1))

    def test_the_words_fill_their_frame(self):
        """No empty place beside two words, each word in one line, and nothing is cut."""
        for words in (('Text', 'Source'), ('Computer', 'Phone'), ('Last hour', 'Last day', 'Last week')):
            page = self.product('words', '<div class="modes" role="radiogroup" aria-label="x">%s</div>' % ''.join('<button class="mode" role="radio" aria-checked="%s">%s</button>' % (str(not n).lower(), w) for n, w in enumerate(words)))
            for width in (1280, 390, 360):
                with self.subTest(words=words, width=width):
                    self.browser.open(page, width)
                    was = self.browser.run(SEEN + "const m = document.querySelector('.modes'); return {bad: bad(m), frame: box(m), words: words(m), modes: [...m.children].map(box)}")
                    self.assertEqual(was['bad'], [])
                    self.assertEqual({w['lines'] for w in was['words']}, {1})
                    self.assertLessEqual(was['frame']['right'] - was['modes'][-1]['right'], 8, 'there is an empty place at the end')
                    self.assertEqual({round(m['top']) for m in was['modes']}, {round(was['modes'][0]['top'])}, 'they do not stand in one line')

    def test_the_text_says_when(self):
        """The old text sends all words to a field with a list, which is no longer true."""
        self.browser.open(self.PAGE, 1280)
        says = self.says('picker')
        self.assertRegex(says, r'(?i)\btwo or three (short )?words\b')
        self.assertNotIn('or for words only', says)


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheFieldThatSearches(SecondUse):
    """The example on the page. "lau" finds laundry, laundry/app and archive/old-laundry, as in the picture that the person approved."""
    LOOK = SEEN + """const f = document.querySelector('.shown .finds'), i = f.querySelector('input'), m = f.querySelector('.menu[role=listbox]'), L = [...f.querySelectorAll('[role=option]')].filter(there);
        return {value: i.value, focus: document.activeElement === i, says: i.getAttribute('aria-expanded'), open: there(m), field: box(i), menu: box(m),
          lines: L.map(e => ({name: [...e.childNodes].filter(c => c.localName !== 'small').map(c => c.textContent).join('').replace(/\\s+/g, ' ').trim(), kind: e.querySelector('small')?.textContent || '',
            typed: [...e.querySelectorAll('b')].map(b => b.textContent), on: e.getAttribute('aria-selected') === 'true', ...box(e)}))};"""

    def setUp(self):
        self.browser.open(self.PAGE, 1280)

    def look(self):
        return self.browser.run(self.LOOK)

    def type(self, words):
        """Puts the keyboard into the field, and writes in place of what stands there."""
        self.browser.run("const i = document.querySelector('.shown .finds input'); i.scrollIntoView({block: 'center', behavior: 'instant'}); i.focus({preventScroll: true}); i.select()")
        self.browser.send('Input.insertText', text=words)
        return self.look()

    def found(self, words='lau'):
        was = self.type(words)
        self.assertTrue(was['open'], 'nothing opens below the field')
        self.assertGreater(len(was['lines']), 1, 'it finds nothing')
        return was

    def closed(self, was):
        self.assertFalse(was['open'], 'the menu is still there')
        self.assertEqual(was['says'], 'false')
        self.assertTrue(was['focus'], 'the keyboard is no longer in the field')

    @staticmethod
    def on(was):
        return [n for n, line in enumerate(was['lines']) if line['on']]

    def test_what_it_finds_opens_below(self):
        """Each line has the name, with what was typed made strong, and its kind."""
        was = self.found()
        self.assertEqual(was['says'], 'true')
        self.assertGreaterEqual(was['menu']['top'], was['field']['bottom'])
        self.assertLess(was['menu']['top'] - was['field']['bottom'], 16)
        self.assertEqual([line['name'] for line in was['lines']], ['laundry', 'laundry/app', 'archive/old-laundry'])
        for line in was['lines']:
            self.assertEqual([t.lower() for t in line['typed']], ['lau'], line['name'])
            self.assertTrue(line['kind'], 'the kind is missing')

    def test_the_arrows_go_through_it(self):
        """Down goes to the next line, up back, one line at a time. The keyboard stays in the field, and what was typed too."""
        was = self.found()
        at = (self.on(was) or [-1])[0]
        for n in range(at + 1, len(was['lines'])):
            self.browser.key('ArrowDown')
            now = self.look()
            self.assertEqual(self.on(now), [n])
            self.assertTrue(now['focus'] and now['value'] == 'lau')
        for n in range(len(was['lines']) - 2, -1, -1):
            self.browser.key('ArrowUp')
            self.assertEqual(self.on(self.look()), [n])

    def test_enter_takes_one(self):
        was = self.found()
        while self.on(was) != [1]:
            self.assertLess((self.on(was) or [-1])[0], 1)
            self.browser.key('ArrowDown')
            now = self.look()
            self.assertNotEqual(self.on(now), self.on(was), 'the arrow does nothing')
            was = now
        self.browser.key('Enter')
        now = self.look()
        self.assertEqual(now['value'], was['lines'][1]['name'])
        self.closed(now)

    def test_escape_closes_it(self):
        """What was typed stays. The next letter opens it again."""
        self.found()
        self.browser.key('ArrowDown')
        self.browser.key('Escape')
        now = self.look()
        self.assertEqual(now['value'], 'lau')
        self.closed(now)
        self.browser.send('Input.insertText', text='n')
        self.assertTrue(self.look()['open'])

    def test_a_press_takes_one_too(self):
        was = self.found()
        line = was['lines'][2]
        self.browser.press((line['left'] + line['right']) / 2, (line['top'] + line['bottom']) / 2)
        now = self.look()
        self.assertEqual(now['value'], line['name'])
        self.assertFalse(now['open'])

    def test_the_pointer_and_the_arrows_mark_one_line(self):
        was = self.found()
        line = was['lines'][2]
        self.browser.pointer((line['left'] + line['right']) / 2, (line['top'] + line['bottom']) / 2)
        filled = "return [...document.querySelectorAll('.shown .finds [role=option]')].flatMap((e, n) => getComputedStyle(e).backgroundColor === 'rgba(0, 0, 0, 0)' ? [] : [n])"
        self.assertEqual((self.on(self.look()), self.browser.run(filled)), ([2], [2]))
        self.browser.key('ArrowUp')
        self.assertEqual((self.on(self.look()), self.browser.run(filled)), ([1], [1]))

    def test_a_press_opens_it_again(self):
        self.found()
        self.browser.key('Enter')
        self.assertFalse(self.look()['open'])
        self.press_on('.shown .finds input')
        self.assertTrue(self.look()['open'])

    def test_the_marked_line_stays_in_sight(self):
        """When the menu is lower than what it found."""
        self.browser.run("document.querySelector('.shown .finds .menu').style.maxHeight = '80px'")
        self.found()
        for key in ('ArrowDown', 'ArrowDown', 'ArrowDown', 'ArrowUp'):
            self.browser.key(key)
            was = self.look()
            line = was['lines'][self.on(was)[0]]
            self.assertGreaterEqual(line['top'], was['menu']['top'])
            self.assertLessEqual(line['bottom'], was['menu']['bottom'])

    def test_it_finds_nothing(self):
        """There is no line of the search before, and Enter changes nothing."""
        self.found()
        was = self.type('no folder has this name')
        self.assertEqual(was['lines'], [])
        for key in ('ArrowDown', 'Enter'):
            self.browser.key(key)
        self.assertEqual(self.look()['value'], 'no folder has this name')

    def test_it_says_what_it_found(self):
        """Words when there is nothing, and for somebody who cannot see it the line that Enter takes. It closes when the keyboard leaves."""
        self.found()
        said = "const i = document.querySelector('.shown .finds input'), e = document.getElementById(i.getAttribute('aria-activedescendant')); return e && [e.getAttribute('aria-selected'), e.querySelector('span').textContent]"
        self.browser.key('ArrowDown')
        self.assertEqual(self.browser.run(said), ['true', 'laundry/app'])
        self.type('no folder has this name')
        self.assertIsNone(self.browser.run(said))
        self.assertEqual(self.browser.run("return document.querySelector('.shown .finds .menu').textContent.trim()"), 'Nothing found')
        self.found()
        self.browser.run('document.activeElement.blur()')
        self.assertFalse(self.look()['open'])

    def test_an_empty_field_finds_nothing_to_mark(self):
        """After everything was taken out again, no line has strong letters left."""
        self.found()
        self.browser.run("document.querySelector('.shown .finds input').select()")
        self.browser.send('Input.dispatchKeyEvent', type='rawKeyDown', key='Backspace', code='Backspace', windowsVirtualKeyCode=8)
        self.browser.send('Input.dispatchKeyEvent', type='keyUp', key='Backspace', code='Backspace', windowsVirtualKeyCode=8)
        now = self.look()
        self.assertEqual(now['value'], '')
        self.assertFalse([t for line in now['lines'] for t in line['typed'] if t])

    def in_a_product(self, width, long=False):
        """The example, open, with loom.css alone and something below it."""
        self.browser.open(self.PAGE, 1280)
        self.found()
        html = self.browser.run("const f = document.querySelector('.shown .finds'); f.querySelector('input').setAttribute('value', 'lau'); return f.outerHTML")
        if long:
            html = html.replace('old-', 'the-old-houses-by-the-river/' * 4)
        page = self.product('finds', '<div style="padding:20px">%s<p id="next">What do you want to have at the end?</p></div>' % html)
        self.browser.open(page, width)

    def test_it_lies_over_what_follows(self):
        """As wide as the field. It pushes nothing down, and also a long name leaves its kind in sight."""
        for width in (1280, 390, 360):
            for long in (False, True):
                with self.subTest(width=width, long=long):
                    self.in_a_product(width, long)
                    was = self.browser.run(SEEN + """const f = document.querySelector('.finds'), m = f.querySelector('.menu'), n = document.querySelector('#next').getBoundingClientRect();
                        const kinds = [...m.querySelectorAll('[role=option]')].map(e => { const k = box(e.querySelector('small')), l = box(e); return k.left >= l.left && k.right <= l.right && there(e.querySelector('small')); });
                        const top = document.elementFromPoint(n.x + 20, n.y + n.height / 2); return {page: document.documentElement.scrollWidth, field: box(f.querySelector('input')), menu: box(m), next: n.top, over: !!top?.closest('.menu'), kinds}""")
                    self.assertLessEqual(was['page'], width)
                    self.assertLess(was['next'], was['field']['bottom'] + 8, 'what follows was pushed down')
                    self.assertTrue(was['over'], 'the menu does not lie over what follows')
                    self.assertEqual(was['kinds'], [True] * 3, 'the kind was pushed out')
                    for side in ('left', 'right'):
                        self.assertAlmostEqual(was['menu'][side], was['field'][side], delta=1)

    def test_the_line_that_is_picked_is_seen_in_every_form(self):
        """It looks other than the rest, and every word in the menu can be read."""
        self.in_a_product(1280)
        looks = self.browser.run(SEEN + """const L = [...document.querySelectorAll('.finds [role=option]')]; L.forEach((e, n) => e.setAttribute('aria-selected', n === 1));
            return inEveryForm(() => { const menu = getComputedStyle(document.querySelector('.finds .menu')).backgroundColor; return L.map(e => { const own = getComputedStyle(e).backgroundColor;
              return {ground: paint(menu, own), texts: [e, ...e.querySelectorAll('*')].filter(x => [...x.childNodes].some(c => c.nodeType === 3 && c.data.trim())).map(x => [x.textContent, paint(menu, own, getComputedStyle(x).color)])}; }); })""")
        for form, lines in looks.items():
            with self.subTest(form=form):
                self.assertEqual(lines[0]['ground'], lines[2]['ground'])
                self.assertNotEqual(lines[1]['ground'], lines[0]['ground'], 'nobody sees where the arrows are')
                for line in lines:
                    for text, colour in line['texts']:
                        self.assertGreaterEqual(design_system.contrast(colour, line['ground']), 4.5, text)

    def test_the_topic_says_how(self):
        id, title = self.browser.run("const t = document.querySelector('.shown .finds').closest('.topic'); return [t.id, t.querySelector('h2').textContent]")
        self.says_how(id, title, ('class="finds"', 'class="menu"', 'role="listbox"', 'role="option"', 'aria-expanded', 'aria-selected'))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheTerminal(SecondUse):
    TERMINAL = '.shown .framed:has(>.terminal)'

    def test_it_is_black_in_every_theme(self):
        """Its words can be read on it, and the head keeps the colours of the theme."""
        self.browser.open(self.product('terminal', self.copied(self.TERMINAL)), 1280)
        looks = self.browser.run(SEEN + """return inEveryForm(() => { const t = document.querySelector('.terminal'), S = getComputedStyle, sheet = S(document.querySelector('.framed')).backgroundColor;
            return {ground: paint(sheet, S(t).backgroundColor), words: paint(sheet, S(t).backgroundColor, S(t).color), head: paint(sheet, S(document.querySelector('.framed>header')).backgroundColor), surface: named('surface')}; })""")
        self.assertEqual(len(looks), len(FORMS))
        for form, was in looks.items():
            with self.subTest(form=form):
                self.assertEqual(was['ground'], '#000000')
                self.assertGreaterEqual(design_system.contrast(was['words'], was['ground']), 4.5)
                self.assertEqual(was['head'], was['surface'])

    def test_it_fills_the_sheet_below_the_head(self):
        """Guard. Nothing of the sheet is seen around the black, and what is wide does not make the page wider."""
        html = self.copied(self.TERMINAL)
        page = self.product('terminal', re.sub(r'(<div class="terminal"[^>]*>)', r'\1<pre style="margin:0">%s</pre>' % ('x' * 400), html))
        for width in (1280, 390):
            with self.subTest(width=width):
                self.browser.open(page, width)
                was = self.browser.run(SEEN + "const f = document.querySelector('.framed'); return {page: document.documentElement.scrollWidth, sheet: box(f), head: box(f.querySelector('header')), black: box(f.querySelector('.terminal'))}")
                self.assertLessEqual(was['page'], width)
                self.assertAlmostEqual(was['black']['top'], was['head']['bottom'], delta=1)
                for side in ('left', 'right', 'bottom'):
                    self.assertAlmostEqual(was['black'][side], was['sheet'][side], delta=1.5, msg=side)

    def test_the_topic_says_how(self):
        self.browser.open(self.PAGE, 1280)
        id, title = self.browser.run("const t = document.querySelector('.shown .terminal').closest('.topic'); return [t.id, t.querySelector('h2').textContent]")
        self.says_how(id, title, ('class="sheet framed"', 'class="terminal"', '<header'))


class TheGreenInTheCheck(OnACopy):
    """--done, the green of what is finished. The tick on it has the colour of the sheet, and needs 4.5 to 1."""
    GREEN = {'light': '#2c8540', 'dark': '#6fbf5a'}

    def green(self, light=None, dark=None):
        """loom.css, with another green."""
        found = re.findall(r'--done:\s*light-dark\([^)]*\)', self.css)
        self.assertEqual(len(found), 1, 'loom.css gives the green of what is finished, --done, %d times in the form light-dark(…)' % len(found))
        return self.css.replace(found[0], '--done:light-dark(%s,%s)' % (light or self.GREEN['light'], dark or self.GREEN['dark']))

    def test_it_is_the_one_that_was_approved_in_every_theme(self):
        for (theme, mode), names in design_system.forms(self.css).items():
            with self.subTest(form=(theme, mode)):
                self.assertEqual(names.get('done', 'missing').lower(), self.GREEN[mode])

    def test_one_that_is_too_pale_in_light(self):
        """Also one that misses by a little: a bit more than 4 to 1 on every sheet."""
        for colour in ('#8fd3a0', '#338d48'):
            with self.subTest(colour=colour):
                self.stops(self.green(light=colour), r'--done\b.*\blight\b')

    def test_one_that_is_too_dark_in_dark(self):
        """The second one misses only in Great grey owl and Blue-green."""
        for colour in ('#2c5a24', '#589947'):
            with self.subTest(colour=colour):
                self.stops(self.green(dark=colour), r'--done\b.*\bdark\b')

    def test_a_name_that_state_js_uses_and_loom_css_does_not_have(self):
        """The browser would say nothing, and the circle would have no colour."""
        self.stops(self.green().replace('--done:', '--was-done:'), r'^state\.js\b.*--done\b')


class TheWordOfAStateInTheCheck(OnACopy):
    """The words beside the state circle. Each needs 4.5 to 1 on the ground that it has in colour, or on the sheet."""

    def with_colour(self, name, mode, colour):
        """loom.css, with another colour for this name in light or in dark, in every theme."""
        def other(found):
            two = re.fullmatch(r'light-dark\(([^,]+),([^)]+)\)', found[1]) or (None, found[1], found[1])
            return '--%s:light-dark(%s,%s)' % (name, *((colour, two[2]) if mode == 'light' else (two[1], colour)))
        css, count = re.subn(r'--%s:(light-dark\([^)]*\)|#\w+)' % name, other, self.css)
        self.assertTrue(count, 'loom.css has no --' + name)
        return css

    def is_held(self, word, ground, change):
        for mode, colour in (('light', '#9a9a9a'), ('dark', '#6a6a6a')):
            with self.subTest(word=word, ground=ground, mode=mode):
                self.stops(self.with_colour(change, mode, colour), r'--%s\b.* on --%s\b.*\b%s\b' % (word, ground, mode))

    def test_the_word_on_what_is_stopped(self):
        self.is_held('surface', 'ink-2', 'ink-2')

    def test_the_words_of_the_others(self):
        """Guard. The check knew these pairs before."""
        for word, ground, change in (('error', 'surface', 'error'), ('error-ink', 'error', 'error-ink'), ('muted', 'surface', 'muted'), ('act-text', 'surface', 'act-text'), ('you-ink', 'you', 'you-ink'), ('surface', 'done', 'done')):
            self.is_held(word, ground, change)


# The seven states: the word for a screen reader, and the shapes that the person approved (evidence/plan/sign.js of the thread, and for the last two
# the circles in the mock of the OPM portal). One line of seven
# points, how wide it is, one dot with its middle and its radius, and how wide the ring is. Then the names of the colours: the ring inside and its
# edge, the line, the dot. None is a part that nobody sees.
POINT = [12] * 14
STATES = {
    'planned': ('Planned', POINT, 0, (12, 12, 0), 1.5, ('surface', 'quiet-line', None, None)),
    'work': ('At work', POINT, 7, (12, 12, 0), 2, ('surface', 'act', 'act', None)),
    'you': ('Needs you', [9.2, 9.7, 9.2, 5.8, 15, 6, 15, 9.6, 15, 11.6, 12, 11.5, 12, 13.6], 2, (12, 16.8, 1.25), 2, ('you', 'you-edge', 'you-ink', 'you-ink')),
    'stopped': ('Stopped', [8, 12, 9.3, 12, 10.6, 12, 12, 12, 13.3, 12, 14.6, 12, 16, 12], 2.4, (12, 12, 0), 2, ('ink-2', 'ink-2', 'surface', None)),
    'done': ('Finished', [7.8, 12.3, 8.8, 13.3, 9.8, 14.3, 10.8, 15.3, 12.6, 13.4, 14.4, 11.4, 16.2, 9.5], 2, (12, 12, 0), 2, ('done', 'done', 'surface', None)),
    'error': ('Something is wrong', [12, 6.9, 12, 7.9, 12, 8.9, 12, 9.9, 12, 10.9, 12, 11.9, 12, 12.9], 2.2, (12, 16.8, 1.25), 2, ('error', 'error', 'error-ink', 'error-ink')),
    'unknown': ('Not known', POINT, 0, (12, 12, 0), 1.8, ('surface', 'muted', None, None)),
}
# Those that a box of a diagram can have. The other two are not marks of a diagram.
IN_A_DIAGRAM = {state: STATES[state] for state in ('planned', 'work', 'you', 'stopped', 'done')}
# How a circle looks at this moment, whether an attribute or a style says so.
CIRCLE = SEEN + """
    const STATES = ['planned', 'work', 'you', 'stopped', 'done', 'error', 'unknown'], num = x => Math.round((parseFloat(x) || 0) * 1000) / 1000;
    const parts = svg => ({ring: svg.querySelectorAll('circle')[0], line: svg.querySelector('path'), dot: svg.querySelectorAll('circle')[1], count: svg.querySelectorAll('*').length});
    const pale = e => +getComputedStyle(e).opacity * +getComputedStyle(e).strokeOpacity === 0 || getComputedStyle(e).stroke === 'none';
    /* Whether the ring has gaps. "10 0" has none. */
    const dashed = ring => { const L = (getComputedStyle(ring).strokeDasharray.match(/[\\d.]+/g) || []).map(Number); return (L.length % 2 ? [...L, ...L] : L).some((x, i) => i % 2 && x > .05); };
    /* The numbers of its shapes: 14 for the line, how wide it is, 3 for the dot, 4 for the ring. */
    const shape = svg => { const p = parts(svg), S = getComputedStyle, r = S(p.ring), l = S(p.line), d = S(p.dot), way = p.line.getAttribute('d') || '';
      return {kind: way.replace(/[^a-z]/gi, ''), dashed: dashed(p.ring), gap: Number((r.strokeDasharray.match(/[\\d.]+/g) || [])[1]) || 0, nums: [...(way.match(/-?(?:\\d+\\.?\\d*|\\.\\d+)(?:e-?\\d+)?/gi) || []).map(num), pale(p.line) ? 0 : num(l.strokeWidth), num(d.cx), num(d.cy), num(d.r), num(r.cx), num(r.cy), num(r.r), num(r.strokeWidth)]}; };
    const colours = svg => { const p = parts(svg), S = getComputedStyle; return [paint(S(p.ring).fill), paint(S(p.ring).stroke), pale(p.line) || num(S(p.line).strokeWidth) < .05 ? null : paint(S(p.line).stroke), num(S(p.dot).r) < .05 ? null : paint(S(p.dot).fill)]; };
    /* The square that it takes. Of an svg inside another one, the browser gives only the box around its shapes. */
    const place = svg => { if (!svg.ownerSVGElement) return box(svg); const m = svg.getScreenCTM(), v = svg.viewBox.baseVal, left = m.e + v.x * m.a, top = m.f + v.y * m.d; return {left, top, right: left + v.width * m.a, bottom: top + v.height * m.d}; };
    const says = svg => { const r = place(svg); return {state: svg.dataset.state, role: svg.getAttribute('role'), label: svg.getAttribute('aria-label'), width: r.right - r.left, height: r.bottom - r.top}; };
    /* After the page was drawn once more, whoever asked first. */
    const frame = () => new Promise(done => requestAnimationFrame(() => setTimeout(done)));
    /* Fills the page with a circle for each state that is named, and gives them back. */
    const put = states => { document.body.innerHTML = states.map(s => window.loomState.of(s)).join(''); return [...document.querySelectorAll('svg.state')]; };
    const PAIRS = STATES.flatMap(a => STATES.filter(b => b !== a).map(b => [a, b]));
"""


class Circles(SecondUse):
    """What the tests of the circle share."""
    HEAD = '<!DOCTYPE html><html data-theme="forest" data-mode="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">%s<script src="%s"></script></head><body></body></html>'

    def setUp(self):
        self.addCleanup(self.browser.send, 'Emulation.setEmulatedMedia', features=[])

    def page(self, loom=True):
        """A page that loads state.js, and also loom.css, or in its place only the names with the colours of Forest, as a document does."""
        names = design_system.forms((ROOT / 'design-system/loom.css').read_text())['forest', 'light']
        head = ('<link rel="stylesheet" href="%s">' % (ROOT / 'design-system/loom.css').as_uri() if loom
                else '<style>:root{%s}</style>' % ''.join('--%s:%s;' % n for n in names.items()))
        page = self.folder / ('circle-%s.html' % ('loom' if loom else 'bare'))
        page.write_text(self.HEAD % (head, (ROOT / 'design-system/state.js').as_uri()))
        self.browser.open(page.as_uri(), 1280)

    def circles(self, script, *given):
        """Runs a script that gives back None when loomState.of gave it no circles."""
        got = self.browser.run(CIRCLE + script, *given)
        self.assertIsNotNone(got, 'loomState.of gives no <svg class="state"> for each state')
        return got

    def is_state(self, was, state, msg=''):
        """The shapes at rest are those of this state."""
        word, points, wide, dot, ring, colours = STATES[state]
        self.assertEqual(was['kind'], 'MCC', '%s: not one line of seven points' % msg)
        want = [*points, wide, *dot, 12, 12, 10, ring]
        self.assertEqual(len(was['nums']), len(want), msg)
        # Where the dot has no size, nobody sees where it is.
        wrong = [(n, a, b) for n, (a, b) in enumerate(zip(was['nums'], want)) if abs(a - b) > .05 and not (n in (15, 16) and not dot[2])]
        self.assertEqual(wrong, [], '%s: it does not have the shapes of "%s" (which number, is, should be)' % (msg, state))
        self.assertEqual(was['dashed'], state == 'unknown', '%s: whether the ring of "%s" is dashed' % (msg, state))

    def is_on_the_way(self, start, end, samples, msg):
        """Each number stays between where it began and where it goes, so nothing jumps back and nothing starts from somewhere else."""
        for t, was in samples:
            self.assertEqual(was['kind'], 'MCC', '%s, after %d ms: not one line of seven points' % (msg, t))
            off = [(n, x, a, b) for n, (x, a, b) in enumerate(zip(was['nums'], start['nums'], end['nums'], strict=True)) if not min(a, b) - 1 <= x <= max(a, b) + 1]
            self.assertEqual(off, [], '%s, after %d ms: not on the way (which number, is, from, to)' % (msg, t))

    @staticmethod
    def differs(a, b):
        return a['kind'] != b['kind'] or any(abs(x - y) > .005 for x, y in zip(a['nums'], b['nums']))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheStateCircle(Circles):
    """state.js on the page of a product: window.loomState.of and .set."""

    def test_each_state_has_its_shapes_and_its_word(self):
        self.page()
        was = self.circles("const all = put(STATES); return all.length === STATES.length ? all.map(e => ({...says(e), ...shape(e), parts: parts(e).count})) : null")
        for state, one in zip(STATES, was, strict=True):
            with self.subTest(state=state):
                self.is_state(one, state)
                self.assertEqual((one['state'], one['role'], one['label']), (state, 'img', STATES[state][0]))
                self.assertEqual(one['parts'], 3, 'one ring, one line, one dot')

    def test_its_size(self):
        """20 px, or what is asked for. Nothing else changes with it."""
        self.page()
        was = self.circles("""const sizes = [undefined, 18, 48]; document.body.innerHTML = sizes.map(n => window.loomState.of('you', ...(n ? [n] : []))).join('');
            const all = [...document.querySelectorAll('svg.state')]; return all.length === 3 ? all.map(e => ({...says(e), ...shape(e)})) : null""")
        self.assertEqual([(w['width'], w['height']) for w in was], [(20, 20), (18, 18), (48, 48)])
        for one in was:
            self.is_state(one, 'you')

    def test_its_colours_in_every_form(self):
        """Read from the page. A ring is planned, goes on or is not known. A full one needs the person, is stopped, is finished or is wrong."""
        self.page()
        looks = self.circles("""document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important}</style>'); const all = put(STATES); if (all.length !== STATES.length) return null;
            const names = ['surface', 'quiet-line', 'act', 'you', 'you-edge', 'you-ink', 'ink-2', 'done', 'error', 'error-ink', 'muted']; return inEveryForm(() => ({is: all.map(colours), names: Object.fromEntries(names.map(n => [n, named(n)]))}))""")
        self.assertEqual(len(looks), len(FORMS))
        for form, was in looks.items():
            for state, one in zip(STATES, was['is'], strict=True):
                with self.subTest(form=form, state=state):
                    self.assertEqual(one, [n and was['names'][n] for n in STATES[state][5]], 'the ring inside, its edge, the line, the dot')
            with self.subTest(form=form, what='the tick'):
                green, _, tick, _ = was['is'][list(STATES).index('done')]
                self.assertEqual(green, TheGreenInTheCheck.GREEN[form.split()[1]])
                self.assertGreaterEqual(design_system.contrast(tick, green), 4.5)

    def test_only_what_is_not_known_has_a_dashed_ring(self):
        """Seen in a picture, as small as it stands in a list, and large. Going once around the ring, five gaps or more, or none at all."""
        for size in (18, 20, 96):
            self.page()
            was = self.circles("""document.body.innerHTML = `<div style="position:absolute;left:0;top:0;width:900px;height:140px;background:var(--surface)">` + STATES.map((s, i) =>
                `<div style="position:absolute;left:${20 + 120 * i}px;top:20px">${window.loomState.of(s, given[0])}</div>`).join('') + '</div>';
                const all = [...document.querySelectorAll('svg.state')]; return all.length === STATES.length ? all.map(e => [e.dataset.state, place(e), colours(e)]) : null""", size)
            rgb = lambda colour: [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
            for state, at, (_, ring, _, _) in was:
                with self.subTest(size=size, state=state):
                    picture = self.pixels(at['left'], at['top'], size, size)
                    sheet = design_system.forms((ROOT / 'design-system/loom.css').read_text())['forest', 'light']['surface']
                    # The ring is hardly wider than a pixel, so at each angle the pixel counts that has the most of its colour.
                    there = lambda c: math.dist(rgb(c), rgb(sheet)) / math.dist(rgb(ring), rgb(sheet))
                    pixel = lambda a, r: picture[int(size / 2 + r * math.sin(math.radians(a)))][int(size / 2 + r * math.cos(math.radians(a)))]
                    empty = [max(there(pixel(a, size * 10 / 24 + off)) for off in (-1, 0, 1)) < .3 for a in range(360)]
                    gaps = sum(now and not before for before, now in zip(empty[-1:] + empty, empty))
                    if state == 'unknown':
                        self.assertGreaterEqual(gaps, 5, 'the ring is not dashed')
                        self.assertLess(sum(empty), 270, 'there is hardly a ring')
                    else:
                        self.assertEqual(sum(empty), 0, 'the ring has gaps')

    def test_a_state_that_it_does_not_know(self):
        """The error names all of them. Also for nothing at all, and for words that every object of the language knows."""
        self.page()
        for given in ('finished', 'Done', '', None, 'constructor', 'toString'):
            with self.subTest(state=given):
                says = self.browser.run("try { window.loomState.of(given[0]); return null } catch (e) { return String(e.message) }", given)
                self.assertIsNotNone(says, 'it says nothing')
                for state in STATES:
                    self.assertRegex(says, r'\b%s\b' % state)

    def test_a_screen_reader_hears_its_state(self):
        """What the browser tells a screen reader, also after it has turned into another state."""
        self.page()
        heard = lambda: [n['name']['value'] for n in self.browser.send('Accessibility.getFullAXTree')['nodes'] if not n['ignored'] and n['role']['value'] in ('image', 'img')]
        words = [s[0] for s in STATES.values()]
        self.circles("return put(STATES).length === STATES.length || null")
        self.assertEqual(heard(), words)
        self.browser.run("const L = [...document.querySelectorAll('svg.state')], S = L.map(e => e.dataset.state); L.forEach((e, i) => window.loomState.set(e, S[(i + 1) % S.length])); return new Promise(done => setTimeout(done, 600))")
        self.assertEqual(heard(), words[1:] + words[:1])

    MOVES = """
        const wait = given[0], ways = given[1], all = put(ways.map(w => w[0])); if (all.length !== ways.length) return null;
        await frame(); const start = all.map(shape); let t0 = performance.now(); all.forEach((e, i) => window.loomState.set(e, ways[i][1]));
        let before = null, after = null;
        if (wait) { while (performance.now() - t0 < wait) await frame(); before = all.map(shape); all.forEach((e, i) => window.loomState.set(e, ways[i][2])); after = all.map(shape); t0 = performance.now(); }
        const saw = []; while (performance.now() - t0 < 900) { await frame(); saw.push([performance.now() - t0, all.map(shape)]); }
        const fresh = put(ways.map(w => w.at(-1))).map(colours); document.body.replaceChildren(...all);
        return {start, before, after, saw, colours: all.map(colours), fresh, says: all.map(says)}"""

    def moves(self, ways, wait=0):
        self.page()
        return self.circles('return (async () => {%s})()' % self.MOVES, wait, ways)

    def test_it_turns_from_each_state_into_each_other(self):
        """All 42 ways, in one movement of about a third of a second, and at the end it is what it would be from the start."""
        ways = [(a, b) for a in STATES for b in STATES if a != b]
        got = self.moves(ways)
        for n, (a, b) in enumerate(ways):
            with self.subTest(way='%s to %s' % (a, b)):
                start, saw = got['start'][n], [(t, L[n]) for t, L in got['saw']]
                self.is_state(start, a, 'before')
                end = saw[-1][1]
                self.is_state(end, b, 'at the end')
                self.assertEqual(got['colours'][n], got['fresh'][n], 'the colours at the end')
                self.assertEqual((got['says'][n]['state'], got['says'][n]['label']), (b, STATES[b][0]))
                between = [t for t, was in saw if self.differs(was, start) and self.differs(was, end)]
                self.assertGreaterEqual(len(between), 3, 'nothing was seen between the two, so it did not move')
                moving = [t for t, was in saw if self.differs(was, end)][-1]
                self.assertTrue(200 <= moving <= 500, 'it still moved after %d ms, and then no more' % moving)
                self.is_on_the_way(start, end, saw, '%s to %s' % (a, b))
                if 'unknown' in (a, b):
                    self.assertGreaterEqual(len([t for t, was in saw if .1 < was['gap'] < 2.9]), 3, 'the gaps of the ring jumped')

    def test_only_five_states_mark_a_box_of_a_drawing(self):
        """The other two tell of something that runs. A box with such a class, for whatever reason, gets no circle."""
        self.page()
        got = self.circles("""document.body.innerHTML = '<svg class="mermaid" width="800" height="60">' + STATES.map((s, i) => `<g class="node ${s}"><rect x="${i * 100 + 10}" y="20" width="80" height="30"/></g>`).join('') + '</svg>';
            window.loomState.mark(document.body); return [...document.querySelectorAll('svg.state')].map(e => e.dataset.state)""")
        self.assertEqual(got, list(IN_A_DIAGRAM))

    def test_it_goes_on_from_where_it_is(self):
        """Another state is asked for in the middle of a movement, soon and late, also the one that it came from."""
        ways = [(a, b, c) for a in STATES for b in STATES for c in STATES if a != b != c]
        # A few at a time, so that the browser draws often enough.
        for wait, some in [(wait, ways[i:i + 42]) for wait in (60, 180) for i in range(0, len(ways), 42)]:
            got = self.moves(some, wait)
            for n, (a, b, c) in enumerate(some):
                with self.subTest(way='%s to %s, after %d ms to %s' % (a, b, wait, c)):
                    before, saw = got['before'][n], [(0, got['after'][n])] + [(t, L[n]) for t, L in got['saw']]
                    self.assertTrue(self.differs(before, got['start'][n]), 'it had not begun to move')
                    self.is_state(saw[-1][1], c, 'at the end')
                    self.assertEqual(got['colours'][n], got['fresh'][n], 'the colours at the end')
                    self.assertEqual((got['says'][n]['state'], got['says'][n]['label']), (c, STATES[c][0]))
                    self.is_on_the_way(before, saw[-1][1], saw, 'from the middle')

    def test_the_state_that_it_has_moves_nothing(self):
        got = self.moves([(s, s) for s in STATES])
        for n, state in enumerate(STATES):
            with self.subTest(state=state):
                self.is_state(got['start'][n], state)
                self.assertEqual([t for t, L in got['saw'] if self.differs(L[n], got['start'][n])], [])

    def test_less_movement_changes_it_at_once(self):
        """The computer asks for less movement: by the next drawing of the page it is there, shapes and colours. Also where loom.css is not loaded."""
        ways = [(a, b) for a in STATES for b in STATES if a != b]
        for loom in (True, False):
            self.page(loom)
            # Asked for after the page has loaded, as when somebody changes it while the page is open.
            self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
            was = self.circles("""return (async () => { const all = put(given[0].map(w => w[0])); if (all.length !== given[0].length) return null; await frame();
                all.forEach((e, i) => window.loomState.set(e, given[0][i][1])); await frame(); const is = all.map(e => ({...shape(e), ...says(e), colours: colours(e)}));
                return {is, fresh: put(given[0].map(w => w[1])).map(colours)}; })()""", ways)
            for (a, b), one, fresh in zip(ways, was['is'], was['fresh'], strict=True):
                with self.subTest(loom_css=loom, way='%s to %s' % (a, b)):
                    self.is_state(one, b)
                    self.assertEqual(one['colours'], fresh)
                    self.assertEqual((one['state'], one['label']), (b, STATES[b][0]))

    def test_it_needs_no_loom_css_and_works_in_a_tree_of_its_own(self):
        """A document of the site has only the names of the colours. In a shadow root the styles of the page do not hold."""
        self.page(loom=False)
        was = self.circles("""return (async () => { const text = STATES.map(s => window.loomState.of(s)).join(''); document.body.innerHTML = `<div>${text}</div><div></div>`;
            const tree = document.body.lastElementChild.attachShadow({mode: 'open'}); tree.innerHTML = text; const both = [document.body.firstElementChild, tree].map(r => [...r.querySelectorAll('svg.state')]);
            if (both.some(L => L.length !== STATES.length)) return null; const look = () => both.map(L => L.map(e => ({...shape(e), ...says(e), colours: colours(e)}))), first = look();
            for (const L of both) L.forEach((e, i) => window.loomState.set(e, STATES[(i + 1) % STATES.length])); await new Promise(done => setTimeout(done, 700));
            return {first, then: look(), names: Object.fromEntries(['surface', 'quiet-line', 'act', 'you', 'you-edge', 'you-ink', 'ink-2', 'done', 'error', 'error-ink', 'muted'].map(n => [n, named(n)]))}; })()""")
        names = list(STATES)
        for when, order in (('first', names), ('then', names[1:] + names[:1])):
            for where, seen in zip(('in the page', 'in a shadow root'), was[when], strict=True):
                for state, one in zip(order, seen, strict=True):
                    with self.subTest(when=when, where=where, state=state):
                        self.is_state(one, state)
                        self.assertEqual(one['colours'], [n and was['names'][n] for n in STATES[state][5]])
                        self.assertEqual((one['width'], one['height']), (20, 20))

    def test_the_file_breaks_no_rule_of_a_page(self):
        """Guard. It is a plain script for script-src 'self', and names no colour itself."""
        own = re.sub(r'/\*.*?\*/|(?m:^\s*//.*$)', '', (ROOT / 'design-system/state.js').read_text(), flags=re.S)
        self.assertEqual(re.findall(r'\bimport\b|\bexport\b|\beval\b|\bFunction\s*\(|https?://(?!www\.w3\.org/)|#(?:[\da-fA-F]{8}|[\da-fA-F]{6}|[\da-fA-F]{3,4})\b|\b(?:rgba?|hsla?|light-dark)\(', own), [])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheCircleWithAWord(Circles):
    """The two other forms of the circle: with a word beside it, and with a word in colour. loomState.say gives them, and loomState.set turns them."""
    BOTH = (False, True)
    # What the person approved (evidence/round-4/sf-forms.png of the thread, and the mock of the OPM portal for the last two), as names of loom.css. In
    # colour: the word, the frame, the ground. Planned, at work and not known have no ground of their own, so there it is the sheet.
    IN_COLOUR = {'planned': ('muted', 'quiet-line', 'surface'), 'work': ('act-text', 'act', 'surface'), 'you': ('you-ink', 'you-edge', 'you'),
                 'stopped': ('surface', 'ink-2', 'ink-2'), 'done': ('surface', 'done', 'done'),
                 'error': ('error-ink', 'error', 'error'), 'unknown': ('ink', 'quiet-line', 'surface')}
    WORD = {'planned': 'muted', 'work': 'ink', 'you': 'ink', 'stopped': 'ink', 'done': 'ink', 'error': 'error', 'unknown': 'ink'}
    WITH = """
        const NAMES = {planned: 'Planned', work: 'At work', you: 'Needs you', stopped: 'Stopped', done: 'Finished', error: 'Something is wrong', unknown: 'Not known'};
        /* As it stands in the text of a page. Written here, and not by loomState.say, so that each test looks at one thing. */
        const written = (state, colour, word = NAMES[state]) => { const e = document.createElement('i'); e.textContent = word; const c = window.loomState.of(state, 18);
          return `<span class="standing"${colour ? ' data-in="colour"' : ''}>${word === NAMES[state] ? c.replace('<svg ', '<svg aria-hidden="true" ') : c}<span>${e.innerHTML}</span></span>`; };
        const standing = () => [...document.querySelectorAll('.standing')], fill = L => { document.body.innerHTML = L.map(x => `<p>${x}</p>`).join(''); return standing(); };
        const circle = e => e.querySelector('svg.state'), word = e => e.querySelector(':scope>span');
        const look = e => { const S = getComputedStyle(e); return {word: getComputedStyle(word(e)).color, ground: S.backgroundColor, frame: S.borderTopColor}; };
        const is = e => ({word: word(e).textContent, ...says(circle(e)), ...shape(circle(e)), hidden: circle(e).getAttribute('aria-hidden') === 'true', look: look(e)});
    """

    def script(self, script, *given):
        return self.browser.run(CIRCLE + self.WITH + script, *given)

    def said(self, *given):
        """What loomState.say gives for each list of what it is given: how it is built, and what is seen of it."""
        got = self.script("""document.body.innerHTML = '<div></div>'; const at = document.body.firstChild;
            return given.map(g => { at.innerHTML = window.loomState.say(...g); const e = at.firstElementChild || document.createElement('b');
              if (at.childNodes.length !== 1 || !e.matches('span.standing') || e.children.length !== 2 || !e.children[0].matches('svg.state') || !e.children[1].matches('span')) return {text: at.innerHTML};
              return {own: e.getAttributeNames().sort(), in: e.dataset.in ?? null, inside: e.children[1].children.length, ...is(e)}; })""", *given)
        for g, one in zip(given, got, strict=True):
            self.assertIn('word', one, 'loomState.say(%s) gives no <span class="standing"> with a circle and a word, but: %r' % (', '.join(map(repr, g)), one.get('text')))
        return got

    def test_it_is_a_circle_and_a_word(self):
        """Each state in both forms, with the name of the state and with a word of its own. The state stands on the circle only."""
        self.page()
        given = [(state, word, colour) for state in STATES for word in (None, 'Builds') for colour in self.BOTH]
        for (state, word, colour), one in zip(given, self.said(*given), strict=True):
            with self.subTest(state=state, word=word, colour=colour):
                self.is_state(one, state)
                self.assertEqual((one['state'], one['word']), (state, word or STATES[state][0]))
                self.assertEqual((one['width'], one['height']), (18, 18))
                self.assertEqual((one['own'], one['in']), (['class', 'data-in'], 'colour') if colour else (['class'], None))

    def test_without_a_word_it_says_the_name_of_the_state(self):
        """Left out, or nothing. An empty badge says nothing to anybody."""
        self.page()
        for given in (('you',), ('you', None), ('you', ''), ('you', None, True), ('you', '', True)):
            with self.subTest(given=given):
                self.assertEqual(self.said(given)[0]['word'], 'Needs you')

    HARD = 'a < b & <b>c</b> &lt; "d" \'e\''

    def test_a_word_is_text(self):
        """Nothing in it is read as HTML, when it is made and when it is changed."""
        self.page()
        with self.subTest(by='say'):
            one = self.said(('work', self.HARD, True))[0]
            self.assertEqual((one['word'], one['inside']), (self.HARD, 0))
        with self.subTest(by='set'):
            self.assertEqual(self.script("const [e] = fill([written('work', true)]); window.loomState.set(e, 'done', given[0]); return [word(e).textContent, word(e).children.length]", self.HARD), [self.HARD, 0])

    def test_a_state_that_it_does_not_know(self):
        """The error names all of them, and what stands on the page stays as it is."""
        self.page()
        for given in ('finished', '', None, 'constructor'):
            for by in ('say', 'set'):
                with self.subTest(state=given, by=by):
                    says, before, after = self.script("""const [e] = fill([written('work', true, 'Builds')]), before = e.outerHTML; let error = null;
                        try { given[1] === 'say' ? window.loomState.say(given[0], 'Ships') : window.loomState.set(e, given[0], 'Ships'); } catch (x) { error = String(x.message); }
                        return [error, before, e.outerHTML]""", given, by)
                    self.assertIsNotNone(says, 'it says nothing')
                    for state in STATES:
                        self.assertRegex(says, r'\b%s\b' % state)
                    self.assertEqual(after, before)

    def heard(self):
        """What a screen reader is told of the page, in the order in which it stands there."""
        nodes = {n['nodeId']: n for n in self.browser.send('Accessibility.getFullAXTree')['nodes']}
        def walk(n):
            role = n.get('role', {}).get('value')
            if not n['ignored'] and role in ('image', 'img', 'StaticText'):
                return [n['name']['value']]
            return [w for c in n.get('childIds', ()) if c in nodes for w in walk(nodes[c])]
        return walk(next(n for n in nodes.values() if 'parentId' not in n))

    def test_a_screen_reader_hears_the_state_once(self):
        """The name of the state is not said twice. With another word the state is heard, too."""
        self.page()
        for word, hears in ((None, ['Needs you']), ('Needs you', ['Needs you']), ('Asks', ['Needs you', 'Asks'])):
            for colour in self.BOTH:
                with self.subTest(word=word, colour=colour):
                    self.said(('you', word, colour))
                    self.assertEqual(self.heard(), hears)

    def test_a_screen_reader_hears_it_also_after_a_turn(self):
        """From the name of a state to another word, on to a third state, and back to a name."""
        self.page()
        self.script("fill([written('planned', true)])")
        self.assertEqual(self.heard(), ['Planned'])
        for state, word, hears in (('work', 'Builds', ['At work', 'Builds']), ('stopped', 'Waits', ['Stopped', 'Waits']), ('done', None, ['Finished']), ('work', 'At work', ['At work']), ('you', None, ['Needs you']),
                                   ('error', 'Degraded', ['Something is wrong', 'Degraded']), ('unknown', None, ['Not known']), ('error', None, ['Something is wrong'])):
            with self.subTest(state=state, word=word):
                self.script("window.loomState.set(standing()[0], ...given[0])", [state, word] if word else [state])
                self.assertEqual(self.heard(), hears)

    def test_its_look_in_every_form(self):
        """Seen in a picture of the page. In colour, planned, at work and not known have a frame and no ground, and the others are full. Without, there is
        neither. Each word can be read where it stands, with 4.5 to 1 or more."""
        self.page()
        self.script("""document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important}</style>');
            document.body.innerHTML = `<div style="position:absolute;left:0;top:0;width:600px;height:500px;background:var(--surface)">` + STATES.flatMap((s, i) => [false, true].map((c, k) =>
              `<div style="position:absolute;display:flex;left:${20 + 200 * k}px;top:${20 + 60 * i}px">${written(s, c, 'Builds')}</div>`)).join('') + '</div>'""")
        names = sorted({n for its in self.IN_COLOUR.values() for n in its} | {'ink'})
        for theme, mode in FORMS:
            was = self.script("""const R = document.documentElement; R.dataset.theme = given[0]; R.dataset.mode = given[1]; return {names: Object.fromEntries(given[2].map(n => [n, named(n)])),
                all: standing().map(e => ({at: box(e), circle: place(circle(e)), word: box(word(e)), paint: paint(look(e).word)}))}""", theme, mode, names)
            for (state, colour), one in zip([(s, c) for s in STATES for c in self.BOTH], was['all'], strict=True):
                with self.subTest(form=(theme, mode), state=state, colour=colour):
                    self.assertGreaterEqual(one['word']['left'] - one['circle']['right'], 3, 'there is no room between the circle and the word')
                    # One column of the picture, between the circle and the word, where neither of them is: from edge to edge.
                    top, bottom = round(one['at']['top']), round(one['at']['bottom'])
                    column = [row[0] for row in self.pixels(int((one['circle']['right'] + one['word']['left']) / 2), top, 1, bottom - top)]
                    word, frame, ground = [was['names'][n] for n in (self.IN_COLOUR[state] if colour else (self.WORD[state], 'surface', 'surface'))]
                    self.assertEqual((column[0], column[-1]), (frame, frame), 'the frame, above and below')
                    self.assertEqual(set(column[3:-3]), {ground}, 'the ground')
                    self.assertEqual(one['paint'], word, 'the word')
                    self.assertGreaterEqual(design_system.contrast(one['paint'], column[len(column) // 2]), 4.5)

    def test_it_stands_in_a_line_of_text(self):
        """The circle comes first, both have the same middle, a frame goes around both, and the words before and after stand in the same line."""
        self.page()
        was = self.script("""document.body.innerHTML = [false, true].map(c => `<p>Reads the old pipes ${written('work', c)} since noon</p>`).join('');
            return standing().map(e => ({at: box(e), circle: place(circle(e)), word: box(word(e)), beside: words(e.parentNode).filter(w => w.text !== 'At work')}))""")
        middle = lambda r: (r['top'] + r['bottom']) / 2
        for colour, one in zip(self.BOTH, was, strict=True):
            with self.subTest(colour=colour):
                self.assertTrue(3 <= one['word']['left'] - one['circle']['right'] <= 12, 'between the circle and the word: %s px' % (one['word']['left'] - one['circle']['right']))
                self.assertAlmostEqual(middle(one['circle']), middle(one['word']), delta=1.5)
                for part in ('circle', 'word'):
                    for side, sign in (('left', 1), ('top', 1), ('right', -1), ('bottom', -1)):
                        self.assertGreaterEqual(sign * (one[part][side] - one['at'][side]), 1 if colour else -2, '%s, %s' % (part, side))
                self.assertEqual(len(one['beside']), 2)
                for beside in one['beside']:
                    self.assertAlmostEqual(middle(beside), middle(one['at']), delta=3)

    MOVES = """return (async () => {
        const [wait, ways] = given, all = fill(ways.map(w => written(w[0], w.at(-1)))); await frame(); const now = () => all.map(is), start = now();
        let t0 = performance.now(), before = null; all.forEach((e, i) => window.loomState.set(e, ways[i][1])); const called = all.map(e => word(e).textContent);
        if (wait) { do await frame(); while (performance.now() - t0 < wait); before = now(); all.forEach((e, i) => window.loomState.set(e, ways[i][2])); }
        const after = now(), saw = []; if (wait) t0 = performance.now();
        while (performance.now() - t0 < 900) { await frame(); saw.push([performance.now() - t0, now()]); }
        const fresh = fill(ways.map(w => written(w.at(-2), w.at(-1)))).map(is);
        return {start, called, before, after, saw, fresh}; })()"""

    def keeps_its_way(self, begun, end, samples):
        """Each colour that is never see-through stays between where it began and where it goes, so it does not jump."""
        numbers = lambda c: [float(x) for x in re.findall(r'[\d.]+', c)]
        for key in ('word', 'ground'):
            a, b = numbers(begun['look'][key]), numbers(end['look'][key])
            if len(a) != 3 or len(b) != 3 or not begun['look'][key].startswith('rgb(') or not end['look'][key].startswith('rgb('):
                continue
            for t, was in samples:
                off = [(x, p, q) for x, p, q in zip(numbers(was['look'][key]), a, b) if not min(p, q) - 3 <= x <= max(p, q) + 3]
                self.assertEqual(off, [], 'the colour of the %s, after %d ms (is, from, to)' % (key, t))

    def test_it_turns_from_each_state_into_each_other(self):
        """All 42 ways in both forms. The word changes at once, the circle turns, and the colours of the word, its frame and its ground turn over
        the same third of a second. At the end it is what it would be from the start."""
        self.page()
        ways = [(a, b, colour) for a in STATES for b in STATES if a != b for colour in self.BOTH]
        got = self.script(self.MOVES, 0, ways)
        for n, (a, b, colour) in enumerate(ways):
            with self.subTest(way='%s to %s' % (a, b), colour=colour):
                start, end, saw = got['start'][n], got['fresh'][n], [(t, L[n]) for t, L in got['saw']]
                self.assertEqual(got['called'][n], STATES[b][0], 'the word, as soon as it was called')
                last = saw[-1][1]
                self.is_state(last, b, 'at the end')
                self.assertEqual({k: last[k] for k in ('word', 'state', 'label', 'hidden', 'look')}, {k: end[k] for k in ('word', 'state', 'label', 'hidden', 'look')})
                self.assertGreaterEqual(len([t for t, was in saw if self.differs(was, start) and self.differs(was, last)]), 3, 'the circle did not move')
                self.is_on_the_way(start, last, saw, '%s to %s' % (a, b))
                for key in ('word', 'ground', 'frame') if colour else ('word',):
                    was, goes = start['look'][key], end['look'][key]
                    if was == goes:
                        continue
                    self.assertGreaterEqual(len([t for t, s in saw if s['look'][key] not in (was, goes)]), 3, 'the colour of the %s jumped' % key)
                    turning = [t for t, s in saw if s['look'][key] != goes][-1]
                    self.assertTrue(200 <= turning <= 500, 'the colour of the %s still turned after %d ms, and then no more' % (key, turning))
                self.keeps_its_way(start, end, saw)
        looks = {json.dumps(got['fresh'][n]['look']) for n, (_, _, colour) in enumerate(ways) if colour}
        self.assertEqual(len(looks), len(STATES), 'in colour, not each state has a look of its own')

    def test_it_goes_on_from_where_it_is(self):
        """Another state is asked for in the middle, also the one that it came from."""
        self.page()
        ways = [(a, b, c, colour) for a in STATES for b in STATES for c in STATES if a != b != c for colour in self.BOTH if colour or a == c]
        # A few at a time, so that the browser draws often enough.
        for wait, some in [(wait, ways[i:i + 25]) for wait in (60, 180) for i in range(0, len(ways), 25)]:
            got = self.script(self.MOVES, wait, some)
            for n, (a, b, c, colour) in enumerate(some):
                with self.subTest(way='%s to %s, after %d ms to %s' % (a, b, wait, c), colour=colour):
                    before, end, saw = got['before'][n], got['fresh'][n], [(0, got['after'][n])] + [(t, L[n]) for t, L in got['saw']]
                    last = saw[-1][1]
                    self.assertTrue(self.differs(before, got['start'][n]), 'it had not begun to move')
                    self.assertEqual(saw[0][1]['word'], STATES[c][0], 'the word, as soon as it was called')
                    self.is_state(last, c, 'at the end')
                    self.assertEqual({k: last[k] for k in ('word', 'state', 'label', 'hidden', 'look')}, {k: end[k] for k in ('word', 'state', 'label', 'hidden', 'look')})
                    self.is_on_the_way(before, last, saw, 'from the middle')
                    self.keeps_its_way(before, end, saw)

    def test_less_movement_changes_it_at_once(self):
        """The computer asks for less movement: by the next drawing of the page the circle, the word and all colours are there."""
        self.page()
        self.browser.send('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
        ways = [(a, b, colour) for a in STATES for b in STATES if a != b for colour in self.BOTH]
        was = self.script("""return (async () => { const ways = given[0], all = fill(ways.map(w => written(w[0], w[2]))); await frame(); all.forEach((e, i) => window.loomState.set(e, ways[i][1])); await frame();
            const now = all.map(is); return {now, fresh: fill(ways.map(w => written(w[1], w[2]))).map(is)}; })()""", ways)
        for (a, b, colour), one, fresh in zip(ways, was['now'], was['fresh'], strict=True):
            with self.subTest(way='%s to %s' % (a, b), colour=colour):
                self.is_state(one, b)
                self.assertEqual({k: one[k] for k in ('word', 'state', 'label', 'hidden', 'look')}, {k: fresh[k] for k in ('word', 'state', 'label', 'hidden', 'look')})

    def test_another_word_for_the_state_that_it_has(self):
        """The word changes at once, and nothing moves. Without a word it is the name of the state again."""
        self.page()
        got = self.script("""return (async () => { const all = fill(STATES.flatMap(s => [written(s, false), written(s, true)])), first = all.map(is), out = [];
            for (const w of ['Builds', 'Ships', undefined]) { all.forEach(e => window.loomState.set(e, circle(e).dataset.state, w)); const L = [all.map(is)]; await new Promise(done => setTimeout(done, 120)); L.push(all.map(is)); out.push(L); }
            return {first, out}; })()""")
        for n, state in enumerate(s for s in STATES for _ in self.BOTH):
            for word, (now, later) in zip(('Builds', 'Ships', STATES[state][0]), got['out'], strict=True):
                with self.subTest(state=state, colour=bool(n % 2), word=word):
                    self.assertEqual(now[n]['word'], word)
                    for one in (now[n], later[n]):
                        self.is_state(one, state)
                        self.assertEqual((one['look'], one['state']), (got['first'][n]['look'], state))


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheTopicStateCircle(Circles):
    """The part "State circle" on the page of the Design System."""
    TITLE = 'State circle'
    # When to use which form, one after the other.
    GUIDE = ['The circle alone, when the thing beside it has its own name, and there are many.', 'With a word, in a line of a list or of text, where the word helps.',
             'With a word in colour, once, for the thing that the page or the card is about.', 'Threads and agents keep their status.']
    # All that it says. The second sentence, the first of how it looks and the last one came with the two states for something that runs.
    TEXTS = {
        'does': ['It says how a part of the work stands: planned, at work, needs you, stopped or finished.',
                 'For something that runs it also says that something is wrong, or that its state is not known. Then finished also means healthy.',
                 'It sits on the corner of a box in a diagram, and stands before a step of a thread.', 'A thread has a status instead, which also says who it waits for.', *GUIDE],
        'behaves': ['It turns from one state into the next. With less movement it changes at once.', 'It says its state as a word to a screen reader.'],
        'looks': ['A ring is planned or goes on, and one with gaps is not known. A full circle needs the person, is stopped, is finished or is wrong.',
                  'Planned is empty. At work has a dot in the colour of the theme. Needs you is orange with a question mark, stopped is dark with a bar, and finished is green with a tick.',
                  'What is wrong is red with an exclamation mark. Not known has a dashed ring and nothing in it, so it never looks like planned.'],
    }

    def topic(self, width=1280):
        """Opens the page, and gives back the id of the part."""
        self.browser.open(self.PAGE, width)
        id = self.browser.run("return [...document.querySelectorAll('.topic')].find(t => t.querySelector('h2')?.textContent.trim() === given[0])?.id", self.TITLE)
        self.assertTrue(id, 'the page has no part "%s"' % self.TITLE)
        return id

    def test_the_topic_says_how(self):
        self.says_how(self.topic(), self.TITLE, (r'class="state"', r'data-state', r'state\.js', r'loomState\.of', r'loomState\.set', r'loomState\.say', r'class="standing"', r'data-in="colour"'))

    def test_its_sentences_word_for_word(self):
        """These, and no other."""
        was = self.browser.run("const t = document.getElementById(given[0]); return Object.fromEntries(['does', 'behaves', 'looks'].map(k => [k, [...t.querySelectorAll(`[data-ui=part-${k}] li`)].map(e => e.textContent.replace(/\\s+/g, ' ').trim())]))", self.topic())
        self.assertEqual(was, self.TEXTS)

    def test_in_graphite_a_link_in_a_text_has_a_line(self):
        """Its colour is nearly the one of the text around it, in light and in dark. One that stands alone needs no line."""
        self.browser.open(self.PAGE, 1280)
        lines = self.browser.run("""const R = document.documentElement, e = document.createElement('div'); e.className = 'document'; e.innerHTML = '<p>Words and <a href="#">a link</a>.</p>'; document.body.append(e);
            const p = document.createElement('p'); p.innerHTML = 'Words and <a class="link" href="#">a link</a>.'; document.body.append(p);
            const inside = [e.querySelector('a'), p.querySelector('a'), ...document.querySelectorAll('[data-ui=part-does] li .link')], alone = [...document.querySelectorAll('nav.contents .link')];
            return ['great-grey-owl', 'graphite'].map(t => { R.dataset.theme = t; return [inside, alone].map(L => [L.length > 2, ...new Set(L.map(x => getComputedStyle(x).textDecorationLine))]); })""")
        self.assertEqual(lines, [[[True, 'none'], [True, 'none']], [[True, 'underline'], [True, 'none']]])

    def test_the_topic_colours_says_what_the_green_is_for(self):
        """For what is finished, and for what is healthy. For nothing else."""
        page = (design_system.HOME / 'index.html').read_text()
        row = re.search(r'<h3 class="of">(What is finished[^<]*)<span>(.*?)</span></h3><div class="swatches">(.*?)</div>', page)
        self.assertTrue(row, 'the topic Colours has no row "What is finished"')
        self.assertRegex(row[1] + row[2], r'(?i)\bhealthy\b')
        self.assertRegex(row[2], r'^Green, and only for th(?:is|ese)\b.*The same in every theme\.$')
        self.assertEqual(re.findall(r'data-id="([\w-]+)"', row[3]), ['done'])

    def test_loom_css_says_what_the_green_is_for(self):
        """Whoever copies the file has only what it says itself."""
        says = [c for c in re.findall(r'/\*.*?\*/', (design_system.HOME / 'loom.css').read_text(), re.S) if re.search(r'\bgreen is only\b', c, re.I)]
        self.assertEqual(len(says), 1, 'loom.css says %d times what green is only for' % len(says))
        self.assertRegex(says[0], r'(?is)finished.*healthy|healthy.*finished')

    def test_every_circle_in_the_page_is_the_one_that_state_js_gives(self):
        """They are written out in the examples and in the texts to copy, so a change of state.js would leave them behind."""
        text = html.unescape((design_system.HOME / 'index.html').read_text())
        written = [re.sub(r' (?:x|y|aria-hidden)="[^"]*"', '', svg, count=3) for svg in re.findall(r'<svg class="state".*?</svg>', text, re.S)]
        self.assertGreater(len(written), 40)
        self.page()
        for svg in sorted(set(written)):
            state, size = re.search(r'data-state="(\w+)" width="(\d+)"', svg).groups()
            with self.subTest(state=state, size=size):
                self.assertEqual(svg, self.browser.run('return window.loomState.of(...given)', state, int(size)))

    def test_without_its_script_a_press_shows_the_state_at_once(self):
        text, n = re.subn(r'<script defer src="state\.js"></script>\n(?=<|$)', '', (design_system.HOME / 'index.html').read_text())
        self.assertTrue(n, 'the page does not load state.js')
        page = self.folder / 'without-state-js.html'
        page.write_text(text.replace('<head>', '<head><base href="%s/">' % design_system.HOME.as_uri(), 1))
        self.browser.open(page.as_uri(), 1280)
        was = self.browser.run(CIRCLE + """if (window.loomState) throw 'state.js is there'; const all = () => [...document.querySelectorAll('#turning>*')].map(e => { const c = e.matches('svg') ? e : e.querySelector('svg'); return {...says(c), ...shape(c), word: e.matches('svg') ? null : e.textContent, high: box(e).bottom - box(e).top}; });
            const first = all().map(x => x.high); return given.map(s => { document.querySelector(`#states [data-id=${s}]`).click(); return [all(), first]; })""", *STATES)
        for state, (now, first) in zip(STATES, was, strict=True):
            with self.subTest(state=state):
                self.assertEqual([x['high'] for x in now], first, 'the size of the four forms')
                self.assertEqual([x['word'] for x in now], [None, None, STATES[state][0], STATES[state][0]])
                for one in now:
                    self.is_state(one, state)

    def whole(self, find):
        """The circles as they stand in the text of the page, seen on a page without any script."""
        text = re.sub(r'<script\b.*?</script>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        part = re.search(find, text, re.S)
        self.assertTrue(part, 'the page has no such part')
        page = self.product('without-a-script', ''.join(re.findall(r'<svg\b[^>]*\bclass="state"[^>]*>.*?</svg>', part[0], re.S)))
        self.browser.open(page, 1280)
        return self.browser.run(CIRCLE + "return [...document.querySelectorAll('svg.state')].map(e => ({...shape(e), ...says(e)}))")

    def test_all_of_them_are_shown_also_without_a_script(self):
        was = self.whole(r'<section class="topic"[^>]*>\s*<h2>%s</h2>.*?<div class="texts">' % self.TITLE)
        self.assertEqual({w['state'] for w in was}, set(STATES))
        for one in was:
            with self.subTest(state=one['state']):
                self.is_state(one, one['state'])
                self.assertEqual((one['role'], one['label']), ('img', STATES[one['state']][0]))

    def test_a_table_shows_the_three_forms_of_each_state(self):
        """In the text of the page, so it is there without a script. A line for each state: the circle, with its word, and with its word in colour."""
        text = re.sub(r'<script\b.*?</script>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        part = re.search(r'<section class="topic"[^>]*>\s*<h2>%s</h2>.*?<div class="texts">' % self.TITLE, text, re.S)[0]
        table = re.search(r'<table\b.*?</table>', part, re.S)
        self.assertTrue(table, 'the part has no table')
        self.browser.open(self.product('forms', table[0]), 1280)
        rows = self.browser.run(CIRCLE + """return [...document.querySelectorAll('tr')].filter(r => r.querySelector('svg.state')).map(r => [...r.querySelectorAll('svg.state')].map(e => { const s = e.closest('.standing');
            return {...shape(e), ...says(e), seen: there(e), form: s ? s.dataset.in || 'word' : 'alone', word: s && s.querySelector(':scope>span').textContent}; }))""")
        self.assertEqual([r[0]['state'] for r in rows], list(STATES))
        for row, (state, (name, *_)) in zip(rows, STATES.items(), strict=True):
            with self.subTest(state=state):
                self.assertEqual([(c['form'], c['word'], c['width'], c['seen']) for c in row], [('alone', None, 20, True), ('word', name, 18, True), ('colour', name, 18, True)])
                for one in row:
                    self.is_state(one, state)

    def test_a_press_also_turns_the_forms_with_a_word(self):
        """Both stand in the row of the circle that turns. The table shows each state all the time, so it stays."""
        id = self.topic()
        look = CIRCLE + """const top = document.getElementById(given[0]).querySelector('.shown'), all = [...top.querySelectorAll('svg.state')];
            return {row: all.filter(e => e.closest('#turning')).map(e => { const s = e.closest('.standing'); return [s ? s.dataset.in || 'word' : 'alone', e.dataset.state, s && s.querySelector(':scope>span').textContent]; }),
              others: all.filter(e => !e.closest('#turning')).map(e => [e.dataset.state, e.closest('.standing')?.textContent])}"""
        first = self.browser.run(look, id)['others']
        for state in ('done', 'you', 'planned', 'error', 'stopped', 'unknown', 'work'):
            with self.subTest(state=state):
                self.press_on('#states [data-id=%s]' % state)
                time.sleep(.6)
                was = self.browser.run(look, id)
                word = STATES[state][0]
                self.assertEqual({tuple(x) for x in was['row']}, {('alone', state, None), ('word', state, word), ('colour', state, word)})
                self.assertEqual(was['others'], first)

    def test_a_press_on_each_word_turns_it(self):
        """With the mouse, and with the keyboard. It is seen to move."""
        id = self.topic()
        find = """const top = document.getElementById(given[0]).querySelector('.shown'), word = e => (e.textContent.trim() || e.getAttribute('aria-label') || e.querySelector('[aria-label]')?.getAttribute('aria-label') || '');
            const button = [...top.querySelectorAll('button,[role=button],[role=radio]')].find(e => word(e) === given[1]); """
        for how in ('mouse', 'keyboard'):
            for n, state in enumerate(('done', 'planned', 'work', 'you', 'error', 'stopped', 'unknown', 'done')):
                word = STATES[state][0]
                with self.subTest(how=how, state=state):
                    at = self.browser.run(CIRCLE + find + """if (!button) return null; button.scrollIntoView({block: 'center', behavior: 'instant'}); if (given[2] === 'keyboard') button.focus();
                        const L = [...top.querySelectorAll('svg.state')]; window.watched = {L, was: L.map(e => e.dataset.state), saw: L.map(() => new Set())};
                        const go = () => { if (window.watched?.L !== L) return; L.forEach((e, i) => window.watched.saw[i].add(JSON.stringify(shape(e)))); requestAnimationFrame(go); }; go();
                        const r = button.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, document.activeElement === button]""", id, word, how)
                    self.assertTrue(at, 'nothing to press says "%s"' % word)
                    if how == 'mouse':
                        self.browser.press(*at[:2])
                    else:
                        self.assertTrue(at[2], 'the keyboard does not reach it')
                        # A space, as it is typed: a button and a radio both take it.
                        for does in ('keyDown', 'keyUp'):
                            self.browser.send('Input.dispatchKeyEvent', type=does, key=' ', code='Space', windowsVirtualKeyCode=32, **({'text': ' '} if does == 'keyDown' else {}))
                    was = self.browser.run(CIRCLE + """return new Promise(done => setTimeout(done, 700)).then(() => { const {L, was, saw} = window.watched; window.watched = null;
                        return L.map((e, i) => ({before: was[i], seen: saw[i].size, ...says(e), ...shape(e)})).filter(e => e.before !== e.state); })""")
                    if n:  # Before the first press it may stand in any state.
                        self.assertTrue(was, 'no circle has turned')
                    for one in was:
                        self.is_state(one, state)
                        self.assertEqual(one['label'], word)
                        self.assertGreaterEqual(one['seen'], 4, 'it changed without a movement')

    def test_everything_has_its_place(self):
        for width in (1280, 390):
            with self.subTest(width=width):
                id = self.topic(width)
                self.assertEqual(self.browser.run(SEEN + "return bad(document.getElementById(given[0]).querySelector('.shown'))", id), [])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheCircleOnAShape(Circles):
    """loomState.mark, on a small drawing that is built as Mermaid builds one. test_diagrams.py tries it on what Mermaid itself draws."""
    SHAPES = {'box': '<rect x="-60" y="-25" width="120" height="50" rx="10"/>', 'diamond': '<polygon points="0,-70 70,0 0,70 -70,0"/>',
              'hexagon': '<polygon points="-50,-30 50,-30 75,0 50,30 -50,30 -75,0"/>', 'circle': '<circle r="45"/>', 'pill': '<rect x="-60" y="-20" width="120" height="40" rx="20"/>'}
    DRAW = CIRCLE + """const draw = L => '<svg class="mermaid" width="900" height="400">' + L.map(([kind, inside], n) => `<g transform="translate(${100 + n * 170} 100)"><g class="${kind} done">${inside}</g></g>`).join('') + '</svg>';
        /* How far the middle of the circle is from the line around the shape, and from the upper right corner of the square around it. */
        const lies = g => { const c = g.nextElementSibling; if (!c?.matches('svg.state')) return null; const f = g.firstElementChild, m = g.getScreenCTM(), p = place(c), x = (p.left + p.right) / 2 - m.e, y = (p.top + p.bottom) / 2 - m.f, b = f.getBBox();
          let least = 1e9; for (let i = 0, all = f.getTotalLength(); i <= 400; i++) { const q = f.getPointAtLength(all * i / 400); least = Math.min(least, Math.hypot(q.x - x, q.y - y)); }
          return {state: c.dataset.state, line: least, corner: Math.max(Math.abs(b.x + b.width - x), Math.abs(b.y - y)), wide: p.right - p.left}; };
    """

    def test_it_lies_on_the_edge_of_a_shape_without_a_corner(self):
        """So it never floats beside a diamond. On a box it is at the corner."""
        self.page()
        was = self.browser.run(self.DRAW + "document.body.innerHTML = draw(given[0].map(s => ['node', s])); window.loomState.mark(document.body); return [...document.querySelectorAll('.node')].map(lies)", list(self.SHAPES.values()))
        for shape, one in zip(self.SHAPES, was, strict=True):
            with self.subTest(shape=shape):
                self.assertIsNotNone(one, 'it has no circle')
                self.assertEqual((one['state'], one['wide']), ('done', 20))
                self.assertLess(one['line'], 8, 'how far the middle of the circle is from the line around the shape')
                if shape in ('box', 'pill'):
                    self.assertLess(one['corner'], 5, 'how far it is from the corner')

    def test_a_group_has_it_at_its_corner(self):
        self.page()
        was = self.browser.run(self.DRAW + "document.body.innerHTML = draw(['cluster', 'statediagram-cluster'].map(k => [k, given[0]])); window.loomState.mark(document.body); return [...document.querySelectorAll('.done')].map(lies)", self.SHAPES['box'])
        for one in was:
            self.assertIsNotNone(one, 'a group has no circle')
            self.assertLess(one['corner'], 5)

    def test_a_drawing_that_was_hidden_gets_it_at_the_next_call(self):
        self.page()
        was = self.browser.run(self.DRAW + """document.body.innerHTML = '<div hidden>' + draw([['node', given[0]]]) + '</div>'; const at = document.body.firstChild, count = () => document.querySelectorAll('svg.state').length;
            window.loomState.mark(at); const first = count(); at.hidden = false; window.loomState.mark(at); window.loomState.mark(at); return [first, count(), lies(document.querySelector('.node')).corner < 5]""", self.SHAPES['box'])
        self.assertEqual(was, [0, 1, True])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheStatesOfADrawing(Circles):
    """A box that is drawn by hand says how its part stands: its frame, and the circle on its corner."""
    # What the drawing "How far a work is" tells, as the plan does.
    WORK = {'Bookings': 'done', 'Calendar': 'work', 'Fees': 'you', 'Doors': 'stopped', 'Mail': 'planned'}
    BOXES = """const figs = [...document.querySelectorAll('.topic figure.diagram')].filter(f => f.querySelector('svg.drawing')).map(f => ({head: f.previousElementSibling?.textContent || '', drawings: [...f.querySelectorAll('svg.drawing')].filter(there).map(d => ({
        at: box(d), tall: d.classList.contains('tall'), label: d.getAttribute('aria-label'), circles: d.querySelectorAll('svg.state').length, words: [...d.querySelectorAll('text')].map(t => ({says: t.textContent, ...box(t)})),
        boxes: [...d.querySelectorAll('.box,.store')].map(b => ({name: b.parentNode.querySelector('.name').textContent, is: b.dataset.is || '', at: box(b), circles: [...b.parentNode.querySelectorAll('svg.state')].map(e => ({...says(e), ...shape(e), at: place(e)}))}))}))}));
        return {page: document.documentElement.scrollWidth, figs};"""

    def drawings(self, width):
        self.browser.open(self.PAGE, width)
        was = self.browser.run(CIRCLE + self.BOXES)
        self.assertLessEqual(was['page'], width, 'the page is wider than the window')
        return [(f['head'], d) for f in was['figs'] for d in f['drawings']]

    def how_far(self, width):
        found = [d for head, d in self.drawings(width) if head.startswith('How far a work is')]
        self.assertEqual(len(found), 1, 'drawings "How far a work is" in sight at %d px' % width)
        return found[0]

    def test_how_far_a_work_is_shows_all_five(self):
        for width in (1280, 390):
            with self.subTest(width=width):
                was = self.how_far(width)
                self.assertEqual(was['tall'], width == 390)
                self.assertEqual({b['name']: b['is'] for b in was['boxes']}, self.WORK)

    def test_somebody_who_cannot_see_it_hears_that_the_doors_are_stopped(self):
        self.assertRegex(self.how_far(1280)['label'], r'(?i)\bdoors\b[^,.]*\bstopped\b')

    def test_each_box_with_a_state_has_its_circle_and_no_other_box_has_one(self):
        """In every drawing by hand on the page. What a drawing is about, what is outside, and a plain box have none."""
        for width in (1280, 390):
            seen = set()
            for head, drawing in self.drawings(width):
                for one in drawing['boxes']:
                    with self.subTest(width=width, drawing=head, box=one['name']):
                        state = one['is'] if one['is'] in IN_A_DIAGRAM else None
                        self.assertEqual([c['state'] for c in one['circles']], [state] if state else [])
                        for circle in one['circles']:
                            self.is_state(circle, state)
                            self.assertEqual((circle['role'], circle['label']), ('img', STATES[state][0]))
                            seen.add(state)
                self.assertEqual(drawing['circles'], sum(len(b['circles']) for b in drawing['boxes']), 'circles that belong to no box: ' + head)
            self.assertEqual(seen, set(IN_A_DIAGRAM), 'at %d px' % width)

    def test_the_circle_sits_on_the_upper_right_corner_and_covers_no_word(self):
        """20 px large, whole, and no word of the drawing lies below it."""
        for width in (1280, 390):
            was = self.how_far(width)
            for one in was['boxes']:
                with self.subTest(width=width, box=one['name']):
                    self.assertEqual(len(one['circles']), 1)
                    circle, at = one['circles'][0], one['circles'][0]['at']
                    self.assertAlmostEqual(circle['width'], 20, delta=.1)
                    self.assertAlmostEqual(circle['height'], 20, delta=.1)
                    # The corner is round, so the middle of the circle may lie a little inside of it.
                    self.assertAlmostEqual((at['left'] + at['right']) / 2, one['at']['right'], delta=5)
                    self.assertAlmostEqual((at['top'] + at['bottom']) / 2, one['at']['top'], delta=5)
                    for side, sign in (('left', 1), ('top', 1), ('right', -1), ('bottom', -1)):
                        self.assertGreaterEqual(sign * (at[side] - was['at'][side]), -.1, 'the drawing cuts it: ' + side)
                    self.assertEqual([w['says'] for w in was['words'] if w['left'] < at['right'] and w['right'] > at['left'] and w['top'] < at['bottom'] and w['bottom'] > at['top']], [])

    def test_the_circles_stand_in_the_text_of_the_page(self):
        """Whole, so they show without a script."""
        text = re.sub(r'<script\b.*?</script>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        figure = re.search(r'<h3 class="of">How far a work is.*?</figure>', text, re.S)[0]
        self.browser.open(self.product('drawn', figure), 1280)
        was = self.browser.run(CIRCLE + "return [...document.querySelectorAll('svg.state')].map(e => ({...shape(e), ...says(e)}))")
        self.assertEqual(sorted(w['state'] for w in was), sorted([*IN_A_DIAGRAM] * 2), 'one for each box, in the wide form and in the tall one')
        for one in was:
            self.is_state(one, one['state'])

    def test_the_frame_of_what_is_stopped_and_of_what_is_finished(self):
        """In every form. Stopped is strong and dark, and finished looks like a plain box."""
        shapes = ('<rect class="box" width="140" height="56"%s/>', '<path class="store" d="M0 8a70 8 0 0 1 140 0v46a70 8 0 0 1-140 0z"%s/>')
        body = ''.join('<g data-what="%s">%s<text class="name" x="70" y="25">Name</text><text class="more" x="70" y="42">more</text></g>' % (mark, shape % (' data-is="%s"' % mark if mark else '')) for shape in shapes for mark in ('', 'stopped', 'done'))
        self.browser.open(self.product('frames', '<figure class="diagram"><svg class="drawing" width="300" height="100" viewBox="0 0 300 100">%s</svg></figure>' % body), 1280)
        for form, was in self.browser.run(SEEN + """return inEveryForm(() => { const S = getComputedStyle; return {dark: named('ink-2'), looks: [...document.querySelectorAll('[data-what]')].map(g => { const [s, name, more] = [...g.children].map(e => S(e));
                return [g.dataset.what, {frame: paint(s.stroke), wide: parseFloat(s.strokeWidth), dash: s.strokeDasharray, ground: paint(s.fill), name: [paint(name.fill), name.fontWeight], more: paint(more.fill)}]; })}; })""").items():
            for kind, looks in (('box', was['looks'][:3]), ('store', was['looks'][3:])):
                looks = dict(looks)
                with self.subTest(form=form, kind=kind, state='stopped'):
                    self.assertEqual(looks['stopped'], {**looks[''], 'frame': was['dark'], 'wide': 2})
                    self.assertNotEqual(looks['stopped']['frame'], looks['']['frame'])
                with self.subTest(form=form, kind=kind, state='done'):
                    self.assertEqual(looks['done'], looks[''])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheMapOfCards(Circles):
    """The map of cards in the part "Diagram": each card says its state, and on a phone a switch shows the cards as a list."""
    ON_PAGE = '#diagram .shown .diagram .map'
    # The widths of a window with the switch, and those without it.
    SWITCH, NO_SWITCH = (360, 390, 820), (821, 1280)
    LOOK = CIRCLE + """
        /* An arrow that runs straight down has no width. */
        const drawn = e => { if (!e.getClientRects().length) return false; for (; e; e = e.parentElement) { const s = getComputedStyle(e); if (s.visibility !== 'visible' || +s.opacity === 0) return false; } return true; };
        const lines = L => L.filter(there).map(e => e.textContent.trim());
        const looks = map => { const forms = map.previousElementSibling?.matches('.forms') ? map.previousElementSibling : null, group = forms?.querySelector('.modes');
          return {page: document.documentElement.scrollWidth, map: box(map), bad: [...bad(map), ...(group && there(group) ? bad(forms) : [])],
            switch: !group ? null : {there: there(group), role: group.getAttribute('role'), label: group.getAttribute('aria-label'), ...box(group),
              picks: [...group.children].map(e => ({says: e.textContent.trim(), role: e.getAttribute('role'), on: e.getAttribute('aria-checked')}))},
            arrows: [...map.querySelectorAll('svg .wire')].filter(drawn).map(e => e.getAttribute('d')),
            cards: [...map.querySelectorAll('.box')].map(c => { const r = c.getBoundingClientRect(), hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
              return {id: c.id, name: c.querySelector('.name').textContent, after: (c.dataset.after || '').split(' ').filter(Boolean), at: box(c), needs: lines([...c.querySelectorAll('.awaits')]), says: lines([...c.querySelectorAll('.more:not(.awaits)')])}; })}; };
        const maps = [...document.querySelectorAll(given[0])]; if (!maps.length) throw 'there is no map of cards';
    """

    def looks(self, find=ON_PAGE, n=0):
        return self.browser.run(self.LOOK + 'return looks(maps[given[1]])', find, n)

    def test_a_long_word_is_cut_inside_of_its_card(self):
        """With dots. It makes neither the card nor the page wider."""
        for width in (360, 390, 1280):
            self.browser.open(self.PAGE, width)
            for form in ('map', 'list'):
                was = self.browser.run(self.LOOK + """const map = maps[0], card = map.querySelector('#part-2'), first = box(card), e = card.querySelector('.standing'); map.dataset.form = given[1]; window.loomState.set(e, 'you', 'Waits for an agent of another part, and for that very long word Donaudampfschifffahrtsgesellschaftskapitaen');
                    const word = e.lastElementChild, S = getComputedStyle(card); return {wider: document.documentElement.scrollWidth - document.documentElement.clientWidth, room: box(card).right - parseFloat(S.paddingRight) - box(e).right, cut: word.scrollWidth > word.clientWidth, dots: getComputedStyle(word).textOverflow, high: box(e).bottom - box(e).top}""", self.ON_PAGE, form)
                with self.subTest(width=width, form=form):
                    self.assertEqual((was['wider'], was['cut'], was['dots'], was['high']), (0, True, 'ellipsis', 26))
                    self.assertGreaterEqual(was['room'], 0, 'the word runs out of the card')

    def is_map(self, was, switch=True):
        """The cards beside each other with an arrow from each to the ones that come after it, and nothing that belongs to the list."""
        self.assertEqual(len(was['arrows']), sum(len(c['after']) for c in was['cards']), 'arrows')
        self.assertEqual([c['name'] for c in was['cards'] if c['needs']], [], 'cards that say on the map what they need')
        tops = [round(c['at']['top']) for c in was['cards']]
        if was['page'] > 360:  # There two cards of the example have no room beside each other, today neither.
            self.assertLess(len(set(tops)), len(tops), 'no two cards stand beside each other')
        self.is_whole(was, 'Map' if switch else None)

    def is_list(self, was):
        """The cards below one another in their order, over the whole width, without an arrow."""
        self.assertEqual(was['arrows'], [], 'arrows in the list')
        for one, after in zip(was['cards'], was['cards'][1:]):
            self.assertLessEqual(one['at']['bottom'], after['at']['top'], '"%s" does not stand below "%s"' % (after['name'], one['name']))
        for one in was['cards']:
            self.assertAlmostEqual(one['at']['left'], was['map']['left'], delta=1, msg='"%s" does not begin at the left edge' % one['name'])
            self.assertAlmostEqual(one['at']['right'], was['map']['right'], delta=1, msg='"%s" does not go to the right edge' % one['name'])
            self.assertEqual(len(one['needs']), 1 if one['after'] else 0, 'how often "%s" says what it needs' % one['name'])
        self.is_whole(was, 'List')

    def is_whole(self, was, picked):
        """Nothing is cut, and the switch says what is shown. Where nothing is picked, there is no switch."""
        self.assertEqual(was['bad'], [])
        self.assertEqual(bool(was['switch'] and was['switch']['there']), picked is not None, 'whether there is a switch')
        if picked:
            self.assertEqual([p['says'] for p in was['switch']['picks'] if p['on'] == 'true'], [picked], 'what the switch says')
            self.assertLessEqual(was['switch']['bottom'], was['map']['top'], 'the switch does not stand above the map')

    def pick(self, word, how='mouse', find=ON_PAGE, n=0):
        """Presses "Map" or "List" as a person does. The keyboard has to be on the switch already."""
        at = self.browser.run(self.LOOK + """const above = maps[given[1]].previousElementSibling, one = above?.matches('.forms') && [...above.querySelectorAll('[role=radio]')].find(e => e.textContent.trim() === given[2] && there(e)); if (!one) return null;
            one.scrollIntoView({block: 'center', behavior: 'instant'}); if (given[3] === 'space') one.focus(); const r = one.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]""", find, n, word, how)
        self.assertTrue(at, 'the map has no switch with "%s"' % word)
        if how == 'mouse':
            self.browser.press(*at)
        elif how == 'finger':
            self.browser.finger('touchStart', *at)
            self.browser.finger('touchEnd')
            time.sleep(.6)
        else:
            for does in ('keyDown', 'keyUp'):
                self.browser.send('Input.dispatchKeyEvent', type=does, key=' ', code='Space', windowsVirtualKeyCode=32, **({'text': ' '} if does == 'keyDown' else {}))
        # The arrows are drawn again when the cards have moved.
        self.browser.run('return new Promise(done => setTimeout(done, 200))')

    # ---- the switch, on the page

    def test_up_to_820_px_there_is_a_switch_and_it_begins_with_the_map(self):
        for width in self.SWITCH:
            with self.subTest(width=width):
                self.browser.open(self.PAGE, width)
                was = self.looks()
                self.assertTrue(was['switch'], 'no switch stands before the map')
                self.assertEqual((was['switch']['role'], [(p['role'], p['says']) for p in was['switch']['picks']]), ('radiogroup', [('radio', 'Map'), ('radio', 'List')]))
                self.assertEqual(was['switch']['label'], 'How the map is shown')
                self.is_map(was)

    def test_above_820_px_there_is_no_switch_and_always_the_map(self):
        """Guard: the map of today stays."""
        for width in self.NO_SWITCH:
            with self.subTest(width=width):
                self.browser.open(self.PAGE, width)
                self.is_map(self.looks(), switch=False)

    def test_list_and_map_again(self):
        """With the mouse, with a finger and with a space. A second press changes nothing, and "Map" is as it was before, to the last arrow."""
        for width in self.SWITCH:
            for how in ('mouse', 'finger', 'space'):
                with self.subTest(width=width, how=how):
                    self.browser.open(self.PAGE, width, how == 'finger')
                    before = self.looks()
                    for word in ('List', 'List', 'Map', 'Map'):
                        self.pick(word, how)
                        was = self.looks()
                        self.is_list(was) if word == 'List' else self.is_map(was)
                    # Where the page is scrolled to does not matter.
                    lies = lambda w: [(c['id'], [round(c['at'][s] - w['map'][s], 1) for s in ('left', 'top', 'right')], c['says']) for c in w['cards']]
                    self.assertEqual((was['arrows'], lies(was)), (before['arrows'], lies(before)))

    def test_the_arrows_of_the_keyboard_pick_too(self):
        """From the last button before the switch, the key Tab leads to it."""
        self.browser.open(self.PAGE, 390)
        self.assertTrue(self.browser.run(self.LOOK + """const forms = maps[0].previousElementSibling; if (!forms?.matches('.forms')) return false;
            forms.insertAdjacentHTML('beforebegin', '<button id="before">x</button>'); document.getElementById('before').focus(); return true""", self.ON_PAGE), 'no switch stands before the map')
        self.browser.key('Tab')
        self.assertEqual(self.browser.run('return document.activeElement.textContent.trim()'), 'Map')
        self.browser.run("document.getElementById('before').remove()")
        for key, holds in (('ArrowRight', self.is_list), ('ArrowLeft', self.is_map), ('ArrowDown', self.is_list)):
            with self.subTest(key=key):
                self.browser.key(key)
                self.browser.run('return new Promise(done => setTimeout(done, 200))')
                holds(self.looks())

    def test_each_card_of_the_list_says_what_it_needs(self):
        """The numbers of the cards that it comes after. The first one needs nothing, so it says nothing."""
        self.browser.open(self.PAGE, 390)
        self.pick('List')
        cards = self.looks()['cards']
        number = {c['id']: re.match(r'\d+', c['name'])[0] for c in cards}
        self.assertEqual({c['name']: c['needs'] for c in cards}, {c['name']: ['needs ' + ' and '.join(number[id] for id in c['after'])] if c['after'] else [] for c in cards})

    def test_the_list_does_not_stay_in_a_wider_window(self):
        """Somebody turns the phone. In the wide window there is the map, and in the narrow one the switch says what is shown."""
        self.browser.open(self.PAGE, 821)
        fresh = self.looks()
        self.browser.open(self.PAGE, 820)
        self.pick('List')
        for width in (821, 820):
            self.browser.send('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=False)
            self.browser.run('return new Promise(done => setTimeout(done, 200))')
            was = self.looks()
            if width == 821:
                self.is_map(was, switch=False)
                self.assertEqual(was['arrows'], fresh['arrows'])
            else:
                picked = [p['says'] for p in was['switch']['picks'] if p['on'] == 'true']
                self.is_list(was) if picked == ['List'] else self.is_map(was)

    def test_it_begins_with_the_map_each_time(self):
        """What was picked is not kept: not when the page is loaded again, and not when it is opened again."""
        self.browser.open(self.PAGE, 390)
        self.pick('List')
        self.is_list(self.looks())
        self.browser.send('Page.reload')
        self.browser.hear(lambda m: m.get('method') == 'Page.loadEventFired')
        self.is_map(self.looks())
        self.pick('List')
        self.browser.open(self.PAGE, 390)
        self.is_map(self.looks())

    # ---- what somebody has who copies it

    def copy(self):
        """The HTML of the map that the page gives to copy, and its script."""
        chapter = re.search(r'<section[^>]*id="diagram".*?</section>', (design_system.HOME / 'index.html').read_text(), re.S)[0]
        text = '\n'.join(t for t in (html.unescape(p) for p in re.findall(r'<pre[^>]*>(.*?)</pre>', chapter, re.S)) if 'class="map"' in t or '<script' in t)
        figure = [f for f in re.findall(r'<figure class="diagram">.*?</figure>', text, re.S) if 'class="map"' in f]
        self.assertEqual(len(figure), 1, 'maps to copy')
        return figure[0], ''.join(re.findall(r'<script>.*?</script>', text, re.S))

    def test_the_html_to_copy_is_that_of_the_page(self):
        """With the switch."""
        flat = lambda t: re.sub(r'\s+', ' ', t).replace('> ', '>').replace(' <', '<')
        text = re.sub(r'<pre\b.*?</pre>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        shown = [f for f in re.findall(r'<figure class="diagram">.*?</figure>', text, re.S) if 'class="map"' in f]
        copied = self.copy()[0]
        self.assertEqual([flat(f) for f in shown], [flat(copied)])
        self.assertIn('class="forms"', copied)

    def test_each_switch_turns_its_own_map(self):
        """Two copied maps on one page, with loom.css and the copied script alone. The one is a list, and the other one stays as it is."""
        figure, script = self.copy()
        other = re.sub(r'(\bid="|url\(#)([\w-]+)', r'\1\2-b', re.sub(r'data-after="([^"]*)"', lambda m: 'data-after="%s"' % ' '.join(i + '-b' for i in m[1].split()), figure))
        page = self.product('two-maps', figure + other + script)
        find = '.map'
        for how in ('mouse', 'finger', 'space'):
            with self.subTest(how=how):
                self.browser.open(page, 390, how == 'finger')
                for n in (0, 1):
                    self.is_map(self.looks(find, n))
                for picks in ((1, 'List'), (0, 'List'), (1, 'Map'), (0, 'Map')):
                    shown = {n: self.looks(find, n)['switch']['picks'] for n in (0, 1)}
                    self.pick(picks[1], how, find, picks[0])
                    self.assertEqual(self.looks(find, 1 - picks[0])['switch']['picks'], shown[1 - picks[0]], 'the other switch has changed, too')
                    for n in (0, 1):
                        was = self.looks(find, n)
                        [self.is_map, self.is_list]['List' in [p['says'] for p in was['switch']['picks'] if p['on'] == 'true']](was)

    def test_an_arrow_past_a_card_takes_the_outside_in_both_columns(self):
        """5 and 6 stand below two others, and need the ones above those: past 3 the way at the left is as near as the gap, and past 4 the one at the right."""
        figure, script = self.copy()
        card = lambda n, after='': '<div class="box" id="c%d" data-after="%s"><b class="name">The card %d</b></div>' % (n, after, n)
        rows = '<div>%s</div>' * 3 % (card(1) + card(2), card(3) + card(4), card(5, 'c1') + card(6, 'c2'))
        page = self.product('outside', re.sub(r'(<div class="map">\s*<svg.*?</defs></svg>).*</div>\s*</figure>', lambda m: m[1] + rows + '</div></figure>', figure, flags=re.S) + script)
        self.browser.open(page, 1280)
        wires, left, right = self.browser.run("""const box = id => document.getElementById(id).getBoundingClientRect(); return [[...document.querySelectorAll('.map .wire')].map(w => { const r = w.getBoundingClientRect(); return [r.left, r.right] }), box('c3').left, box('c4').right]""")
        self.assertEqual(len(wires), 2)
        self.assertLess(min(w[0] for w in wires), left, 'at the left')
        self.assertGreater(max(w[1] for w in wires), right, 'at the right')

    # ---- loom.css, with cards of somebody else

    def of_a_product(self, form):
        """A map without a script, with cards of each kind, many in a row, and a name that is longer than a phone is wide."""
        card = lambda tag, id, after, name, mark='': '<%s class="box" id="%s"%s%s><b class="name">%s</b><span class="more">2 of 5 pieces</span>%s</%s>' % (
            tag, id, ' data-after="%s"' % after if after else '', mark, name, '<span class="more awaits">needs %s</span>' % after if after else '', tag.split()[0])
        rows = [[card('a href="#"', '1', '', 'Bookings', ' data-is="done"')],
                [card('button type="button"', '2', '1', 'Calendar', ' data-is="work"'), card('div', '3', '1', 'Mail', ' data-is="you"'), card('a href="#"', '4', '1', 'Fees', ' data-is="stopped"'), card('div', '5', '1', 'Laundry', ' data-is="planned"')],
                [card('div', '6', '2 3', 'The keys, the doors and the lights of the whole house and of the yard')]]
        picks = ''.join('<button class="mode" role="radio" aria-checked="%s">%s</button>' % (str((word == 'List') == (form == 'list')).lower(), word) for word in ('Map', 'List'))
        return ('<div class="sheet"><figure class="diagram"><div class="forms"><div class="modes" role="radiogroup" aria-label="How the map is shown">%s</div></div><div class="map"%s><svg><path class="wire" d="M0 0V40H40"/></svg>%s</div></figure></div>'
                % (picks, ' data-form="%s"' % form if form else '', ''.join('<div>%s</div>' % ''.join(row) for row in rows)))

    def test_the_list_needs_loom_css_alone(self):
        """data-form="list" says it. A link and a button are as wide as every other card."""
        page = self.product('listed', self.of_a_product('list'))
        for width in self.SWITCH:
            with self.subTest(width=width):
                self.browser.open(page, width)
                self.is_list(self.looks('.map'))

    def test_a_wide_window_has_the_map_whatever_is_picked(self):
        for form in (None, 'map', 'list'):
            page = self.product('wide', self.of_a_product(form))
            for width in self.NO_SWITCH:
                with self.subTest(form=form, width=width):
                    self.browser.open(page, width)
                    was = self.looks('.map')
                    self.assertEqual(len(was['arrows']), 1)
                    self.assertEqual([c['needs'] for c in was['cards'] if c['needs']], [])
                    self.assertLess(len({round(c['at']['top']) for c in was['cards']}), len(was['cards']))
                    self.is_whole(was, None)

    def test_what_a_card_needs_can_be_read(self):
        """Guard. On the ground of each card, in every form."""
        self.browser.open(self.product('read', self.of_a_product('list')), 390)
        for form, was in self.browser.run(self.LOOK + "return inEveryForm(() => [...maps[0].querySelectorAll('.awaits')].map(e => [e.closest('.box').dataset.is || '', there(e), paint(getComputedStyle(e).color), paint(getComputedStyle(e.closest('.box')).backgroundColor)]))", '.map').items():
            for mark, shown, words, ground in was:
                with self.subTest(form=form, mark=mark):
                    self.assertTrue(shown, 'it is not shown')
                    self.assertGreaterEqual(design_system.contrast(words, ground), 4.5)

    # ---- the state of a card

    CARDS = {'Bookings': ('done', 'Shipped'), 'Calendar': ('you', 'Needs you'), 'Mail': ('work', 'Builds'), 'Fees': ('planned', 'Planned')}

    def test_each_card_has_its_state_as_a_word_in_colour_below_its_name(self):
        """On the map and in the list, and nowhere else in the card: no circle on its corner, and no second time as a plain line."""
        for width, word in ((1280, None), (390, None), (390, 'List')):
            self.browser.open(self.PAGE, width)
            if word:
                self.pick(word)
            was = self.browser.run(self.LOOK + """return [...maps[0].querySelectorAll('.box')].map(c => { const s = c.querySelector('.standing'), e = s?.querySelector(':scope>svg.state'), w = s?.querySelector(':scope>span');
                return {name: c.querySelector('.name').textContent, title: box(c.querySelector('.name')), text: words(c).map(x => x.text), circles: c.querySelectorAll('svg.state').length, many: c.querySelectorAll('.standing').length,
                  one: e && w && {in: s.dataset.in, word: w.textContent, lines: words(w)[0]?.lines, at: box(s), end: words(w)[0]?.right, next: s.previousElementSibling?.className, hushed: e.getAttribute('aria-hidden') === 'true', ...says(e), ...shape(e)}}; })""", self.ON_PAGE)
            self.assertEqual([re.sub(r'^\d+ · ', '', c['name']) for c in was], [*self.CARDS])
            for card, (state, name) in zip(was, self.CARDS.values()):
                with self.subTest(width=width, form=word or 'Map', card=card['name']):
                    self.assertEqual((card['many'], card['circles']), (1, 1), 'words with a circle, and circles, in the card')
                    one = card['one']
                    self.assertEqual((one['in'], one['word'], one['state'], one['next']), ('colour', name, state, 'name'))
                    self.is_state(one, state)
                    self.assertEqual((one['width'], one['label'], one['hushed']), (18, STATES[state][0], name == STATES[state][0]))
                    self.assertEqual(sum(name in t for t in card['text']), 1, 'how often the card says it: %s' % card['text'])
                    self.assertGreaterEqual(one['at']['top'], card['title']['bottom'] - 1, 'it does not stand below the name')
                    self.assertAlmostEqual(one['at']['left'], card['title']['left'], delta=1, msg='it does not begin where the name begins')
                    self.assertEqual(one['lines'], 1)
                    self.assertLessEqual(one['at']['right'] - one['end'], 16, 'it is wider than its word')

    def test_the_state_of_a_card_stands_in_the_text_of_the_page(self):
        """So it is there without a script."""
        text = re.sub(r'<script\b.*?</script>|<pre\b.*?</pre>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        figure = [f for f in re.findall(r'<figure class="diagram">.*?</figure>', text, re.S) if 'class="map"' in f]
        self.assertEqual(len(figure), 1)
        self.browser.open(self.product('map-alone', figure[0]), 1280)
        was = self.browser.run(CIRCLE + "return [...document.querySelectorAll('.map .box .standing svg.state')].map(e => ({...shape(e), ...says(e), seen: there(e)}))")
        self.assertEqual([(w['state'], w['seen']) for w in was], [(state, True) for state, _ in self.CARDS.values()])
        for one in was:
            self.is_state(one, one['state'])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheStepsOfAThread(Circles):
    """The part "Steps": before each step stands the circle of its state. A dropped one keeps its crossed circle."""
    # data-step, and the state of its circle. A dropped step has none.
    STEPS = {'done': 'done', 'now': 'work', 'asks': 'you', 'later': 'planned', 'dropped': None}
    LOOK = CIRCLE + """const each = from => [...from.querySelectorAll('[data-step]')].map(li => { const all = [...li.children].filter(e => e.matches('svg')), e = all[0], w = words(li.querySelector(':scope>span'))[0];
        return {step: li.dataset.step, name: w.text, many: all.length, own: !!e?.matches('svg.state'), role: e?.getAttribute('role') ?? null, label: e?.getAttribute('aria-label') ?? null, hushed: !!e?.closest('[aria-hidden=true]'), lines: e?.innerHTML,
          at: e && box(e), seen: !!e && there(e), words: {left: w.left, top: w.top, high: (w.bottom - w.top) / w.lines}, ...(e?.matches('svg.state') ? {...says(e), ...shape(e)} : {})}; }); """

    def is_step(self, was):
        """One sign, and the right one, which says the state to somebody who cannot see it."""
        state = self.STEPS[was['step']]
        self.assertEqual((was['many'], was['seen'], was['hushed'], was['role']), (1, True, False, 'img'), 'how many signs stand before the step, whether they are seen and heard')
        if not state:
            self.assertFalse(was['own'], 'a dropped step has the circle of a state')
            self.assertEqual(was['label'], 'Dropped')
            self.assertEqual(sorted(lines_of(was['lines'])), sorted(lines_of(design_system.shapes('circle-slash'))))
            return
        self.assertTrue(was['own'], 'it has no circle of a state')
        self.assertEqual((was['state'], was['label']), (state, STATES[state][0]))
        self.is_state(was, state)

    def test_each_step_has_the_circle_of_its_state(self):
        """18 px, beside the first line of its words, and it covers none."""
        for width in (1280, 390):
            self.browser.open(self.PAGE, width)
            steps = self.browser.run(self.LOOK + "return each(document.querySelector('#steps .shown'))")
            self.assertEqual({s['step'] for s in steps}, set(self.STEPS))
            for one in steps:
                with self.subTest(width=width, step=one['name']):
                    self.is_step(one)
                    at = one['at']
                    self.assertEqual((at['right'] - at['left'], at['bottom'] - at['top']), (18, 18))
                    self.assertLess(at['right'], one['words']['left'])
                    self.assertAlmostEqual((at['top'] + at['bottom']) / 2, one['words']['top'] + one['words']['high'] / 2, delta=1.5, msg='it does not stand beside the first line')
            with self.subTest(width=width):
                self.assertEqual(self.browser.run(SEEN + "return bad(document.querySelector('#steps .shown'))"), [])

    def test_its_colours_in_every_form(self):
        """The list has colours for its icons. The circle keeps its own."""
        self.browser.open(self.PAGE, 1280)
        looks = self.browser.run(CIRCLE + """const names = ['surface', 'quiet-line', 'act', 'you', 'you-edge', 'you-ink', 'ink-2', 'done', 'error', 'error-ink', 'muted']; document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important}</style>');
            return inEveryForm(() => ({is: [...document.querySelectorAll('#steps .shown svg.state')].map(e => [e.dataset.state, colours(e)]), names: Object.fromEntries(names.map(n => [n, named(n)]))}))""")
        for form, was in looks.items():
            with self.subTest(form=form):
                self.assertEqual({state for state, _ in was['is']}, set(IN_A_DIAGRAM) - {'stopped'})
                for state, one in was['is']:
                    self.assertEqual(one, [n and was['names'][n] for n in STATES[state][5]], 'the ring inside, its edge, the line, the dot of "%s"' % state)

    def test_the_circles_stand_in_the_text_of_the_page(self):
        """So they are there without a script."""
        text = re.sub(r'<script\b.*?</script>|<pre\b.*?</pre>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        part = re.search(r'<section class="topic"[^>]*id="steps".*?<div class="texts">', text, re.S)[0]
        self.browser.open(self.product('steps-alone', re.search(r'<ul class="steps">.*</ul>', part, re.S)[0]), 1280)
        steps = [s for s in self.browser.run(self.LOOK + "return each(document.body)") if s['step'] != 'dropped']  # An icon is put in by the script.
        self.assertEqual({s['step'] for s in steps}, set(self.STEPS) - {'dropped'})
        for one in steps:
            with self.subTest(step=one['name']):
                self.is_step(one)

    def test_the_html_to_copy_says_which_circle_a_step_has(self):
        """And no icon for a step any more, but for a dropped one."""
        self.browser.open(self.PAGE, 1280)
        says = self.browser.run("return document.querySelector('#steps .how pre').textContent")
        for step, state in self.STEPS.items():
            self.assertRegex(says, r'\b%s\b' % step)
            if state:
                self.assertIn('%s (%s)' % (step, state), says)
        for word in ('Finished', 'At work', 'Needs you', 'Planned', 'Dropped'):
            self.assertRegex(says, r'\b%s\b' % word)
        self.assertRegex(says, r'class="state"|loomState\.of')
        self.assertIn('circle-slash', says)
        self.assertNotRegex(says, r'circle-check|\bicon circle\b(?!-)|\(circle\)|loader|message-circle-question|\bDone\b|\bLater\b')


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheRoomOfALine(SecondUse):
    """A line of "What needs you" from 821 to 1100 px: the status below the name, the button at the right. Above and below that it is as it was."""
    # A computer, a window just wider than a phone, and a phone.
    WIDE, BETWEEN, NARROW = (1101, 1280), (821, 900, 1000, 1100), (820, 390)
    SIGN = '<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor"><circle cx="12" cy="12" r="9"/></svg>'
    LINE = '<div class="need"><div><h3>%s</h3><small>%s</small>%s</div><span class="status" data-level="%s" data-by="you">' + SIGN % (16, 16) + '<span class="phase">%s</span> <span class="cut">%s</span></span>%s</div>'
    BUTTON = '<button class="button clear">' + SIGN % (18, 18) + '%s</button>'
    # One that is short, one that waits for a review and so has a link, one that was answered, and one with a long name.
    LINES = ''.join(map(LINE.__mod__, (
        ('What does it cost?', 'Fees', '', 'need', 'Idea', 'Waits for you', BUTTON % 'Answer'),
        ('Must a neighbour say why they refuse a swap?', 'Swap a booking with a neighbour', '', 'blocked', 'Build', 'Blocked by you', '<a class="button clear" href="#">' + SIGN % (18, 18) + 'Review</a>'),
        ('Who may see the notes to the caretaker?', 'Notifications', '<span class="said">' + SIGN % (18, 18) + '<span><b>Answered</b> Only the caretaker</span></span>', 'need', 'Verify', 'Waits for you', BUTTON % 'Change'),
        ('Two tenants press Book for the same hour, and the first one gets it: what does the second one see, and who tells them about it?', 'Two tenants can book the same hour in the laundry and in the sauna', '', 'need', 'Build', 'Waits for you', BUTTON % 'Answer'))))

    def lines(self):
        """Each line of the window, from its own left upper corner."""
        return self.browser.run(SEEN + """return [...document.querySelectorAll('.need')].filter(there).map(n => { const o = box(n), at = e => { const r = box(e); return {left: r.left - o.left, right: r.right - o.left, top: r.top - o.top, bottom: r.bottom - o.top, middle: (r.top + r.bottom) / 2 - o.top}; };
            return {name: n.querySelector('h3').textContent, wide: o.right - o.left, high: o.bottom - o.top, words: at(n.querySelector(':scope>div')), status: at(n.querySelector('.status')), button: at(n.querySelector('.button')), bad: bad(n)}; })""")

    def is_between(self, one):
        words, status, button = one['words'], one['status'], one['button']
        self.assertGreaterEqual(status['top'], words['bottom'], 'the status does not stand below the words')
        self.assertAlmostEqual(status['left'], words['left'], delta=1, msg='the status does not begin where the name begins')
        self.assertLess(words['right'], button['left'], 'the button does not stand beside the words')
        self.assertLess(status['right'], button['left'])
        self.assertAlmostEqual(button['right'], one['wide'] - 28, delta=1, msg='the button does not stand at the right edge')
        self.assertAlmostEqual(button['middle'], one['high'] / 2, delta=2, msg='the button does not stand in the middle of the line')

    def is_wide(self, one):
        """Words, status and button beside each other, in columns that are 236 and 112 px wide."""
        words, status, button = one['words'], one['status'], one['button']
        for part in (words, status, button):
            self.assertAlmostEqual(part['middle'], one['high'] / 2, delta=1.5)
        self.assertEqual([round(x) for x in (words['left'], status['left'] - words['right'], button['left'] - status['left'], one['wide'] - button['right'])], [28, 20, 256, 28])

    def is_narrow(self, one):
        """The words over the whole width, and below them the status at the left and the button at the right."""
        words, status, button = one['words'], one['status'], one['button']
        self.assertEqual([round(x) for x in (words['left'], one['wide'] - words['right'], status['left'], one['wide'] - button['right'])], [16] * 4)
        self.assertGreaterEqual(min(status['top'], button['top']), words['bottom'])
        self.assertAlmostEqual(status['middle'], button['middle'], delta=1.5)

    def looks(self, address, prepare=''):
        for widths, holds in ((self.BETWEEN, self.is_between), (self.WIDE, self.is_wide), (self.NARROW, self.is_narrow)):
            for width in widths:
                self.browser.open(address, width)
                if prepare:
                    self.assertTrue(self.browser.run(prepare, self.LINES))
                lines = self.lines()
                self.assertTrue(lines, 'the page has no line of "What needs you"')
                for one in lines:
                    with self.subTest(width=width, line=one['name'][:40]):
                        self.assertEqual(one['bad'], [])
                        holds(one)
                yield width, lines

    def test_on_the_page_of_the_design_system(self):
        for _ in self.looks(self.PAGE):
            pass

    def test_lines_of_a_product(self):
        """Also an answered one, a link in place of a button, and a name of several lines."""
        for _, lines in self.looks(self.product('lines', '<section class="needs"><header><h2>4 things need you</h2></header>%s</section>' % self.LINES)):
            self.assertEqual(len(lines), 4)

    def test_on_home_the_name_has_370_px_or_more(self):
        """In the mock, where the side takes its room, and in a browser whose scrollbar takes none. The mock has its own copy of loom.css, so
        it is right only after design_system.py --copy."""
        self.browser.send('Emulation.setScrollbarsHidden', hidden=True)
        self.addCleanup(self.browser.send, 'Emulation.setScrollbarsHidden', hidden=False)
        for width, lines in self.looks((ROOT / MOCK).as_uri(), "const home = document.querySelector('.needs'); home?.insertAdjacentHTML('beforeend', given[0]); return !!home"):
            self.assertEqual(len(lines), 4)
            if width in self.BETWEEN:
                for one in lines:
                    with self.subTest(width=width, line=one['name'][:40]):
                        self.assertGreaterEqual(one['words']['right'] - one['words']['left'], 370)


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheKeyOfADiagram(SecondUse):
    """A key can also show an orange, a pale, a strong and a dashed frame, and a dashed line."""
    MARKS = {'you': 'needs you', 'planned': 'planned', 'stopped': 'stopped', 'out': 'outside of the house', 'later': 'only sometimes'}
    SET = ('blue', 'green', 'violet', 'olive', 'pink')
    KEY = '<ul class="key">%s%s</ul>' % (''.join('<li data-is="%s">%s</li>' % x for x in MARKS.items()), ''.join('<li data-colour="%s">the board</li>' % x for x in SET))
    # The same marks on a box and on an arrow that are drawn by hand.
    DRAWN = '<svg class="drawing" width="300" height="60" viewBox="0 0 300 60">%s<path class="wire" data-is="later" d="M0 50H300"/></svg>' % ''.join('<rect class="box" x="%d" y="5" width="50" height="30" data-is="%s"/>' % (5 + 60 * n, x) for n, x in enumerate(('you', 'planned', 'stopped', 'out')))

    def samples(self):
        """What stands before the words of each line of the key, as a list of rows of colours, by its mark."""
        out = {}
        for mark, *at in self.browser.run("""return [...document.querySelectorAll('.key li')].map(li => { const r = document.createRange(); r.selectNodeContents(li); const l = li.getBoundingClientRect(), w = r.getClientRects()[0];
                return [li.dataset.is || li.dataset.colour, Math.floor(l.left), Math.floor(l.top), Math.floor(w.left) - Math.floor(l.left) - 1, Math.ceil(l.height), (w.top + w.bottom) / 2 - Math.floor(l.top)]; })"""):
            out[mark] = self.pixels(*at[:4]), at[4]
        return out

    def key(self, body=None, width=1280):
        self.browser.open(self.product('key', '<div class="sheet"><figure class="diagram">%s%s</figure></div>' % (self.DRAWN, body or self.KEY)), width)

    @staticmethod
    def runs(row, colour):
        """How long each piece of a row is that has this colour."""
        return [len(x) for x in re.findall('x+', ''.join('x' if c == colour else ' ' for c in row))]

    def is_sample(self, mark, sample, like):
        rows, middle = sample
        ground, frame = like['surface'], like[mark]
        painted = [n for n, row in enumerate(rows) if set(row) != {ground}]
        self.assertTrue(painted, 'nothing stands before the words')
        top, bottom = painted[0], painted[-1]
        self.assertAlmostEqual((top + bottom + 1) / 2, middle, delta=2, msg='it does not stand beside its words')
        across = self.runs(rows[(top + bottom) // 2], frame)
        if mark == 'later':
            self.assertLessEqual(bottom - top + 1, 2, 'it is no line')
            self.assertGreaterEqual(len(self.runs(rows[top], frame)), 2, 'it is not dashed, or has not the colour of an arrow')
            return
        self.assertGreaterEqual(bottom - top + 1, 12, 'it is no box')
        edge = self.runs(rows[top], frame)
        self.assertTrue(edge, 'its frame has not the colour of such a box: %s, and not %s' % (frame, sorted({c for row in rows for c in row} - {ground})[:6]))
        if mark == 'out':
            self.assertGreaterEqual(len(edge), 2, 'its frame is not dashed')
        else:
            self.assertEqual(len(edge), 1, 'its frame has gaps')
            self.assertEqual(across, [1, 1] if mark == 'planned' else [2, 2], 'how wide its frame is, at the left and at the right')
        inside = rows[(top + bottom) // 2][[n for n, c in enumerate(rows[top]) if c != ground][0] + 6]
        self.assertIn(inside, (ground, like['list']), 'inside it has not the ground of a box')

    LIKE = SEEN + """const S = getComputedStyle, of = s => paint(S(document.querySelector(`.drawing ${s}`)).stroke);
        return {surface: named('surface'), list: named('list'), later: of('.wire'), ...Object.fromEntries(['you', 'planned', 'stopped', 'out'].map(m => [m, of(`.box[data-is=${m}]`)]))}"""

    def test_each_sample_looks_like_what_it_stands_for(self):
        """In every form: a frame in the colour of such a box, 2 px wide when it is orange or strong, and a dashed line in the colour of an arrow."""
        self.key()
        for theme, mode in FORMS:
            self.browser.run("Object.assign(document.documentElement.dataset, {theme: given[0], mode: given[1]})", theme, mode)
            like, samples = self.browser.run(self.LIKE), self.samples()
            for mark in self.MARKS:
                with self.subTest(form=theme + ' ' + mode, mark=mark):
                    self.is_sample(mark, samples[mark], like)

    def test_no_two_samples_look_the_same(self):
        """The five new ones, and the five colours."""
        self.key()
        looks = {}
        for mark, (rows, _) in self.samples().items():
            looks.setdefault(json.dumps([row[:20] for row in rows]), []).append(mark)
        self.assertEqual([same for same in looks.values() if len(same) > 1], [])
        self.assertEqual(len(looks), 10)

    def test_a_sample_beside_long_words_on_a_phone(self):
        """It is as large as beside a short word, and nothing sticks out."""
        long = 'what somebody outside of the house looks after, and what we therefore cannot change by ourselves'
        self.key(width=390)
        short = self.samples()
        self.key(re.sub(r'(<li data-is="\w+">)[^<]*', r'\1' + long, self.KEY), 390)
        self.assertEqual(self.browser.run(SEEN + "return bad(document.querySelector('.key'))"), [])
        size = lambda rows: (sum(set(row) != {rows[0][0]} for row in rows), sum(len(set(c)) > 1 for c in zip(*rows)))
        after = self.samples()
        for mark in self.MARKS:
            with self.subTest(mark=mark):
                self.assertGreater(min(size(short[mark][0])), 0, 'nothing stands before the words')
                self.assertEqual(size(after[mark][0]), size(short[mark][0]), 'how high and how wide it is')

    def test_the_text_to_copy_has_a_key_with_each(self):
        self.browser.open(self.PAGE, 1280)
        copied = '\n'.join(self.browser.run("return [...document.querySelectorAll('#diagram .how pre')].map(e => e.textContent)"))
        keys = ''.join(re.findall(r'<ul class="key">.*?</ul>', copied, re.S))
        for mark in ('planned', 'stopped'):
            self.assertIn('<li data-is="%s">%s</li>' % (mark, mark), keys)
        self.assertEqual({mark for mark, says in re.findall(r'<li data-is="(\w+)">([^<]*)</li>', keys) if says.strip()}, set(self.MARKS))

    def test_the_example_with_the_set_of_colours_shows_no_states(self):
        """Guard. As the page says it."""
        page = re.sub(r'<pre\b.*?</pre>', '', (design_system.HOME / 'index.html').read_text(), flags=re.S)
        coloured = [f for f in re.findall(r'<figure class="diagram">.*?</figure>', page, re.S) if 'data-colour=' in f]
        self.assertTrue(coloured)
        for figure in coloured:
            self.assertNotRegex(figure, r'class="state"|data-is="(?:planned|work|you|stopped|done)"')


class TheFreeIcons(unittest.TestCase):
    """Only the steps had "circle" and "circle-check". They have the circle of a state now, so both are free."""

    def setUp(self):
        self.page = (design_system.HOME / 'index.html').read_text()
        part = re.search(r'<section class="topic" id="icons".*?</section>', self.page, re.S)[0]
        self.groups = {title: re.findall(r'<li data-ui="icon" data-id="([\w-]+)">.*?</b>(?:<small>(.*?)</small>)?</li>', body, re.S) for title, body in re.findall(r'<h3 class="of">(.*?)</h3>(.*?)</div>', part, re.S)}
        self.free = [icons for title, icons in self.groups.items() if title.startswith('Free.')][0]

    def test_circle_and_circle_check_are_among_the_free_ones(self):
        """Without a meaning, once, and in the order of the letters."""
        for name in ('circle', 'circle-check'):
            with self.subTest(icon=name):
                self.assertEqual([(title.split('.')[0], means) for title, icons in self.groups.items() for icon, means in icons if icon == name], [('Free', '')])
        names = [name for name, _ in self.free]
        self.assertEqual(names, sorted(names))

    def test_a_free_icon_stands_nowhere_else_on_the_page(self):
        used = re.findall(r'data-icon="([\w-]+)"', self.page) + re.findall(r'\(icon ([\w-]+)', self.page)
        self.assertEqual([name for name, _ in self.free + [('circle', ''), ('circle-check', '')] if used.count(name) > 1], [])


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheSentences(OnThePage):
    """What the parts Diagram, Mermaid, Steps and "What needs you" say about the open looks, word for word as the person approved it. "State circle" has its own test above."""
    NEW = {
        ('diagram', 'looks'): ['A box with a strong dark frame is stopped, and does not wait for the person.', 'A box with a state has its circle on the upper right corner.'],
        ('diagram', 'behaves'): ['Where no word says what an orange, a pale, a strong or a dashed look means, a key below the diagram does.',
                                 'An arrow that passes other cards takes the nearest gap. It goes around the outside when that is as near, or when it crosses fewer arrows there.',
                                 'On a phone a map of cards has a switch above it. "Map" shows the arrows. "List" shows the cards below one another, and each says what it needs. It begins with "Map" each time the page opens.',
                                 'A diagram that takes the set of colours shows no states.'],
        ('mermaid', 'looks'): ['A decision is a diamond. A flow begins with a dot and ends with a ring, and an end with a name has a box with that name before the ring.',
                               'and :::planned that it is planned. :::work says that it is at work, :::stopped that it is stopped, and :::done that it is finished. These three, :::you and :::planned also give the circle of the state.',
                               'In a document a key is a sentence below the diagram.'],
        ('mermaid', 'advice'): ['Ask with a few words, because a diamond grows with them.'],
        ('steps', 'looks'): ['Each step has the circle of its state. A dropped one has a crossed circle.'],
        ('needs', 'looks'): ['Up to 1100 px the status of a line stands below its words, and on a phone the button, too.'],
    }
    GONE = ['Each step has the icon of how it stands', 'They are those of the status, but for done and later', 'On a phone the status and the button of a line stand below its words.']

    def says(self, topic, part):
        return self.browser.run("return [...document.querySelectorAll(`#${given[0]} [data-ui=part-${given[1]}] li`)].map(e => e.textContent.replace(/\\s+/g, ' ').trim())", topic, part)

    def test_each_one_stands_in_its_part_once(self):
        self.browser.open(self.PAGE, 1280)
        for (topic, part), sentences in self.NEW.items():
            says = ' '.join(self.says(topic, part))
            for sentence in sentences:
                with self.subTest(topic=topic, part=part, sentence=sentence):
                    self.assertEqual(says.count(sentence), 1)

    def test_what_they_replace_is_gone(self):
        self.browser.open(self.PAGE, 1280)
        page = self.browser.run("return document.body.textContent.replace(/\\s+/g, ' ')")
        for sentence in self.GONE:
            with self.subTest(sentence=sentence):
                self.assertNotIn(sentence, page)

    def test_the_marks_stand_as_code(self):
        """As the marks that were there before."""
        self.browser.open(self.PAGE, 1280)
        code = self.browser.run("return [...document.querySelectorAll('#mermaid [data-ui=part-looks] code')].map(e => e.textContent)")
        self.assertEqual({':::' + state for state in IN_A_DIAGRAM} - set(code), set())


@unittest.skipUnless(chromium(), 'there is no Chromium')
class TheFifthTheme(SecondUse):
    """Graphite, the colours of OPM: neutral grey, and black for what can be pressed."""
    # Those that give it its look, as the person picked them in the mock of the OPM portal: light, dark.
    PICKED = {'ground': ('#f5f5f4', '#131314'), 'side': ('#1b1c1e', '#0c0c0d'), 'surface': ('#ffffff', '#202023'), 'cards': ('#e8e8e6', '#2a2a2e'),
              'ink': ('#18181a', '#f1f1ef'), 'muted': ('#5f6065', '#a3a3a2'), 'act': ('#26272b', '#ececea'), 'act-text': ('#26272b', '#f1f1ef')}

    def test_the_check_holds_five_themes_in_light_and_in_dark(self):
        self.assertEqual(set(design_system.forms((design_system.HOME / 'loom.css').read_text())), set(FORMS))

    def test_its_colours_are_the_ones_that_were_picked(self):
        forms = design_system.forms((design_system.HOME / 'loom.css').read_text())
        for n, mode in enumerate(('light', 'dark')):
            with self.subTest(mode=mode):
                has = forms.get(('graphite', mode), {})
                self.assertEqual({name: has.get(name, 'missing').lower() for name in self.PICKED}, {name: two[n] for name, two in self.PICKED.items()})

    def test_each_theme_has_every_name(self):
        """One that is left out would silently have the colour of Great grey owl, and the check knows only the names that it compares."""
        css = re.sub(r'/\*.*?\*/', '', (design_system.HOME / 'loom.css').read_text(), flags=re.S)
        names = {theme: {n for body in re.findall(r'\[data-theme=%s\]\s*\{([^{}]*)\}' % theme, css) for n in re.findall(r'--([\w-]+)\s*:', body)} for theme in THEMES}
        for theme in THEMES:
            with self.subTest(theme=theme):
                self.assertEqual(names['great-grey-owl'] ^ names[theme], set())

    def test_it_can_be_picked_on_the_page(self):
        """The last of five, with a press, in light and in dark."""
        self.browser.open(self.PAGE, 1280)
        self.assertEqual(self.browser.run("return [...document.querySelectorAll('#themes [role=radio]')].map(e => e.dataset.id)"), list(THEMES))
        self.press_on('#themes [data-id=graphite]')
        for n, mode in enumerate(('light', 'dark')):
            with self.subTest(mode=mode):
                self.press_on('#modes [data-id=%s]' % mode)
                was = self.browser.run(SEEN + """const e = document.querySelector('#themes [data-id=graphite]');
                    return {says: e.textContent.trim(), picked: e.getAttribute('aria-checked'), ground: paint(getComputedStyle(document.body).backgroundColor), act: named('act')}""")
                self.assertEqual(was, {'says': 'Graphite', 'picked': 'true', 'ground': self.PICKED['ground'][n], 'act': self.PICKED['act'][n]})

    def test_the_page_names_it_and_counts_right(self):
        self.browser.open(self.PAGE, 1280)
        says = self.browser.run("const all = document.body.cloneNode(true); for (const e of all.querySelectorAll('script')) e.remove(); return all.textContent.replace(/\\s+/g, ' ')")
        self.assertRegex(says, r'data-theme is one of [\w, -]*\bgraphite\b')
        for old in ('four themes', 'eight forms', 'five states'):
            with self.subTest(says=old):
                self.assertNotIn(old, says)

    def test_the_front_page_of_the_site_counts_right(self):
        self.assertNotIn('four themes', (ROOT / 'site/front.html').read_text())


class TheColours(unittest.TestCase):
    def test_each_one_is_shown(self):
        """The topic Colours has every colour that loom.css names."""
        page, css = (design_system.HOME / 'index.html').read_text(), (design_system.HOME / 'loom.css').read_text()
        names = {name for value in design_system.forms(css).values() for name in value}
        self.assertEqual(names - set(re.findall(r'data-ui="colour" data-id="([\w-]+)"', page)), set())


class TheLetters(unittest.TestCase):
    def test_the_rule_for_the_names_of_files(self):
        """Word for word, as the person approved it, and the example of a document keeps it."""
        page = (design_system.HOME / 'index.html').read_text()
        says = re.sub(r'<[^>]+>', '', page)
        self.assertIn('Code, the name of a file inside a sentence, and the filter stand in the letters that the computer has for code: --code. In a list of files, and in the head above a file, a name stands in the letters of every other text.', says)
        self.assertIn('<code>docs/rules.md</code>', page)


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
