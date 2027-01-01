// The light and dark switch of the site, at the end of the header. The choice is kept.
// The diagram page makes a switch of its own. The build moves that one into the header, so this script is not loaded there.
// The root of the page holds it in data-theme. The Design System has its five themes there, so on its page it stands in data-mode.
(function () {
  var root = document.documentElement;
  var holds = document.currentScript.dataset.holds || 'theme';
  var forced = (location.search.match(/theme=(light|dark)/) || [])[1];
  var saved = forced;
  try { saved = forced || localStorage.getItem('loom-theme'); } catch (e) {}
  if (saved) root.dataset[holds] = saved;
  var bar = document.querySelector('.site');
  if (!bar) return;
  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'theme-switch';
  function dark() { var t = root.dataset[holds]; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; }
  function label() {
    var d = dark();
    btn.setAttribute('aria-label', d ? 'Switch to light mode' : 'Switch to dark mode');
    btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + (d
      ? '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'
      : '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>') + '</svg><span>' + (d ? 'Light' : 'Dark') + '</span>';
  }
  function hold() {
    var now = root.dataset[holds];
    try { if (now) localStorage.setItem('loom-theme', now); else localStorage.removeItem('loom-theme'); } catch (e) {}
    label();
  }
  btn.addEventListener('click', function () {
    root.dataset[holds] = dark() ? 'light' : 'dark';
    hold();
    document.dispatchEvent(new Event('loom-theme'));
  });
  // The page of the Design System has a choice of its own for the same value.
  new MutationObserver(hold).observe(root, { attributes: true, attributeFilter: ['data-' + holds] });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', label);
  label();
  bar.appendChild(btn);
})();
