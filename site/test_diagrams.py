#!/usr/bin/env python3
"""Tests how diagrams look, in a real browser.

    .venv/bin/python site/test_diagrams.py

It builds the site into a folder that is thrown away, and opens the page of the Design System, the documents, and a
page that draws in a tree of its own (shadow root) with the policy of Towpath. test_diagrams.js looks at the drawings
there, and says what it saw. What is right is decided here.

It needs what site/build.py needs, the network for Mermaid, and a Chromium: the one that CHROMIUM names, or the one on
the path, or the one that Playwright keeps. Without one the tests fail, because then nothing was looked at.
"""
import contextlib, functools, http.server, io, json, os, pathlib, queue, re, shutil, subprocess, sys, tempfile, threading, unittest, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build, design_system

HERE = pathlib.Path(__file__).resolve().parent
VERSION = '13.0.0'
MERMAID = 'https://cdn.jsdelivr.net/npm/mermaid@%s/dist/mermaid.min.js' % VERSION
CHECKSUM = 'sha384-TxQHtmX41zT7+Usuq2Lc2q3Scx8O5jnvSSzQp9Gc4i6ikEsihcZ8gi3eLehP3b5F'
# What Towpath sends with its page, to the letter.
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
          "connect-src 'self'; frame-src 'self' https://vm.net:8443; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")
THEMES = ('great-grey-owl', 'tawny-owl', 'blue-green', 'forest')
# P is plain, B is what the diagram is about, N and K are outside of it.
FLOWCHART = '''flowchart TB
  N["Neighbour"]:::out -->|"asks to swap"| P
  subgraph H["The house"]
    P["Page of the house"] --> B["Bookings"]:::main
    B -->|"both agree"| C[("Calendar")]
  end
  C -.->|"a note"| K["Caretaker"]:::out
'''
PAGE = '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Test</title>%s</head><body>%s</body></html>'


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
    said, mermaid, sources = queue.Queue(), b'', []

    def do_GET(self):
        path = self.path.partition('?')[0]
        script = lambda src: '<script src="%s"></script>' % src
        if path == '/look.html':
            self.give(PAGE % ('', script('/test_diagrams.js')), 'text/html')
        elif path == '/tree.html':
            body = '<script type="application/json" id="texts">%s</script>' % json.dumps(self.sources).replace('<', '\\u003c')
            self.give(PAGE % ('<link rel="stylesheet" href="/site/design-system/loom.css">',
                              body + script('/mermaid.min.js') + script('/site/design-system/mermaid.js') + script('/test_diagrams.js')),
                      'text/html', {'Content-Security-Policy': POLICY})
        elif path == '/test_diagrams.js':
            self.give((HERE / 'test_diagrams.js').read_text(), 'text/javascript')
        elif path == '/mermaid.min.js':
            self.give(self.mermaid, 'text/javascript')
        elif path.startswith('/site/'):
            self.path = self.path[len('/site'):]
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


