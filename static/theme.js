// Colour theme switcher (remembered in this browser)
const buttons = document.querySelectorAll('.themes button');
function apply(t) {
  document.documentElement.dataset.theme = t;
  buttons.forEach(b => b.setAttribute('aria-pressed', b.dataset.t === t));
  try { localStorage.setItem('theme', t); } catch {}
}
buttons.forEach(b => b.onclick = () => apply(b.dataset.t));
apply(document.documentElement.dataset.theme || 'ocean');
