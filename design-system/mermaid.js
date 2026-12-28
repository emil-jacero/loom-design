/* mermaid.js: how Mermaid looks in every product of Loom.

   It goes with Mermaid 13.0.0. The page of the Design System shows each kind, so look there before a product takes another version.

     loomMermaid.settings   for mermaid.initialize
     loomMermaid.look       the styles of a drawing. They stand once in the page, or beside the drawing when it has a tree of its
                            own (shadow root)

   Nothing here is a colour. Mermaid 13 reads its colours from names such as --mermaid-mainBkg, and each of them is tied to a name
   of loom.css below. So a drawing follows the theme, and light or dark, by itself. Do not write colours into themeVariables instead:
   they would stay as they were when it was drawn, and Mermaid does not understand light-dark(). */
(function () {
  'use strict';
  var names = {
    /* boxes */
    'list': 'mainBkg primaryColor secondaryColor tertiaryColor actorBkg stateBkg labelBoxBkgColor',
    'quiet-line': 'nodeBorder primaryBorderColor actorBorder stateBorder labelBoxBorderColor activationBorderColor',
    'ink': 'nodeTextColor textColor titleColor primaryTextColor actorTextColor stateLabelColor noteTextColor compositeTitleColor',
    /* lines, and the words on them */
    'muted': 'lineColor arrowheadColor signalColor transitionColor',
    'ink-2': 'signalTextColor transitionLabelColor flowchartEdgeLabelColor loopTextColor labelTextColor',
    'surface': 'background edgeLabelBackground flowchartEdgeLabelBackground stateEdgeLabelBackground',
    /* groups, notes and what is active */
    'strip': 'clusterBkg compositeBackground compositeTitleBackground altBackground',
    'line': 'clusterBorder actorLineColor noteBorderColor',
    'quiet-tint': 'noteBkgColor',
    'quiet': 'activationBkgColor',
    'letters': 'fontFamily'
  };
  var tied = '--mermaid-strokeWidth:1.5px;';
  Object.keys(names).forEach(function (name) {
    names[name].split(' ').forEach(function (its) { tied += '--mermaid-' + its + ':var(--' + name + ');'; });
  });
  /* What has no name in Mermaid: corners, the weight of words, and the marks that a text gives to a box with ":::". */
  var rules = [
    'svg.mermaid{' + tied + '}',
    '.mermaid .node>rect,.mermaid rect.actor,.mermaid rect.note{rx:var(--round-2);ry:var(--round-2)}',
    '.mermaid .cluster>rect{rx:var(--round);ry:var(--round)}',
    '.mermaid .node text,.mermaid text.actor{font-weight:600}',
    '.mermaid .cluster-label{font-size:var(--small);font-weight:600;fill:var(--muted)}',
    '.mermaid .edgeLabel>rect{stroke:none}',
    '.mermaid .edgeLabel text{font-size:var(--second)}',
    '.mermaid .actor-line{stroke-width:1.5px}',
    '.mermaid .main>:not(text){fill:var(--act-tint);stroke:var(--act);stroke-width:2px}',
    '.mermaid .out>:not(text){stroke-dasharray:5 4}'
  ];
  window.loomMermaid = {
    settings: {
      startOnLoad: false, securityLevel: 'strict', suppressErrorRendering: true, theme: 'base',
      /* Mermaid measures the words with these, so they are the letters of loom.css once more. */
      themeVariables: { fontFamily: '"IBM Plex Sans",system-ui,sans-serif', fontSize: '14.5px' },
      flowchart: { nodeSpacing: 32, rankSpacing: 48, wrappingWidth: 180 },
      sequence: { mirrorActors: false, height: 44, actorMargin: 56, messageFontSize: 13.5, noteFontSize: 13.5 }
    },
    look: rules.join('\n')
  };
})();
