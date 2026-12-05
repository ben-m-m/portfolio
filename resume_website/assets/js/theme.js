// Theme toggle. The initial theme is applied by an inline script in <head>
// so the page never flashes the wrong colours.
(() => {
  const root = document.documentElement;
  const button = document.getElementById('theme-toggle');
  if (!button) return;
  const sync = () => button.setAttribute('aria-pressed', String(root.classList.contains('light')));
  sync();
  button.addEventListener('click', () => {
    const next = root.classList.toggle('light') ? 'light' : 'dark';
    sync();
    try { localStorage.setItem('theme', next); } catch (e) { /* private mode */ }
  });
})();
