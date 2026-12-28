#!/usr/bin/env python3
"""Tries the check of the Design System, and looks at its page in a browser.

    python3 site/test_design_system.py

It changes nothing in the repo: what is made wrong on purpose is made wrong in a copy, in a temporary folder.
The colours that a person sees are read from Chromium without a window. It is taken from CHROMIUM, from the
path, or from the folder of Playwright. Without one, those tests are skipped, and the last line says so.
The site is built when the package markdown and a clone of loom-engine are there (see README.md), else skipped.
"""
import base64, fcntl, functools, html, importlib.util, json, os, pathlib, re, select, shutil, subprocess, sys, tempfile, time, unittest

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

    def open(self, address, width, finger=False):
        if self.down:  # a test that failed did not lift it
            self.finger('touchEnd')
        self.send('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=finger)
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
        code = {'ArrowLeft': 37, 'ArrowRight': 39, 'Tab': 9}[name]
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


class TheGraphInTheCheck(OnACopy):
    """Each text of a graph can be read, and the check stops when one cannot."""

    def section(self):
        """Where the styles of the graph begin and end in loom.css."""
        found = re.search(r'/\* -{10} graph -{10} \*/(.*?)(?=/\* -{10} |\Z)', self.css, re.S)
        self.assertIsNotNone(found, 'loom.css has no section "graph"')
        return found.span(1)

    def rules(self):
        """Each rule in there that gives a text its colour: (where the rule is, where its colour is, its first selector)."""
        start, end = self.section()
        out = [(m.span(), m.span(2), m[1].split(',')[0].strip()) for m in
               re.finditer(r'(?m)^([^{}/\n][^{}\n]*)\{(?:[^{}]*;)?color:([^;}]+)[^{}]*\}', self.css[:end]) if m.start() >= start]
        self.assertTrue(out, 'no rule in the section "graph" gives a text its colour')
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
        self.stops(self.css[:end] + '.graph .is .since{color:var(--ink)}\n' + self.css[end:], r'\.graph \.is \.since')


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
    PAGE = (ROOT / 'design-system/index.html').as_uri()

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
        self.open(390, finger=True)
        for n, on in self.every():
            with on:
                now = self.read(n)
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
            const ground = e => { for (; e; e = e.parentElement) { const c = S(e).backgroundColor; if (!/, 0\\)$/.test(c)) return c; } };
            for (const d of topic.querySelectorAll('details')) d.open = true;
            for (const theme of ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest']) for (const mode of ['light', 'dark']) { R.dataset.theme = theme; R.dataset.mode = mode;
              out[theme + ' ' + mode] = {used: S(ref.querySelector('i')).backgroundColor, error: S(ref.querySelector('u')).color,
                runs: [...topic.querySelectorAll('.run')].map(e => [S(e).stroke, ground(e.closest('.area'))]), fill: [...topic.querySelectorAll('.run')].map(e => S(e).fill),
                red: [...topic.querySelectorAll('.dot[data-by=error]')].map(e => [S(e).backgroundColor, ground(e.closest('.area')), e.closest('.graph').querySelector('.marks')?.textContent.trim() || '']),
                texts: [...topic.querySelectorAll('.graph *')].filter(e => [...e.childNodes].some(c => c.nodeType === 3 && c.data.trim())).map(e => [e.className || e.localName, S(e).color, ground(e)])}; }
            return out;''')
        hexed = lambda c: '#%02x%02x%02x' % tuple(int(x) for x in re.findall(r'\d+', c)[:3])
        self.assertEqual(len(looks), 8)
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
