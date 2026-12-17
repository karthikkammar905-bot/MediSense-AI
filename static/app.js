const form = document.getElementById('form'), box = document.getElementById('result');
const checked = () => [...form.querySelectorAll('input[type=checkbox]:checked')].map(c => c.value);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
form.addEventListener('change', () => document.getElementById('count').textContent = checked().length + ' selected');
form.addEventListener('reset', () => setTimeout(() => location.reload()));

form.addEventListener('submit', async e => {
  e.preventDefault();
  const v = id => document.getElementById(id).value;
  box.innerHTML = '<div class="empty"><div class="spin"></div><p>Analysing…</p></div>';
  try {
    const res = await fetch('/api/assess', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({age: v('age'), days: v('days'), severity: v('severity'), text: v('text'), symptoms: checked()})});
    const d = await res.json();
    if (!res.ok) throw new Error(d.error);
    show(d);
  } catch (err) {
    box.innerHTML = `<div class="banner grey"><h2>Could not analyse</h2><p>${esc(err.message)}</p></div>`;
  }
  if (innerWidth < 900) box.scrollIntoView({behavior: 'smooth'});
});

function show(d) {
  let h = `<div class="banner ${d.color}"><small>Recommendation</small><h2>${esc(d.level)}</h2><p>${esc(d.message)}</p></div>`;
  if (d.alerts.length) h += `<h3>Danger signs detected</h3><div class="tags">${d.alerts.map(a => `<span class="warn">${esc(a)}</span>`).join('')}</div>`;
  h += `<h3>Symptoms understood</h3><div class="tags">${d.symptoms.map(s => `<span>${esc(s)}</span>`).join('') || 'None'}</div>`;
  if (d.predictions.length) {
    h += '<h3>Possible conditions (model match score)</h3>';
    d.predictions.forEach((p, i) => {
      h += `<details ${i ? '' : 'open'}><summary><b>${esc(p.name)}</b><em>${p.score}%</em><div class="bar"><u style="width:${p.score}%"></u></div></summary>
        <p><strong>Consult:</strong> ${esc(p.specialist)}</p><p><strong>Matched:</strong> ${esc(p.matched.join(', ') || '-')}</p>
        <ul>${p.advice.map(a => `<li>${esc(a)}</li>`).join('')}</ul></details>`;
    });
    h += '<p class="note">The score shows how closely your symptoms match the training data. It is not the chance that you have the disease.</p>';
  }
  h += '<button class="btn ghost" onclick="print()">🖨 Save / print report</button>';
  box.innerHTML = h;
}
