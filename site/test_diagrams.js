// Looks at the diagrams of the site for test_diagrams.py, and says what it saw. It decides nothing.
// On /look.html it opens the pages one after the other. On /tree.html it is the page that draws in trees of its own.
(function () {
  var THEMES = ['great-grey-owl', 'tawny-owl', 'blue-green', 'forest'];
  function wait(ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); }
  async function until(find, ms) {
    for (var end = Date.now() + ms; ; await wait(50)) {
      var is = find();
      if (is) return is;
      if (Date.now() > end) return null;
    }
  }

  // Everything below a root, also what stands in a tree of its own.
  function all(root, chosen) {
    var out = [].slice.call(root.querySelectorAll(chosen));
    root.querySelectorAll('*').forEach(function (e) { if (e.shadowRoot) out = out.concat(all(e.shadowRoot, chosen)); });
    return out;
  }
  var DRAWN = 'svg[aria-roledescription]', FLOW = 'svg[aria-roledescription^=flowchart]';

  // How each shape and each word of a drawing looks. '' is a colour that nobody sees.
  function look(svg) {
    var css = svg.ownerDocument.defaultView.getComputedStyle;
    function seen(c) { return c === 'none' || c === 'rgba(0, 0, 0, 0)' ? '' : c; }
    return [].slice.call(svg.querySelectorAll('rect,path,circle,ellipse,polygon,line,polyline,text')).filter(function (e) {
      // The head of an arrow that is drawn by hand can stand in a marker, which has no place of its own.
      return e.matches('.tip') || e.getClientRects().length && css(e).visibility === 'visible' && !e.closest('defs,marker');
    }).map(function (e) {
      var s = css(e), box = e.closest('.node'), text = e.tagName === 'text';
      return {
        tag: e.tagName, box: box ? box.dataset.id || '' : '', words: text ? e.textContent.trim() : '',
        fill: seen(s.fill), stroke: seen(s.stroke), width: seen(s.stroke) && s.strokeWidth, dash: s.strokeDasharray, corner: parseFloat(s.rx) || 0,
        size: text ? parseFloat(s.fontSize) : 0, weight: text ? s.fontWeight : '', letters: text ? s.fontFamily.split(',')[0].replace(/"/g, '') : ''
      };
    });
  }
  // The same drawing: the element that was there first is still in the page, and nobody wrote it anew.
  function holder(svg) {
    var inside = svg.innerHTML;
    return function () { return { same: svg.isConnected && svg.innerHTML === inside, look: look(svg) }; };
  }

  async function open(at) {
    var f = document.createElement('iframe');
    f.style.cssText = 'width:1280px;height:900px;border:0';
    var loaded = new Promise(function (ok) { f.onload = ok; });
    f.src = at;
    document.body.append(f);
    await Promise.race([loaded, wait(30000)]);
    return f;
  }
  // Another page of the site keeps the choice of light or dark in the same place.
  function close(f) { f.remove(); localStorage.clear(); }
  function foreign(d) {
    return [].slice.call(d.scripts).filter(function (s) { return s.src && new URL(s.src).origin !== location.origin; })
      .map(function (s) { return { src: s.src, integrity: s.integrity }; });
  }

  async function system() {
    var f = await open('/site/design-system/index.html'), d = f.contentDocument, out = { flow: null, hand: null, parts: {} };
    var flow = await until(function () { return all(d, FLOW)[0]; }, 10000);
    var hand = all(d, 'figure.diagram svg.drawing').filter(function (e) { return e.getClientRects().length; })[0];
    ['.box', '.name', '.wire', '.tip'].forEach(function (c) { out.parts[c] = hand ? hand.querySelectorAll(c).length : 0; });
    out.scripts = foreign(d);
    var parts = { flow: flow && holder(flow), hand: hand && holder(hand) };
    for (var theme of THEMES) for (var mode of ['computer', 'light', 'dark']) {
      d.querySelector('#themes [data-id="' + theme + '"]').click();
      d.querySelector('#modes [data-id="' + mode + '"]').click();
      await wait(300);
      for (var k in parts) if (parts[k]) (out[k] = out[k] || {})[theme + ' ' + mode] = parts[k]();
    }
    close(f);
    return out;
  }

  // The text of a document, in both modes: the look around the diagrams.
  function around(d) {
    return ['body', '.doc h1', '.doc p', '.site', '.site .brand'].map(function (c) {
      var s = d.defaultView.getComputedStyle(d.querySelector(c));
      return [c, s.color, s.backgroundColor, s.fontFamily, s.fontSize, s.lineHeight].join(' | ');
    });
  }
  function press(d) { d.querySelector('.theme-switch').click(); return wait(300); }

  async function plain() {
    var f = await open('/site/documents/glossary.html'), d = f.contentDocument, out = [];
    await wait(300);
    out.push(around(d)); await press(d); out.push(around(d));
    close(f);
    return out;
  }

  async function paper(is) {
    var f = await open(is.at), d = f.contentDocument, drawn = await until(function () { var L = all(d, DRAWN); return L.length === is.count && L; }, 15000) || [];
    var out = { at: is.at, flows: [], around: [], scripts: foreign(d), styles: [].slice.call(d.styleSheets).map(function (s) { return s.href || ''; }) };
    await d.fonts.ready;
    await wait(300);
    var flows = drawn.map(function (svg, i) { return { svg: svg, text: is.first + i }; }).filter(function (x) { return x.svg.matches(FLOW); });
    out.flows = flows.map(function (x) { return { text: x.text, version: x.svg.dataset.mermaidVersion || '', forms: [], see: holder(x.svg) }; });
    for (var i = 0; i < 3; i++) {
      if (i) await press(d);
      if (i < 2) out.around.push(around(d));
      out.flows.forEach(function (x) { x.forms.push(x.see()); });
    }
    close(f);
    return out;
  }

  async function tree() {
    var f = await open('/tree.html'), w = f.contentWindow;
    var out = await until(function () { return w.saw; }, 60000) || { sorry: 'it did not come to an end', forms: {}, settings: {}, refused: [], look: '' };
    f.remove();
    return out;
  }

  // The page with a policy. It draws every text once, and then only its theme and mode change.
  async function draw() {
    var refused = [], out = { forms: {}, refused: refused, settings: {}, look: '' }, root = document.documentElement;
    document.addEventListener('securitypolicyviolation', function (e) { refused.push(e.violatedDirective + ' ' + e.blockedURI); });
    try {
      var texts = JSON.parse(document.getElementById('texts').textContent), seen = [];
      out.settings = JSON.parse(JSON.stringify(loomMermaid.settings));
      out.look = loomMermaid.look;
      root.dataset.theme = THEMES[0]; root.dataset.mode = 'light';
      await Promise.all([400, 500, 600].map(function (n) { return document.fonts.load(n + ' 14px "IBM Plex Sans"'); }));
      mermaid.initialize(Object.assign({}, loomMermaid.settings, { startOnLoad: false }));
      for (var i = 0; i < texts.length; i++) {
        var at = document.createElement('div').attachShadow({ mode: 'open' }), svg = (await mermaid.render('test-' + i, texts[i])).svg;
        at.innerHTML = '<style>' + loomMermaid.look + '</style>' + svg;
        document.body.append(at.host);
        seen.push(holder(at.querySelector('svg')));
      }
      for (var theme of THEMES) for (var mode of ['light', 'dark']) {
        root.dataset.theme = theme; root.dataset.mode = mode;
        await wait(100);
        out.forms[theme + ' ' + mode] = seen.map(function (s) { return s(); });
      }
    } catch (e) { out.sorry = String(e && e.stack || e); }
    window.saw = out;
  }

  async function lookAtAll() {
    var saw = { documents: [] };
    localStorage.clear();
    saw.system = await system();
    saw.tree = await tree();
    saw.plain = await plain();
    for (var is of await (await fetch('/site/test-documents.json')).json()) saw.documents.push(await paper(is));
    await fetch('/saw', { method: 'POST', body: JSON.stringify(saw) });
  }
  if (location.pathname === '/tree.html') draw(); else lookAtAll();
})();
