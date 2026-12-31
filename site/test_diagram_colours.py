#!/usr/bin/env python3
"""Tests the five colours of diagrams, and that the check of the Design System guards them.

    python3 site/test_diagram_colours.py

It needs no browser and no network. test_diagrams.py looks at the drawings themselves.
"""
import itertools, math, pathlib, re, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import design_system

THEMES = ('great-grey-owl', 'tawny-owl', 'blue-green', 'forest', 'graphite')
# The five that the person said yes to, in their order: light, dark.
FIVE = {'blue': ('#0895da', '#44a5f2'), 'green': ('#30a560', '#45b570'), 'violet': ('#564291', '#7668ad'),
        'olive': ('#616201', '#7e7721'), 'pink': ('#af609a', '#d778be')}
# What an eye with weak sight for red (protan) or for green (deutan) makes of a colour: Machado and others, 2009, at full strength.
WEAK = {'red': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
        'green': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.01182, .04294, .968881))}


def seen(colour, sight=None):
    """Where a colour lies in OKLab, for full sight or for a weak one."""
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]
    if sight:
        rgb = [min(1, max(0, sum(m * c for m, c in zip(row, rgb)))) for row in WEAK[sight]]
    r, g, b = rgb
    l, m, s = (math.cbrt(x) for x in (.4122214708 * r + .5363325363 * g + .0514459929 * b, .2119034982 * r + .6806995451 * g + .1073969566 * b,
                                      .0883024619 * r + .2817188376 * g + .6299787005 * b))
    return (.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s)


def apart(a, b, sight=None):
    return 100 * math.dist(seen(a, sight), seen(b, sight))


class TheFiveColours(unittest.TestCase):
    def setUp(self):
        self.css = (design_system.HOME / 'loom.css').read_text()
        self.forms = design_system.forms(self.css)

    def each(self):
        """(theme, mode, {colour: its value}) for each form of the page."""
        for theme in THEMES:
            for i, mode in enumerate(('light', 'dark')):
                names = self.forms.get((theme, mode), {})
                self.assertEqual([n for c in FIVE for n in ('d-' + c, 'd-%s-fill' % c) if n not in names], [], 'names without a colour in %s, %s' % (theme, mode))
                yield theme, mode, i, names

    def test_they_are_the_five_that_were_approved_in_every_theme(self):
        for theme, mode, i, names in self.each():
            self.assertEqual({c: names['d-' + c].lower() for c in FIVE}, {c: v[i] for c, v in FIVE.items()}, '%s, %s' % (theme, mode))
        self.assertEqual(set(re.findall(r'--d-([a-z]+)\s*:', self.css)), set(FIVE), 'the set has five colours, not more')

    def test_the_grounds_are_the_same_in_every_theme_and_have_a_light_and_a_dark_form(self):
        grounds = {'light': set(), 'dark': set()}
        for theme, mode, i, names in self.each():
            grounds[mode].add(tuple(names['d-%s-fill' % c].lower() for c in FIVE))
        self.assertEqual((len(grounds['light']), len(grounds['dark'])), (1, 1))
        for c, light, dark in zip(FIVE, *grounds['light'], *grounds['dark']):
            self.assertNotEqual(light, dark, c)

    def test_any_two_can_be_told_apart_also_with_weak_sight_for_red_or_green(self):
        for theme, mode, i, names in self.each():
            for a, b in itertools.combinations(FIVE, 2):
                self.assertGreaterEqual(apart(names['d-' + a], names['d-' + b]), 15, '%s and %s, %s' % (a, b, mode))
                for sight in WEAK:
                    self.assertGreaterEqual(apart(names['d-' + a], names['d-' + b], sight), 8, '%s and %s with weak sight for %s, %s' % (a, b, sight, mode))

    def test_none_is_the_orange_of_what_needs_you_or_the_red_of_an_error(self):
        for theme, mode, i, names in self.each():
            for c, other in itertools.product(FIVE, ('you', 'you-line', 'you-edge', 'error')):
                self.assertGreaterEqual(apart(names['d-' + c], names[other]), 11, '%s and --%s in %s, %s' % (c, other, theme, mode))

    def test_the_topic_colours_shows_them_in_their_order_with_the_words_that_were_approved(self):
        page = (design_system.HOME / 'index.html').read_text()
        row = re.search(r'<h3 class="of">Diagrams <span>(.*?)</span></h3><div class="swatches">(.*?)</div>', page)
        self.assertTrue(row, 'the topic has no row for them')
        self.assertEqual(row[1], 'To tell things apart, in this order. Each has a line and a ground. The same in every theme.')
        self.assertEqual(re.findall(r'data-id="([\w-]+)"', row[2]), [n for c in FIVE for n in ('d-' + c, 'd-%s-fill' % c)])

    def test_their_frames_can_be_seen_and_words_can_be_read_on_their_grounds(self):
        for theme, mode, i, names in self.each():
            for c in FIVE:
                self.assertGreaterEqual(design_system.contrast(names['d-' + c], names['surface']), 2.5, '%s in %s, %s' % (c, theme, mode))
                for word in ('ink', 'ink-2'):
                    self.assertGreaterEqual(design_system.contrast(names[word], names['d-%s-fill' % c]), 4.5, '--%s on %s in %s, %s' % (word, c, theme, mode))


