// Run after the dashboard captures the original HTML. A saved copy starts in Auto.
(() => {
  const root = document.documentElement;
  const hosted = document.body.classList.contains('audit-dashboard');
  const automatic = hosted ? 'site' : 'auto';
  const system = matchMedia('(prefers-color-scheme: dark)');
  const field = document.createElement('fieldset');
  field.innerHTML = '<legend>Theme</legend><div class="choices theme-options">' +
    (hosted ? '<button type="button" data-theme="site" title="Follow the website theme">Site</button>' :
              '<button type="button" data-theme="auto" title="Follow the system theme">Auto</button>') +
    '<button type="button" data-theme="light">Light</button>' +
    '<button type="button" data-theme="dark">Dark</button></div>';
  document.querySelector('.settings .downloadHeading').before(field);

  // Preserve the globe's own colors and lighten only the lettering beside it.
  document.body.insertAdjacentHTML('beforeend', `
    <svg width="0" height="0" style="position:absolute" aria-hidden="true">
      <defs><filter id="dashboard-wordmark" color-interpolation-filters="sRGB">
        <feColorMatrix x="19%" width="81%" values="
          0 0 0 0 .94   0 0 0 0 .93   0 0 0 0 .90   0 0 0 1 0" result="text"/>
        <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="text"/></feMerge>
      </filter></defs>
    </svg>`);

  const buttons = field.querySelectorAll('button');
  let mode = automatic;
  function updateTheme() {
    const prefersDark = hosted ? root.classList.contains('dark-mode-html') : system.matches;
    document.body.classList.toggle('dashboard-dark', mode === 'dark' || (mode === automatic && prefersDark));
    for (const button of buttons) {
      button.setAttribute('aria-pressed', String(button.dataset.theme === mode));
    }
  }
  for (const button of buttons) {
    button.addEventListener('click', () => {
      mode = button.dataset.theme;
      updateTheme();
    });
  }
  if (hosted) {
    new MutationObserver(updateTheme).observe(root, {attributes: true, attributeFilter: ['class']});
  } else {
    system.addEventListener('change', updateTheme);
  }
  updateTheme();
})();
