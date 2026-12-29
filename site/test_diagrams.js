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
  var DRAWN = 'svg[aria-roledescription]';

  // How much of the colour of an element comes through, because of its opacity and that of what it stands in.
  function solid(e, svg) {
    for (var out = parseFloat(getComputedStyle(e).fillOpacity), up = e; up && up !== svg; up = up.parentElement) out *= getComputedStyle(up).opacity;
    return out;
  }
  // The filled shapes that lie under the middle of each word, the lowest first.
  function grounds(svg) {
    var shapes = [].slice.call(svg.querySelectorAll('rect,path,circle,ellipse,polygon')).filter(function (e) { return e.getClientRects().length && !e.closest('defs,marker'); });
    return worded(svg).map(function (t) {
      var b = t.getBoundingClientRect(), middle = new DOMPoint(b.x + b.width / 2, b.y + b.height / 2);
      return { text: t, on: shapes.filter(function (s) {
        return s.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING && s.isPointInFill(middle.matrixTransform(s.getScreenCTM().inverse()));
      }) };
    });
  }
  // The elements that hold words themselves, and not only through another one.
  function worded(svg) {
    return [].slice.call(svg.querySelectorAll('text,tspan')).filter(function (e) {
      return e.getClientRects().length && [].some.call(e.childNodes, function (n) { return n.nodeType === 3 && n.data.trim(); });
    });
  }
  // The colour of each word, and what it lies on: [colour, how much of it comes through], the lowest first.
  function read(svg, under) {
    return under.map(function (u) {
      // A drawing can have a sheet of its own.
      var sheet = getComputedStyle(svg).backgroundColor;
      return { words: u.text.textContent.trim(), colour: getComputedStyle(u.text).fill, solid: solid(u.text, svg),
        on: [[sheet, 1]].concat(u.on.map(function (s) { return [getComputedStyle(s).fill, solid(s, svg)]; })).filter(function (c) { return c[0] !== 'none' && c[0] !== 'rgba(0, 0, 0, 0)' && c[1]; }) };
    });
  }

  // How each shape and each word of a drawing looks. '' is a colour that nobody sees.
  function look(svg) {
    var css = svg.ownerDocument.defaultView.getComputedStyle;
    function seen(c) { return c === 'none' || c === 'rgba(0, 0, 0, 0)' ? '' : c; }
    return [].slice.call(svg.querySelectorAll('rect,path,circle,ellipse,polygon,line,polyline,text')).filter(function (e) {
      // The head of an arrow that is drawn by hand can stand in a marker, which has no place of its own.
      return e.matches('.tip') || e.getClientRects().length && css(e).visibility === 'visible' && !e.closest('defs,marker');
    }).map(function (e) {
      var s = css(e), box = e.closest('.node'), text = e.tagName === 'text', id = e.closest('[data-id]');
      // The words of a text can stand in parts of it, each with a colour of its own.
      var part = text && [].slice.call(e.querySelectorAll('tspan')).filter(function (t) { return t.childElementCount === 0 && t.textContent.trim(); })[0];
      return {
        tag: e.tagName, is: e.dataset.is || (e.matches('.tip') ? 'tip' : ''), box: box ? box.dataset.id || '' : '', words: text ? e.textContent.trim() : '',
        id: id && svg.contains(id) ? id.dataset.id : '', is_a: e.getAttribute('class') || '',
        // A line has no inside.
        fill: e.tagName === 'line' ? '' : seen(part ? css(part).fill : s.fill), stroke: seen(s.stroke), width: seen(s.stroke) && s.strokeWidth, dash: s.strokeDasharray, corner: parseFloat(s.rx) || 0, shade: s.filter, solid: solid(e, svg),
        size: text ? parseFloat(s.fontSize) : 0, weight: text ? s.fontWeight : '', letters: text ? s.fontFamily.split(',')[0].replace(/"/g, '') : ''
      };
    });
  }
  // How wide each box is in its own drawing, before that is made smaller to fit.
  function widths(svg) {
    var out = {};
    svg.querySelectorAll('.node').forEach(function (e) { var s = e.querySelector('rect,path,polygon,circle'); if (s) out[e.dataset.id] = s.getBBox().width; });
    return out;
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
    var flow = await until(function () { return all(d, '#mermaid svg[aria-roledescription^=flowchart]')[0]; }, 30000);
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

  // What the chapter "Diagram" shows: each figure with a drawing by hand, and its key. The map of cards is no such figure.
  function figures(d) {
    return [].slice.call(d.querySelectorAll('#diagram figure.diagram')).filter(function (f) { return f.querySelector('svg.drawing'); });
  }
  function visible(e) { return e.getClientRects().length > 0; }
  // Every colour that an element of a key or something in it has, also before and after its words.
  function colours(li) {
    var out = [];
    [li].concat([].slice.call(li.querySelectorAll('*'))).forEach(function (e) {
      [null, '::before', '::after'].forEach(function (part) {
        var s = getComputedStyle(e, part);
        if (part && s.content === 'none') return;
        out.push(s.backgroundColor, s.fill, s.stroke);
        if (parseFloat(s.borderTopWidth)) out.push(s.borderTopColor);
      });
    });
    return out;
  }
  function flat(e) { return e.outerHTML.replace(/\s+/g, ' ').replace(/> /g, '>').replace(/ </g, '<'); }

  // The advice of a chapter: its heading and its words, whether it stands below every rule, and the words of the rules.
  function advice(section) {
    var parts = [].slice.call(section.querySelectorAll('[data-ui=part-advice]')), rules = [].slice.call(section.querySelectorAll('[data-ui=part-does],[data-ui=part-behaves],[data-ui=part-looks]'));
    function words(e) { return e.textContent.replace(/\s+/g, ' ').trim(); }
    return parts.map(function (part) {
      var body = part.cloneNode(true), heads = [].slice.call(body.querySelectorAll('h1,h2,h3,h4'));
      heads.forEach(function (h) { h.remove(); });
      return { heading: heads.map(words).join(' '), words: words(body), shown: visible(part), rules: rules.map(words).join(' '),
        below: rules.length > 0 && rules.every(function (e) { return !!(e.compareDocumentPosition(part) & Node.DOCUMENT_POSITION_FOLLOWING) && !e.contains(part); }) };
    });
  }

  // The words that do not stand on one line.
  function broken(e) {
    var d = e.ownerDocument, walk = d.createTreeWalker(e, 4), out = [];
    for (var n; (n = walk.nextNode());) for (var found, word = /\S+/g; (found = word.exec(n.data));) {
      var r = d.createRange();
      r.setStart(n, found.index); r.setEnd(n, found.index + found[0].length);
      if (new Set([].map.call(r.getClientRects(), function (b) { return Math.round(b.top); })).size > 1) out.push(found[0]);
    }
    return out;
  }
  // Where an arrow runs, in the window: a point every 2 px.
  function points(path, m) {
    for (var out = [], n = 0, long = path.getTotalLength(); n <= long; n += 2) { var p = path.getPointAtLength(n).matrixTransform(m); out.push([Math.round(p.x * 10) / 10, Math.round(p.y * 10) / 10]); }
    return out;
  }

  // How the cards of a map lie, and where each arrow between them begins and ends, in the window.
  function lies(map) {
    var cards = [].slice.call(map.querySelectorAll('.box')), at = function (r) { return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; };
    return {
      map: at(map.getBoundingClientRect()), page: map.ownerDocument.documentElement.scrollWidth, screen: map.ownerDocument.defaultView.innerWidth,
      cards: cards.map(function (c) {
        c.scrollIntoView({ block: 'center' });
        var b = c.getBoundingClientRect(), hit = map.ownerDocument.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
        return { id: c.id, tag: c.tagName, after: (c.dataset.after || '').split(/\s+/).filter(Boolean), done: 'done' in c.dataset, is: c.dataset.is || '',
          names: c.querySelectorAll('.name').length, broken: broken(c), reached: !!hit && c.contains(hit),
          out: [].slice.call(c.querySelectorAll('.name,.more')).filter(function (e) { var w = e.getBoundingClientRect(); return w.left < b.left || w.right > b.right + .5 || w.top < b.top || w.bottom > b.bottom + .5; }).length };
      }).map(function (seen, i) { seen.at = at(cards[i].getBoundingClientRect()); return seen; }),
      wires: [].slice.call(map.querySelectorAll('svg .wire')).map(function (w) {
        var long = w.getTotalLength(), m = w.getScreenCTM(), slant = 0, put = function (n) { var p = w.getPointAtLength(n).matrixTransform(m); return [p.x, p.y]; };
        for (var n = 0; n + 1 <= long; n++) { var a = put(n), b = put(n + 1); if (Math.abs(a[0] - b[0]) > .05 && Math.abs(a[1] - b[1]) > .05) slant++; }
        var tip = /#([^"')]+)/.exec(w.getAttribute('marker-end') || ''), head = tip && map.ownerDocument.getElementById(tip[1]);
        return { from: put(0), to: put(long), slant: slant, on: w.dataset.is === 'on', way: points(w, m), tip: !!(head && head.querySelector('.tip')), stroke: getComputedStyle(w).stroke, dash: getComputedStyle(w).strokeDasharray };
      })
    };
  }

  // The map in the chapter, in each theme, on a computer and on a phone.
  async function live() {
    var f = await open('/site/design-system/index.html'), d = f.contentDocument, map = d.querySelector('#diagram figure.diagram .map'), out = null;
    if (map) {
      await d.fonts.ready;
      out = { forms: {}, widths: {}, cards: [].slice.call(map.querySelectorAll('.box')).map(flat), copied: [] };
      d.querySelectorAll('#diagram details pre').forEach(function (pre) {
        var there = new DOMParser().parseFromString(pre.textContent, 'text/html').querySelector('figure.diagram .map');
        if (there) out.copied = [].slice.call(there.querySelectorAll('.box')).map(flat);
      });
      for (var theme of THEMES) for (var mode of ['light', 'dark']) {
        d.querySelector('#themes [data-id="' + theme + '"]').click();
        d.querySelector('#modes [data-id="' + mode + '"]').click();
        await wait(150);
        out.forms[theme + ' ' + mode] = lies(map);
      }
      for (var width of [390, 1280]) { f.style.width = width + 'px'; await wait(500); out.widths[width] = lies(map); }
    }
    close(f);
    return out;
  }

  // A page with nothing but loom.css and the copied HTML, while its cards change. "steps" says what is changed.
  async function copied(at, steps) {
    var f = await open(at), d = f.contentDocument, map = d.querySelector('.map'), out = null;
    if (map) {
      var cards = [].slice.call(map.querySelectorAll('.box')), last = cards[cards.length - 1];
      var change = {
        start: function () { },
        'a card gets more lines': function () { for (var i = 0; i < 3; i++) { var line = d.createElement('span'); line.className = 'more'; line.textContent = 'one more line'; cards[0].append(line); } },
        'a card is moved': function () { last.style.position = 'relative'; last.style.left = '14px'; last.style.top = '20px'; },
        'two cards change places': function () { var here = d.createComment(''); cards[0].replaceWith(here); last.replaceWith(cards[0]); here.replaceWith(last); },
        'what was finished is not, and the other way round': function () { cards.forEach(function (c) { c.toggleAttribute('data-done'); }); },
        'the window gets narrow': function () { f.style.width = '390px'; },
        'the window gets wide again': function () { f.style.width = '1280px'; }
      };
      await d.fonts.ready;
      out = { steps: {} };
      for (var step of steps) { change[step](); await wait(500); out.steps[step] = lies(map); }
      out.wrong = f.contentWindow.wrong;
    }
    f.remove();
    return out;
  }

  // Maps of other people, with the script that the chapter gives to copy.
  async function maps() {
    var f = await open('/maps.html'), d = f.contentDocument, out = {};
    await d.fonts.ready;
    for (var width of [320, 390, 1280]) {
      f.style.width = width + 'px';
      await wait(700);
      out[width] = {};
      d.querySelectorAll('.map').forEach(function (map) { out[width][map.dataset.test] = lies(map); });
    }
    out.wrong = f.contentWindow.wrong;
    f.remove();
    return out;
  }

  // An otherwise empty page with the script that the chapter "Mermaid" gives to copy.
  async function script() {
    var f = await open('/site/design-system/copied-script.html'), d = f.contentDocument;
    var svg = await until(function () { return d.querySelector(DRAWN); }, 15000);
    await d.fonts.ready;
    await wait(500);
    var out = { look: svg && look(svg), drawn: d.querySelectorAll(DRAWN).length, wrong: f.contentWindow.wrong,
      texts: [].slice.call(d.querySelectorAll('pre.mermaid')).filter(function (e) { return visible(e) && !e.querySelector('svg'); }).map(function (e) { return e.textContent.trim(); }) };
    f.remove();
    return out;
  }

  // The same elements outside of a diagram, with loom.css and with one that has no rules for diagrams: what differs.
  async function outside() {
    var one = await open('/outside.html'), two = await open('/outside-without.html'), out = { looked: 0, differs: [] };
    var lists = [one, two].map(function (f) { return [].slice.call(f.contentDocument.body.querySelectorAll('*')); });
    await wait(300);
    lists[0].forEach(function (e, i) {
      [null, '::before', '::after'].forEach(function (part) {
        var a = getComputedStyle(e, part), b = getComputedStyle(lists[1][i], part), what = [];
        out.looked++;
        for (var name of a) if (a.getPropertyValue(name) !== b.getPropertyValue(name)) what.push(name + ': ' + a.getPropertyValue(name));
        if (what.length) out.differs.push(e.tagName.toLowerCase() + '.' + e.getAttribute('class') + (part || '') + ' { ' + what.slice(0, 3).join('; ') + ' }');
      });
    });
    one.remove(); two.remove();
    return out;
  }

  // How wide something can be where it stands.
  function roomOf(e) {
    var s = getComputedStyle(e.parentElement);
    return e.parentElement.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
  }

  // What a drawing by hand says, wherever its parts lie: its boxes, its groups, the words on its arrows, and which box each arrow goes from and to.
  function says(svg) {
    var words = function (e, c) { return [].slice.call(e.querySelectorAll(c)).map(function (t) { return t.textContent.trim(); }).join(' / '); };
    var boxes = [].slice.call(svg.querySelectorAll('.box,.store')).map(function (e) {
      return { at: e.getBBox(), says: words(e.parentNode, '.name'), all: [e.matches('.store') ? 'store' : 'box', words(e.parentNode, '.name'), words(e.parentNode, '.more'), e.dataset.is || '', e.dataset.colour || ''].join(' | ') };
    });
    var near = function (p) {
      var far = function (b) { return Math.hypot(Math.max(b.at.x - p.x, 0, p.x - b.at.x - b.at.width), Math.max(b.at.y - p.y, 0, p.y - b.at.y - b.at.height)); };
      var one = boxes.slice().sort(function (a, b) { return far(a) - far(b); })[0];
      return one && far(one) < 12 ? one.says : 'nothing';
    };
    return {
      boxes: boxes.map(function (b) { return b.all; }).sort(), // A group with its name and the boxes that lie in it.
      groups: [].slice.call(svg.querySelectorAll('.group')).map(function (g) {
        var r = g.getBBox(), inside = function (b) { var x = b.x + b.width / 2, y = b.y + b.height / 2; return x > r.x && x < r.x + r.width && y > r.y && y < r.y + r.height; };
        return [].slice.call(svg.querySelectorAll('.group-name')).filter(function (t) { return inside(t.getBBox()); }).map(function (t) { return t.textContent.trim(); }).join(' / ')
          + ': ' + boxes.filter(function (b) { return inside(b.at); }).map(function (b) { return b.says; }).sort().join(', ');
      }).sort(),
      words: [].slice.call(svg.querySelectorAll('.word')).map(function (t) { return t.textContent.trim(); }).sort(),
      arrows: [].slice.call(svg.querySelectorAll('.wire')).map(function (w) { return near(w.getPointAtLength(0)) + ' > ' + near(w.getPointAtLength(w.getTotalLength())) + ' ' + (w.dataset.is || '') + (w.getAttribute('marker-end') ? '' : ' without a head'); }).sort()
    };
  }

  async function chapter() {
    var f = await open('/site/design-system/index.html'), d = f.contentDocument, figs = figures(d), out = { forms: {}, widths: {} };
    var has = function (c) { return figs.some(function (x) { return x.querySelector(c); }); };
    out.has = {};
    ['svg.drawing .box', 'svg.drawing .store', 'svg.drawing .group', 'svg.drawing .wire[marker-end]', 'svg.drawing .word', 'ul.key > li',
      '[data-is=main]', '[data-is=work]', '[data-is=you]', '[data-is=planned]', '[data-is=out]', '.wire[data-is=on]', '.wire[data-is=later]',
      '[data-colour=blue]', '[data-colour=green]', '[data-colour=violet]', '[data-colour=olive]', '[data-colour=pink]'
    ].forEach(function (c) { out.has[c] = has(c); });
    var copies = [];
    d.querySelectorAll('#diagram details pre').forEach(function (pre) {
      new DOMParser().parseFromString(pre.textContent, 'text/html').querySelectorAll('figure.diagram').forEach(function (x) { copies.push(flat(x)); });
    });
    out.copied = figs.map(function (x) { return copies.indexOf(flat(x)) >= 0; });
    var prose = d.querySelector('#diagram').cloneNode(true);
    prose.querySelectorAll('pre,svg,.key,[data-ui=part-advice]').forEach(function (e) { e.remove(); });
    out.prose = prose.textContent.replace(/\s+/g, ' ');
    out.rules = {};
    ['diagram', 'mermaid'].forEach(function (id) {
      out.rules[id] = [].slice.call(d.querySelectorAll(['does', 'behaves', 'looks'].map(function (part) { return '#' + id + ' [data-ui=part-' + part + '] li'; }).join())).map(function (li) { return li.textContent.replace(/\s+/g, ' ').trim(); });
    });
    out.advice = { diagram: advice(d.querySelector('#diagram')), mermaid: advice(d.querySelector('#mermaid')) };
    await d.fonts.ready;
    for (var theme of THEMES) for (var mode of ['light', 'dark']) {
      d.querySelector('#themes [data-id="' + theme + '"]').click();
      d.querySelector('#modes [data-id="' + mode + '"]').click();
      await wait(100);
      out.forms[theme + ' ' + mode] = figs.map(function (x) {
        return {
          look: [].concat.apply([], [].slice.call(x.querySelectorAll('svg.drawing')).filter(visible).map(look)),
          about: x.querySelectorAll('svg.drawing:not(.tall) [data-is=main]').length,
          used: [].slice.call(x.querySelectorAll('svg.drawing [data-colour]')).map(function (e) { return e.dataset.colour; }),
          key: [].slice.call(x.querySelectorAll('ul.key > li')).map(function (li) { return { words: li.textContent.trim(), colours: colours(li) }; })
        };
      });
    }
    for (var width of [390, 600, 601, 700, 768, 820, 860, 1000, 1280]) {
      f.style.width = width + 'px';
      await wait(300);
      out.widths[width] = { page: d.documentElement.scrollWidth, screen: f.clientWidth, figures: figs.map(function (x) {
        var room = roomOf(x);
        return [].slice.call(x.querySelectorAll('svg.drawing')).map(function (svg) {
          var shown = visible(svg), v = svg.viewBox.baseVal;
          return {
            tall: svg.classList.contains('tall'), shown: shown, room: room, own: v.width, width: svg.getBoundingClientRect().width,
            says: shown ? says(svg) : null, names: [].slice.call(svg.querySelectorAll('.name')).map(function (e) { return e.textContent.trim(); }).sort(),
            outside: shown ? [].slice.call(svg.querySelectorAll('text')).filter(function (t) {
              var b = t.getBBox(), shape = t.matches('.name,.more') && t.parentNode.querySelector('.box,.store'), s = shape && shape.getBBox();
              return b.x < v.x || b.y < v.y || b.x + b.width > v.x + v.width || b.y + b.height > v.y + v.height || s && (b.x < s.x || b.x + b.width > s.x + s.width);
            }).map(function (t) { return t.textContent.trim(); }) : []
          };
        });
      }) };
    }
    close(f);
    return out;
  }

  // A page that uses nothing but the names of the plan, as an agent would that copies a part.
  async function hand() {
    var f = await open('/hand.html'), d = f.contentDocument, root = d.documentElement, out = { forms: {}, rooms: {} };
    await d.fonts.ready;
    for (var theme of THEMES) for (var mode of ['light', 'dark']) {
      root.dataset.theme = theme; root.dataset.mode = mode;
      await wait(100);
      var seen = out.forms[theme + ' ' + mode] = {};
      d.querySelectorAll('[data-test]').forEach(function (g) {
        var faint, up;
        seen[g.dataset.test] = [].slice.call(g.children).map(function (e) {
          for (faint = 1, up = e; up && up !== d.body; up = up.parentElement) faint *= getComputedStyle(up).opacity;
          var s = getComputedStyle(e);
          return { tag: e.tagName, fill: s.fill, stroke: s.stroke, width: parseFloat(s.strokeWidth), dash: s.strokeDasharray, faint: faint * s.fillOpacity * s.strokeOpacity };
        });
      });
      var parts = (out.parts = out.parts || {})[theme + ' ' + mode] = {};
      d.querySelectorAll('[data-part]').forEach(function (e) {
        var s = getComputedStyle(e);
        parts[e.dataset.part] = { fill: s.fill, stroke: s.stroke, width: parseFloat(s.strokeWidth), order: s.paintOrder, corner: parseFloat(s.rx) || 0 };
      });
      var cards = (out.cards = out.cards || {})[theme + ' ' + mode] = {};
      d.querySelectorAll('[data-card]').forEach(function (e) {
        var s = getComputedStyle(e), word = function (c) { var w = getComputedStyle(e.querySelector(c)); return { colour: w.color, letters: w.fontFamily.split(',')[0].replace(/"/g, ''), size: w.fontSize, weight: w.fontWeight, line: w.textDecorationLine, align: w.textAlign }; };
        var a = e.querySelector('.name').getBoundingClientRect(), b = e.querySelector('.more').getBoundingClientRect();
        cards[e.dataset.card] = { ground: s.backgroundColor, frame: s.borderTopColor, width: parseFloat(s.borderTopWidth), style: s.borderTopStyle, corner: parseFloat(s.borderTopLeftRadius), solid: parseFloat(s.opacity),
          line: s.textDecorationLine, name: word('.name'), more: word('.more'), below: b.top >= a.bottom - 1 };
      });
    }
    // The room of the figures and the width of the window change apart from each other.
    for (var width of [390, 1280]) for (var room of [310, 600, 601, 759, 760, 1000]) {
      f.style.width = width + 'px';
      d.getElementById('room').style.width = room + 'px';
      await wait(100);
      out.rooms[width + ' ' + room] = [].slice.call(d.querySelectorAll('#room .drawing')).filter(visible).map(function (e) { return [e.id, Math.round(e.getBoundingClientRect().width)]; });
    }
    out.parents = {};
    for (width of [340, 1280]) {
      f.style.width = width + 'px';
      await wait(100);
      out.parents[width] = {};
      d.querySelectorAll('[data-parent]').forEach(function (e) {
        var forms = [].slice.call(e.querySelectorAll('.drawing')).filter(visible).map(function (x) { return x.getBoundingClientRect(); });
        out.parents[width][e.dataset.parent] = { shown: forms.map(function (b) { return b.width; }), right: Math.max.apply(null, forms.map(function (b) { return b.right; })) };
      });
    }
    f.remove();
    return out;
  }

  // Where a drawing lies: its own width, the one that it has here, and whether something cuts it off or has to be pushed sideways.
  function placed(svg) {
    var b = svg.getBoundingClientRect(), cut = false;
    for (var up = svg.parentElement; up; up = up.parentElement) {
      var u = up.getBoundingClientRect();
      if (b.left < u.left - 1 || b.right > u.right + 1) cut = true;
    }
    return { own: svg.viewBox.baseVal.width, width: b.width, cut: cut };
  }

  // What the chapter "Mermaid" shows. Its texts are read from the file, because a drawing takes the place of its text.
  async function written() {
    var f = await open('/site/design-system/index.html'), d = f.contentDocument, out = { forms: {}, widths: {} };
    var file = new DOMParser().parseFromString(await (await fetch('/site/design-system/index.html')).text(), 'text/html');
    var texts = [].slice.call(file.querySelectorAll('#mermaid pre.mermaid')).map(function (e) { return e.textContent.trim(); });
    var copies = [].slice.call(file.querySelectorAll('#mermaid details pre')).map(function (e) { return e.textContent; });
    await until(function () { return all(d.querySelector('#mermaid'), DRAWN).length === texts.length; }, 15000);
    await d.fonts.ready;
    var drawn = all(d.querySelector('#mermaid'), DRAWN), held = drawn.map(holder);
    out.texts = texts;
    out.kinds = drawn.map(function (svg) { return svg.getAttribute('aria-roledescription'); });
    out.copied = texts.map(function (t) { return copies.some(function (c) { return c.indexOf(t) >= 0; }); });
    var prose = file.querySelector('#mermaid');
    prose.querySelectorAll('pre,[data-ui=part-advice]').forEach(function (e) { e.remove(); });
    out.prose = prose.textContent.replace(/\s+/g, ' ');
    for (var theme of THEMES) for (var mode of ['light', 'dark']) {
      d.querySelector('#themes [data-id="' + theme + '"]').click();
      d.querySelector('#modes [data-id="' + mode + '"]').click();
      await wait(100);
      out.forms[theme + ' ' + mode] = held.map(function (h) { return h(); });
    }
    // Each box in the examples that is marked as outside, by hand and with Mermaid, and whether it stands in a group.
    out.outside = [].slice.call(d.querySelectorAll('#diagram svg.drawing [data-is=out], #mermaid .node.out')).filter(visible).map(function (e) {
      var b = e.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2, svg = e.closest('svg');
      return { by: e.closest('#diagram') ? 'hand' : 'mermaid', inside: [].some.call(svg.querySelectorAll('.group,.cluster>rect'), function (g) {
        var r = g.getBoundingClientRect();
        return x > r.left && x < r.right && y > r.top && y < r.bottom;
      }) };
    });
    for (var width of [390, 1280]) {
      f.style.width = width + 'px';
      await wait(300);
      out.widths[width] = { page: d.documentElement.scrollWidth, screen: f.clientWidth, drawings: drawn.map(placed) };
    }
    close(f);
    return out;
  }

  // A page that cannot draw all of its diagrams. It waits for as many drawings as there should be, and then a little longer.
  async function failed(at, count) {
    // With letters that never come, a page never says that it is loaded. So there the drawings are waited for, and not the page.
    var silent = at.indexOf('/silent/') === 0, f = silent ? document.createElement('iframe') : await open(at);
    if (silent) { f.style.cssText = 'width:1280px;height:900px;border:0'; f.src = at; document.body.append(f); await until(function () { return f.contentDocument.URL.indexOf(at) > 0 && f.contentDocument.readyState !== 'loading'; }, 10000); }
    var d = f.contentDocument;
    var drawings = function () { return all(d, DRAWN).filter(function (e) { return e.getAttribute('aria-roledescription') !== 'error'; }); };
    await until(function () { return drawings().length >= count; }, 15000);
    await wait(1500);
    var out = {
      // The chapter has the id "mermaid", so window.mermaid is that element when the script is not there.
      mermaid: !!(f.contentWindow.mermaid || {}).render, drawn: drawings().length,
      texts: [].slice.call(d.querySelectorAll('pre.mermaid')).filter(function (e) { return visible(e) && !e.querySelector('svg'); }).map(function (e) { return e.textContent.trim(); }),
      // What Mermaid leaves behind when it fails: its picture of a mistake, or the place where it measured.
      left: d.querySelectorAll('[aria-roledescription=error],body>[id^=dmermaid]').length
    };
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
    var flows = drawn.map(function (svg, i) { return { svg: svg, text: is.first + i }; });
    out.flows = flows.map(function (x) { return { text: x.text, kind: x.svg.getAttribute('aria-roledescription'), version: x.svg.dataset.mermaidVersion || '', forms: [], see: holder(x.svg) }; });
    for (var i = 0; i < 3; i++) {
      if (i) await press(d);
      if (i < 2) out.around.push(around(d));
      out.flows.forEach(function (x) { x.forms.push(x.see()); });
    }
    f.style.width = '390px';
    await wait(300);
    out.phone = { page: d.documentElement.scrollWidth, screen: f.clientWidth, drawings: drawn.map(placed) };
    close(f);
    return out;
  }

  async function tree() {
    var f = await open('/tree.html'), w = f.contentWindow;
    var out = await until(function () { return w.saw; }, 200000) || { sorry: 'it did not come to an end', forms: {}, settings: {}, refused: [], look: '' };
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
        // As wide as the text of a document at most.
        at.host.style.width = '900px';
        document.body.append(at.host);
        seen.push([holder(at.querySelector('svg')), at.querySelector('svg'), grounds(at.querySelector('svg'))]);
      }
      for (var theme of THEMES) for (var mode of ['light', 'dark']) {
        root.dataset.theme = theme; root.dataset.mode = mode;
        await wait(100);
        out.forms[theme + ' ' + mode] = seen.map(function (s) { return Object.assign(s[0](), { read: read(s[1], s[2]) }); });
      }
      out.places = seen.map(function (s) { return placed(s[1]); });
      out.boxes = seen.map(function (s) { return widths(s[1]); });
    } catch (e) { out.sorry = String(e && e.stack || e); }
    window.saw = out;
  }

  async function lookAtAll() {
    var saw = { documents: [] };
    localStorage.clear();
    saw.system = await system();
    saw.chapter = await chapter();
    saw.written = await written();
    saw.failed = {};
    for (var page of await (await fetch('/site/test-failures.json')).json()) saw.failed[page.at] = await failed(page.at, page.drawn);
    saw.live = await live();
    saw.copied = await copied('/map.html', ['start', 'a card gets more lines', 'a card is moved', 'two cards change places', 'what was finished is not, and the other way round', 'the window gets narrow', 'the window gets wide again']);
    saw.unknown = await copied('/map-unknown.html', ['start', 'a card gets more lines']);
    saw.maps = await maps();
    saw.script = await script();
    saw.outside = await outside();
    saw.hand = await hand();
    saw.tree = await tree();
    saw.plain = await plain();
    for (var is of await (await fetch('/site/test-documents.json')).json()) saw.documents.push(await paper(is));
    await fetch('/saw', { method: 'POST', body: JSON.stringify(saw) });
  }
  if (location.pathname === '/tree.html') draw(); else lookAtAll();
})();