class TheCheck(unittest.TestCase):
    """site/design_system.py, run as the build runs it, on a copy of the project."""
    def check(self, change=lambda css: css, script_of_mermaid=lambda js: js):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            for part in ('design-system', 'mocks'):
                shutil.copytree(design_system.ROOT / part, root / part)
            (root / 'site').mkdir()
            script = shutil.copy(design_system.__file__, root / 'site')
            css = root / 'design-system' / 'loom.css'
            css.write_text(change(css.read_text()))
            look = root / 'design-system' / 'mermaid.js'
            look.write_text(script_of_mermaid(look.read_text()))
            # The copy in the mock is made new first, so that only the colour itself can be wrong.
            subprocess.run([sys.executable, script, '--copy'], capture_output=True)
            return subprocess.run([sys.executable, script], capture_output=True, text=True)

    def changed(self, name, i, value):
        """loom.css with another colour for one name: i is 0 for the light form, 1 for the dark one."""
        def change(css):
            def other(found):
                two = [found[2], found[3]]
                two[i] = value
                return '%slight-dark(%s,%s)' % (found[1], *two)
            out, n = re.subn(r'(--%s:\s*)light-dark\(\s*(#\w+)\s*,\s*(#\w+)\s*\)' % name, other, css)
            self.assertEqual(n, 1, 'loom.css gives --%s no light and dark form' % name)
            return out
        return change

    def test_it_passes_on_the_design_system_as_it_is(self):
        run = self.check()
        self.assertEqual((run.returncode, run.stderr), (0, ''))

    def test_it_stops_when_a_frame_is_too_pale(self):
        for c in FIVE:
            for i, (mode, pale) in enumerate({'light': '#fbfaf7', 'dark': '#241e18'}.items()):
                with self.subTest(colour=c, mode=mode):
                    run = self.check(self.changed('d-' + c, i, pale))
                    self.assertNotEqual(run.returncode, 0)
                    self.assertRegex(run.stderr, r'--d-%s\b(?!-)' % c)

    def test_it_stops_when_mermaid_js_uses_a_name_that_loom_css_does_not_have(self):
        # Once in the list of names that are tied to those of Mermaid, and once in a rule.
        for old, new in (("'list': 'mainBkg", "'no-such': 'mainBkg"), ('var(--act-tint)', 'var(--no-such)')):
            with self.subTest(instead_of=old):
                self.assertIn(old, (design_system.HOME / 'mermaid.js').read_text(), 'this test looks for a place that is not there any more')
                run = self.check(script_of_mermaid=lambda js: js.replace(old, new, 1))
                self.assertNotEqual(run.returncode, 0)
                self.assertRegex(run.stderr, r'--no-such\b')

    def test_it_stops_when_the_words_of_a_diagram_cannot_be_read_on_what_they_lie_on(self):
        # On --quiet stands only --ink: the words of a bar in a gantt that is finished.
        for ground, words in {'quiet': ['ink'], **dict.fromkeys(('list', 'strip', 'quiet-tint', 'act-tint', *('d-%s-fill' % c for c in FIVE)), ['ink', 'ink-2'])}.items():
            def grey(css):
                out, n = re.subn(r'(--%s:\s*)light-dark\([^)]*\)' % ground, r'\1light-dark(#808080,#808080)', css)
                self.assertGreater(n, 0, 'loom.css gives --%s no light and dark form' % ground)
                return out
            with self.subTest(ground=ground):
                run = self.check(grey)
                self.assertNotEqual(run.returncode, 0)
                for word in words:
                    self.assertRegex(run.stderr, r'--%s #\w+ is too pale on --%s ' % (word, ground))

    def test_it_stops_when_a_text_of_a_diagram_gets_a_colour_that_is_too_pale(self):
        for text in ('.diagram .key', '.diagram pre.mermaid', '.diagram .map .name', '.diagram .map .more', '.diagram .map .box[data-is=planned] .name'):
            def pale(css):
                out, n = re.subn(r'(?m)^(%s\{[^}]*?(?<![\w-])color:)[^;}]+' % re.escape(text), r'\1var(--line)', css)
                self.assertEqual(n, 1, 'loom.css gives %s no colour' % text)
                return out
            with self.subTest(text=text):
                run = self.check(pale)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn('the text %s is too pale' % text, run.stderr)

    def test_it_stops_when_nobody_wrote_down_where_a_new_text_of_a_diagram_stands(self):
        run = self.check(lambda css: css.rstrip().replace('/* loom.css: end */', '') + '\n.diagram .new{color:var(--muted)}\n')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('the text .diagram .new has a colour', run.stderr)

    def test_it_stops_when_words_cannot_be_read_on_a_ground(self):
        for c in FIVE:
            for i, mode in enumerate(('light', 'dark')):
                with self.subTest(colour=c, mode=mode):
                    run = self.check(self.changed('d-%s-fill' % c, i, '#808080'))
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn('--d-%s-fill' % c, run.stderr)


if __name__ == '__main__':
    unittest.main()
