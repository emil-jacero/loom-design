/* mermaid.js: how Mermaid looks in every product of Loom.

   It goes with Mermaid 13.0.0. Before a product takes another version, look at the page of the Design System, which shows the ten kinds
   with the look of Loom, and run site/test_diagrams.py, which draws the others, too.

     loomMermaid.settings   for mermaid.initialize
     loomMermaid.draw(text, call)
                            draws a diagram: it calls call(how), and again when light and dark change, for the kinds that need it.
                            how is the third argument of mermaid.render. It holds on to each diagram, so a page where they come
                            and go takes how() instead
     loomMermaid.how(text)  only this third argument, for light or dark as the page is now. Draw a diagram again when it has become
                            another one than at its last drawing
     loomMermaid.look       the styles of a drawing. They stand once in the page, or beside the drawing when it has a tree of its
                            own (shadow root)
     loomMermaid.letters()  to wait for before the first drawing, because Mermaid measures the words. It ends after 3 seconds at
                            the latest, and never fails, so that a server of letters that does not answer hides no diagram

   Nothing here is a colour. Mermaid 13 reads its colours from names such as --mermaid-mainBkg, and each of them is tied to a name
   of loom.css below. So a drawing follows the theme, and light or dark, by itself. Do not write colours into themeVariables instead:
   they would stay as they were when it was drawn, and Mermaid does not understand light-dark(). */
