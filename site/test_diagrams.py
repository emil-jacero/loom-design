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
MARKS = ('main', 'work', 'you', 'planned', 'out')
COLOURS = ('blue', 'green', 'violet', 'olive', 'pink')


def by_hand():
    """Drawings that use only the names of the plan: each box and store with each mark and each colour, and each arrow."""
    shapes = {'box': '<rect class="box" width="140" height="56"%s/>',
              'store': '<path class="store" d="M0 8a70 8 0 0 1 140 0v46a70 8 0 0 1-140 0zM0 8a70 8 0 0 0 140 0"%s/>'}
    words = '<text class="name" x="70" y="25">Name</text><text class="more" x="70" y="42">more</text>'
    out = []
    for kind, shape in shapes.items():
        for mark in ['', *(' data-is="%s"' % m for m in MARKS), *(' data-colour="%s"' % c for c in COLOURS)]:
            name = (kind + ' ' + mark.partition('"')[2].rstrip('"')).strip()
            out.append('<g data-test="%s">%s%s</g>' % (name, shape % mark, words))
    for mark in ('', 'on', 'later'):
        out.append('<g data-test="%s"><path class="wire" d="M0 0H90"%s/></g>' % (('wire ' + mark).strip(), ' data-is="%s"' % mark if mark else ''))
    drawing = '<svg class="drawing%s" id="%s" width="%d" height="60" viewBox="0 0 %d 60">%s</svg>'
    return ('<figure class="diagram">%s</figure>' % drawing % ('', 'alone', 300, 300, ''.join(out))
            + '<figure class="diagram">%s%s</figure>' % (drawing % ('', 'wide', 760, 760, ''), drawing % (' tall', 'tall', 310, 310, '')))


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
        elif path == '/hand.html':
            self.give(PAGE % ('<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="/site/design-system/loom.css">', by_hand()), 'text/html')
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
        run = subprocess.Popen([browser(), '--headless', '--no-sandbox', '--disable-gpu', '--no-first-run', '--hide-scrollbars', '--user-data-dir=' + profile, '--window-size=1400,1000',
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
    """What the page of the Design System shows of drawing by hand. The map of cards is not looked at here."""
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
            others = {m['is'] or m['tag'] for m in figure['look'] if {colour(m['fill']), colour(m['stroke'])} & act} - {'main', 'work', 'on', 'tip'}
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

    def test_only_the_tall_form_shows_up_to_600_px(self):
        pairs = 0
        for width, saw in SAW['light']['chapter']['widths'].items():
            for figure in saw['figures']:
                shown = [form['tall'] for form in figure if form['shown']]
                if any(form['tall'] for form in figure):
                    pairs += 1
                    self.assertEqual(shown, [int(width) <= 600], 'shown at %s px (true is tall)' % width)
                else:
                    self.assertEqual(shown, [False], 'a drawing with one form at %s px' % width)
        self.assertTrue(pairs, 'no drawing has a tall form')

    def test_a_drawing_wider_than_310_px_has_a_tall_form_with_the_same_boxes(self):
        for figure in SAW['light']['chapter']['widths']['1280']['figures']:
            wide, tall = ([f for f in figure if f['tall'] == is_tall] for is_tall in (False, True))
            self.assertEqual(len(wide), 1)
            if wide[0]['own'] > 310:
                self.assertEqual(len(tall), 1, 'no tall form for %s' % wide[0]['names'])
            for one in tall:
                self.assertEqual(one['names'], wide[0]['names'])

    def test_all_words_can_be_read_on_a_phone_and_on_a_computer(self):
        for width in ('390', '1280'):
            for figure in SAW['light']['chapter']['widths'][width]['figures']:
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

    def test_the_words_of_every_box_can_be_read(self):
        for where, names, seen in self.parts():
            for what, shapes in seen.items():
                if what.startswith('wire'):
                    continue
                shape, *words = shapes
                for word in words:
                    self.assertGreaterEqual(design_system.contrast(colour(word['fill']), colour(shape['fill'])), 4.5, '%s in %s' % (what, where))
                self.assertEqual([one['faint'] for one in shapes], [1] * len(shapes), '%s in %s lets its ground through' % (what, where))

    def test_the_tall_form_shows_up_to_600_px_and_one_without_it_always(self):
        self.assertEqual(SAW['light']['hand']['widths'],
                         {'390': ['alone', 'tall'], '600': ['alone', 'tall'], '601': ['alone', 'wide'], '1280': ['alone', 'wide']})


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