def look(port, computer):
    """What test_diagrams.js saw in a new browser, on a computer that is set to light or to dark."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        run = subprocess.Popen([browser(), '--headless', '--no-sandbox', '--disable-gpu', '--no-first-run', '--user-data-dir=' + profile, '--window-size=1400,1000',
                                '--blink-settings=preferredColorScheme=%d' % (computer == 'light'), 'http://127.0.0.1:%d/look.html' % port],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            return Site.said.get(timeout=240)
        except queue.Empty:
            raise RuntimeError('the browser said nothing for 240 seconds') from None
        finally:
            run.kill()
            run.wait()


def setUpModule():
    global SAW, NAMES
    folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    unittest.addModuleCleanup(folder.cleanup)
    out = pathlib.Path(folder.name) / 'site'
    with contextlib.redirect_stdout(io.StringIO()):
        build.build(out)
    with urllib.request.urlopen(MERMAID, timeout=60) as got:
        Site.mermaid = got.read()
    documents = []
    Site.sources = [FLOWCHART]
    for d in build.document_list():
        texts = re.findall(r'^```mermaid\n(.*?)^```', (build.ROOT / d['source']).read_text(), re.S | re.M)
        if texts:
            documents.append({'at': '/site/' + d['target'], 'first': len(Site.sources), 'count': len(texts)})
            Site.sources += texts
    (out / 'test-documents.json').write_text(json.dumps(documents))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Site, directory=str(out)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    unittest.addModuleCleanup(server.server_close)
    unittest.addModuleCleanup(server.shutdown)
    SAW = {computer: look(server.server_address[1], computer) for computer in ('light', 'dark')}
    NAMES = design_system.forms((design_system.HOME / 'loom.css').read_text())


def colour(value):
    """'#rrggbb' of what a browser says, or the words of the browser when it is no plain colour."""
    parts = re.fullmatch(r'rgb\((\d+), (\d+), (\d+)\)', value)
    return '#%02x%02x%02x' % tuple(int(p) for p in parts.groups()) if parts else value


def of(drawing, box):
    """The shapes of one box of a flowchart, without its words."""
    return [m for m in drawing if m['box'] == box and m['tag'] != 'text']


class Diagrams(unittest.TestCase):
    maxDiff = 2000

    def from_names(self, drawing, theme, mode, what):
        """Every colour in a drawing is the colour that a name of loom.css has in this theme and mode."""
        self.assertTrue(drawing, '%s: nothing is drawn' % what)
        known = {v.lower() for v in NAMES[theme, mode].values()}
        foreign = sorted({'%s %s %s' % (m['tag'], part, colour(m[part])) for m in drawing for part in ('fill', 'stroke')
                          if m[part] and colour(m[part]) not in known})
        self.assertEqual(foreign, [], '%s: colours that no name of loom.css has in %s, %s' % (what, theme, mode))

    def readable(self, drawing, what):
        """Its letters are those of the Design System, and none is smaller than its smallest size."""
        for m in drawing:
            if m['tag'] == 'text':
                self.assertGreaterEqual(m['size'], 12.5, '%s: the size of the word "%s"' % (what, m['words']))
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
            self.readable(seen['look'], 'the flowchart')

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
            self.readable(seen['look'], 'the drawing by hand')
            looks[theme, mode] = json.dumps(seen['look'])
        self.assertEqual(len(set(looks.values())), len(looks), 'two forms of the page show the same drawing')

    def test_the_drawing_by_hand_is_made_of_named_boxes_and_an_arrow(self):
        for saw in SAW.values():
            made = saw['system']['parts']
            self.assertGreaterEqual(made['.box'], 2, 'boxes')
            self.assertGreaterEqual(made['.name'], 2, 'names of boxes')
            self.assertGreaterEqual(made['.wire'], 1, 'arrows')
            self.assertGreaterEqual(made['.tip'], 1, 'heads of arrows')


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
            self.readable(seen['look'], 'the flowchart in a tree of its own')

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

    def test_the_file_names_no_colour_and_only_names_that_loom_css_has(self):
        own = re.sub(r'/\*.*?\*/', '', (design_system.HOME / 'mermaid.js').read_text(), flags=re.S)
        css = re.sub(r'/\*.*?\*/', '', (design_system.HOME / 'loom.css').read_text(), flags=re.S)
        saw = SAW['light']['tree']
        for text in (own, saw['look'], json.dumps(saw['settings'])):
            self.assertEqual(re.findall(r'#(?:[\da-fA-F]{8}|[\da-fA-F]{6}|[\da-fA-F]{3,4})\b|\b(?:rgba?|hsla?|light-dark)\(', text), [])
        used = {n for n in re.findall(r'var\(\s*--([\w-]+)', saw['look']) if not n.startswith('mermaid-')}
        self.assertTrue(used, 'the look uses no name of loom.css')
        self.assertEqual(used - set(re.findall(r'--([\w-]+)\s*:', css)), set(), 'names that loom.css does not have')


class ADocument(Diagrams):
    """At least one document of the site has the new look: the colours of Forest."""
    def new(self, computer):
        done = [d for d in SAW[computer]['documents'] if any(f['version'] == VERSION for f in d['flows'])]
        self.assertTrue(done, 'no document shows a flowchart that Mermaid %s drew' % VERSION)
        return done

    def forms(self):
        """(document, mode, flowchart, what was seen): first as the computer, then after each of two presses on the switch."""
        for computer in SAW:
            other = {'light': 'dark', 'dark': 'light'}[computer]
            for d in self.new(computer):
                for flow in d['flows']:
                    for mode, seen in zip((computer, other, computer), flow['forms'], strict=True):
                        yield d, computer, mode, flow, seen

    def test_a_flowchart_has_the_colours_of_forest_in_light_and_dark(self):
        for d, computer, mode, flow, seen in self.forms():
            self.from_names(seen['look'], 'forest', mode, d['at'])
            self.readable(seen['look'], d['at'])

    def test_the_switch_changes_it_without_a_new_drawing(self):
        for d, computer, mode, flow, seen in self.forms():
            self.assertTrue(seen['same'], '%s: drawn anew for %s' % (d['at'], mode))
        for d in self.new('light'):
            for flow in d['flows']:
                light, dark, again = (f['look'] for f in flow['forms'])
                self.assertNotEqual(light, dark, d['at'])
                self.assertEqual(light, again, d['at'])

    def test_the_same_text_looks_the_same_in_a_tree_of_its_own(self):
        for d, computer, mode, flow, seen in self.forms():
            there = SAW[computer]['tree']['forms']['forest ' + mode][flow['text']]
            self.assertEqual(seen['look'], there['look'], '%s, %s' % (d['at'], mode))

    def test_mermaid_is_fixed_to_its_version_and_checksum(self):
        for d in self.new('light'):
            self.fixed(d['scripts'], d['at'])

    def test_the_text_around_it_stays_as_it_was(self):
        for computer in SAW:
            for d in self.new(computer):
                self.assertEqual([s for s in d['styles'] if 'loom.css' in s], [], '%s loads loom.css, which would restyle it' % d['at'])
                self.assertEqual(d['around'], SAW[computer]['plain'], '%s beside a document without a diagram' % d['at'])


if __name__ == '__main__':
    unittest.main()