(function () {
  'use strict';
  var names = {
    /* boxes */
    'list': 'mainBkg primaryColor secondaryColor tertiaryColor actorBkg stateBkg labelBoxBkgColor '
      + 'taskBkgColor critBkgColor faceColor fillType0 fillType1 fillType2 fillType3 fillType4 fillType5 fillType6 fillType7 packetBlockFillColor',
    'quiet-line': 'nodeBorder primaryBorderColor actorBorder stateBorder labelBoxBorderColor activationBorderColor '
      + 'taskBorderColor doneTaskBorderColor packetBlockStrokeColor',
    'ink': 'nodeTextColor textColor titleColor primaryTextColor actorTextColor stateLabelColor noteTextColor compositeTitleColor '
      + 'classText erRowOddTextColor erRowEvenTextColor taskTextColor taskTextDarkColor critTextColor critBorderColor pieTitleTextColor pieSectionTextColor '
      + 'packetLabelColor packetTitleColor treemapLeafLabelColor',
    /* lines, and the words on them */
    'muted': 'lineColor arrowheadColor signalColor transitionColor',
    'ink-2': 'signalTextColor transitionLabelColor flowchartEdgeLabelColor loopTextColor labelTextColor '
      + 'erEdgeLabelColor classEdgeLabelColor pieLegendTextColor commitLabelColor todayLineColor packetStartByteColor packetEndByteColor',
    'surface': 'background edgeLabelBackground flowchartEdgeLabelBackground stateEdgeLabelBackground '
      + 'sequenceNumberColor rowOdd erMarkerFill pieStrokeColor pieOuterStrokeColor altSectionBkgColor',
    /* groups, notes and what is active */
    'strip': 'clusterBkg compositeBackground compositeTitleBackground altBackground rowEven sectionBkgColor sectionBkgColor2 commitLabelBackground',
    'line': 'clusterBorder actorLineColor noteBorderColor gridColor guideLineColor',
    'quiet-tint': 'noteBkgColor excludeBkgColor',
    'quiet': 'activationBkgColor doneTaskBkgColor',
    /* a gantt: what is at work */
    'act-tint': 'activeTaskBkgColor',
    'act': 'activeTaskBorderColor',
    'letters': 'fontFamily'
  };
  /* The set of colours in its order, each for a line and for a ground. They stand here as whole names, so that a program finds them. */
  var set = [
    ['blue', 'var(--d-blue)', 'var(--d-blue-fill)'], ['green', 'var(--d-green)', 'var(--d-green-fill)'],
    ['violet', 'var(--d-violet)', 'var(--d-violet-fill)'], ['olive', 'var(--d-olive)', 'var(--d-olive-fill)'],
    ['pink', 'var(--d-pink)', 'var(--d-pink-fill)']
  ];
  var tied = '--mermaid-strokeWidth:1.5px;';
  Object.keys(names).forEach(function (name) {
    names[name].split(' ').forEach(function (its) { tied += '--mermaid-' + its + ':var(--' + name + ');'; });
  });
  for (var slice = 0; slice < 12; slice++) tied += '--mermaid-pie' + (slice + 1) + ':' + set[slice % 5][2] + ';';
  /* Mermaid writes its own colours as names, and a colour that the text of a diagram gives to a thing as it is written. So this finds
     the shapes and words that still have the usual colour, and the colours of a text stay. */
  function usual(part) { return '[' + part + '^="var("]'; }
  /* The parts of a box. Mermaid puts them into an "a" when the box has a link, and each sheet of a stack of documents into a "g". */
  function parts(its) { return ':is(' + [its, its + '>a', its + '>g:not([class])', its + '>a>g:not([class])'] + ')>'; }
  /* What a mark such as ":::main" gives to a box or to a group. The small circles are the three dots of a browser window. */
  function mark(name, fill, stroke, width) {
    var its = '.mermaid :is(.node,.cluster,.statediagram-cluster).' + name;
    if (fill) rules.push(parts(its) + usual('fill') + ':not(text,g,circle[r="2.5"]:not([class])){fill:' + fill + '}', its + '>.cluster-label' + usual('fill') + '{fill:var(--ink)}');
    if (stroke) rules.push(parts(its) + usual('stroke') + '{stroke:' + stroke + (width ? ';stroke-width:' + width : '') + '}');
    return its;
  }
  var START = '.mermaid:where([aria-roledescription^=flowchart]) :is(.node,.node>a)>circle:where([r="7"]:only-of-type';
  /* What has no name in Mermaid: corners, the weight of words, and the marks that a text gives to a box with ":::". */
  var rules = [
    'svg.mermaid{' + tied + '}',
    /* Mermaid has a class "label" of its own, and in a page the one of loom.css reaches it. This takes that away again. */
    '.mermaid .label{display:revert-layer;font-size:revert-layer;color:revert-layer}',
    /* The corners of a box. Three shapes keep the ones that Mermaid gives them: a data store, which has lines and no frame, the bar of a
       fork, and a pill. The corners of a pill are half its height. So it is what has a radius, but none that a box has in Mermaid (3, 5
       or 12) and no second one, which only a text can give. A group that is folded up is a box, too, with the corners of a group. */
    '.mermaid :is(.node:not(.cluster),.node:not(.cluster)>a)>rect:is(:not([rx]),[ry],[rx="3"],[rx="5"],[rx="12"]):not(.fork-join,[stroke=none]:has(+path:not([stroke=none]))){rx:var(--round-2);ry:var(--round-2)}',
    '.mermaid rect.actor,.mermaid rect.note{rx:var(--round-2);ry:var(--round-2)}',
    '.mermaid :is(.cluster,.cluster>a)>rect{rx:var(--round);ry:var(--round)}',
    '.mermaid .node text,.mermaid text.actor{font-weight:600}',
    /* The heads of a kanban have the class of the name of a group, on colours of their own. The text of a diagram in a document has the
       class "mermaid", too, so this names the drawing. */
    'svg.mermaid:not([aria-roledescription=kanban]) .cluster-label{font-size:var(--small);font-weight:600}',
    'svg.mermaid:not([aria-roledescription=kanban]) .cluster-label' + usual('fill') + '{fill:var(--muted)}',
    /* The dot at the start of a flowchart has the colour of the one in a diagram of states. Mermaid gives it the colour of a box, and its
       black circle another one. */
    START + '[fill$="_mb)"]){fill:var(--muted)}', START + '[fill$="_mb)"]' + usual('stroke') + '){stroke:var(--muted)}',
    '.mermaid .edgeLabel>rect{stroke:none}',
    '.mermaid .edgeLabel text{font-size:var(--second)}',
    /* A dashed line is an answer, or something that happens only sometimes. So the frame of a loop and the guide lines of a
       journey and of git are not dashed, and the arrow of time is as thin and grey as every arrow. */
    '.mermaid :is(.actor-line,.loopLine,.task-line,.activity-line,line.branch){stroke-width:1.5px;stroke-dasharray:none}',
    '.mermaid :is(.task-line,line.branch){stroke:var(--line)}',
    '.mermaid .activity-line{stroke:var(--muted)}','.mermaid .activity>.arrowhead{fill:var(--muted)}',
    /* pie: Mermaid lets the sheet through its slices */
    '.mermaid .pieCircle{opacity:1}',
    /* er: a table has a square frame of its own above the round one, so its corners are cut off */
    '.mermaid[aria-roledescription=er] .node:has(.divider){clip-path:inset(0 round var(--round-2))}',
    '.mermaid[aria-roledescription=er] .node>g:has(+.divider)>rect{clip-path:inset(1px round 0 0 var(--round-2) var(--round-2))}',
    /* gantt */
    '.mermaid .grid text,.mermaid .tick text{font-size:var(--small)}',
    /* the words of a vertical line, and of a task with a link: Mermaid gives them the colour of the line and a fixed dark blue */
    '.mermaid .vertText{fill:var(--ink-2)}',
    '.mermaid text.clickable{fill:var(--ink);text-decoration:underline}',
    /* mindmap: the middle is neutral, and each branch has a colour */
    '.mermaid .mindmap-edges path{stroke-width:3px}',
    /* the line below a box without brackets, which has no colour of the set */
    '.mermaid .mindmap-node line{stroke:none}',
    '.mermaid .mindmap-node-label{fill:var(--ink)}'
  ];
  mark('main', 'var(--act-tint)', 'var(--act)', '2px');
  /* What a part is doing. state.js puts its circle on the corner. */
  mark('work', 'var(--act-tint)', 'var(--act)', '2px');
  mark('you', '', 'var(--you-edge)', '2px');
  mark('stopped', '', 'var(--ink-2)', '2px');
  mark('done');
  var planned = mark('planned', '', 'var(--line)', '1px');
  rules.push(planned + ' text{font-weight:500}', planned + ' text:is(:not([fill]),' + usual('fill') + '){fill:var(--muted)}');
  rules.push(parts(mark('out')) + '[stroke]{stroke-dasharray:5 4}');
  set.forEach(function (c) { mark(c[0], c[2], c[1]); });
  /* Mermaid numbers the branches of a mindmap and of git, and who takes part in a journey. After the fifth the set begins again.
     It numbers the sections of a timeline with the same classes, and their words are dark in dark, too. */
  var named = '[style*="--mermaid-"]'; /* has the names of loom.css, so not the dark colours of Mermaid */
  var MINDMAP = '.mermaid[aria-roledescription=mindmap]', TIMELINE = '.mermaid[aria-roledescription=timeline]', TREEMAP = '.mermaid[aria-roledescription=treemap]' + named;
  for (var n = 0; n < 12; n++) {
    var line = set[n % 5][1], ground = set[n % 5][2];
    rules.push(
      '.mermaid .section-edge-' + n + ',.mermaid .arrow' + n + '{stroke:' + line + '}',
      MINDMAP + ' .section-' + n + ' .node-bkg{fill:' + ground + ';stroke:' + line + ';stroke-width:1.5px}',
      '.mermaid .commit' + n + ',.mermaid .commit-highlight' + n + '{fill:' + line + ';stroke:' + line + '}',
      '.mermaid .label' + n + '{fill:' + ground + ';stroke:' + line + '}'
    );
  }
  for (var who = 0; who < 24; who++) rules.push('.mermaid .actor-' + who + '{fill:' + set[who % 5][1] + ';stroke:none}');
  rules.push(
    MINDMAP + ' .section-root .node-bkg{fill:var(--list);stroke:var(--quiet-line);stroke-width:1.5px}',
    /* git: what tells a merge, a reverse and a highlight apart lies in the circle, in the colour of the sheet */
    '.mermaid :is(.commit-merge,.commit-highlight-inner){fill:var(--surface);stroke:var(--surface)}',
    '.mermaid .commit-reverse{stroke:var(--surface)}',
    '.mermaid .commit-cherry-pick{fill:var(--surface);stroke:var(--surface)}',
    '.mermaid .commit-cherry-pick:first-child{fill:var(--muted);stroke:var(--muted)}',
    '.mermaid .commit-arrows path{stroke-width:3px}',
    '.mermaid .branchLabel text{fill:var(--ink);font-size:var(--body)}',
    '.mermaid .tag-label-bkg{fill:var(--quiet-tint);stroke:var(--line)}',
    '.mermaid .tag-hole{fill:var(--muted)}',
    '.mermaid .tag-label{fill:var(--ink)}',
    /* journey */
    '.mermaid .face,.mermaid .journey-section rect,.mermaid .task rect{stroke:var(--quiet-line)}',
    '.mermaid :is(.eye,.mouth,.mouth-smile,.mouth-sad){stroke:var(--muted)}',
    '.mermaid :is(.eye,.mouth-smile,.mouth-sad){fill:var(--muted)}',
    '.mermaid .legend{font-size:var(--small)}',
    /* Kinds without the look of Loom. This only makes their words readable in dark, where Mermaid writes them dark, too. */
    TIMELINE + ' .node-bkg{fill:var(--list);stroke:var(--quiet-line);stroke-width:1.5px}',
    TIMELINE + ' text{fill:var(--ink)}', TIMELINE + ' line{stroke:var(--muted)}', TIMELINE + ' .arrowhead{fill:var(--muted)}',
    TIMELINE + ' .timeline-node line{stroke:none}',
    TREEMAP + ' rect.treemapSection{fill:var(--strip);fill-opacity:1;stroke:var(--line);stroke-opacity:1}',
    TREEMAP + ' :is(.treemapSectionLabel,.treemapSectionValue){fill:var(--ink)}',
    /* The flows of a sankey darken what lies below them, so on dark nobody sees them. There they light it up. */
    '.mermaid[aria-roledescription=sankey]:not(' + named + ') .link{mix-blend-mode:screen!important}',
    '.mermaid[aria-roledescription=sankey]:not(' + named + ') .links{stroke-opacity:.4}'
  );
  /* The kinds that follow light and dark by themselves. Every other one has colours that Mermaid writes for light only. So in dark it has
     others, and they are fixed when it is drawn. */
  var follow = ['flowchart-v2', 'flowchart-elk', 'swimlane', 'sequence', 'stateDiagram', 'classDiagram', 'er', 'gantt', 'pie', 'mindmap', 'journey',
    'gitGraph', 'timeline', 'packet', 'quadrantChart', 'block', 'architecture', 'requirement', 'ishikawa', 'wardley', 'zenuml', 'agentflow', 'info'];
  var ownDark = { config: { theme: 'dark', output: { cssVariables: false } } };
  var computer = matchMedia('(prefers-color-scheme: dark)');
  function follows(text) {
    try { return follow.indexOf(mermaid.detectType(text)) >= 0; } catch (e) { return true; /* no diagram: mermaid.render says what is wrong */ }
  }
  function how(text) {
    var page = getComputedStyle(document.documentElement).colorScheme, dark = /dark/.test(page) && (computer.matches || !/light/.test(page));
    return dark && !follows(text) ? ownDark : undefined;
  }
  var again = [];
  function draw(text, call) {
    var last = how(text), busy = new Promise(function (done) { done(call(last)); });
    function turn() {
      var next = how(text);
      if (next !== last) return call(last = next);
    }
    /* One drawing after the other, also after one that failed. The page hears of the first one only. When a later one fails, the drawing
       before it stays. */
    if (!follows(text)) again.push(function () { busy = busy.then(turn, turn).catch(function () {}); });
    return busy;
  }
  function turned() { again.forEach(function (one) { one(); }); }
  computer.addEventListener('change', turned);
  new MutationObserver(turned).observe(document.documentElement, { attributes: true });
  window.loomMermaid = {
    settings: {
      startOnLoad: false, securityLevel: 'strict', suppressErrorRendering: true, theme: 'base',
      /* What the first line of a text (init) cannot change. The first six are those that Mermaid protects by itself. */
      secure: ['secure', 'securityLevel', 'startOnLoad', 'maxTextSize', 'suppressErrorRendering', 'maxEdges',
        'theme', 'themeVariables', 'themeCSS', 'look', 'darkMode', 'fontFamily', 'altFontFamily'],
      /* Mermaid measures the words with these, so they are the letters of loom.css once more. */
      themeVariables: { fontFamily: '"IBM Plex Sans",system-ui,sans-serif', fontSize: '14.5px', commitLabelFontSize: '12.5px', tagLabelFontSize: '12.5px' },
      /* A wide flowchart is made smaller to fit, and its words with it, so the boxes are only as wide as their words. Mermaid itself
         makes none narrower than 120 px. */
      flowchart: { nodeSpacing: 32, rankSpacing: 28, wrappingWidth: 130, minNodeWidth: 40, padding: 12 },
      state: { minNodeWidth: 40 },
      sequence: { mirrorActors: false, height: 44, actorMargin: 56, messageFontSize: 13.5, noteFontSize: 13.5 },
      /* A gantt is made as wide as useWidth and then fitted to the page, so a smaller number gives larger words. */
      gantt: { useWidth: 700, fontSize: 13, sectionFontSize: 13, barHeight: 26, barGap: 6, leftPadding: 90, axisFormat: '%d %b' }
    },
    look: rules.join('\n'),
    how: how,
    draw: draw,
    letters: function () {
      return Promise.race([
        Promise.all([400, 600].map(function (weight) { return document.fonts.load(weight + ' 14px "IBM Plex Sans"'); })),
        new Promise(function (enough) { setTimeout(enough, 3000); })
      ]).catch(function () {});
    }
  };
})();
