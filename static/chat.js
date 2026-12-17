const log = document.getElementById('log'), quick = document.getElementById('quick'), input = document.getElementById('msg');
let state = {}, busy = false;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

function bubble(who, html) {
  const el = document.createElement('div');
  el.className = 'msg ' + who; el.innerHTML = html;
  log.append(el); log.scrollTop = log.scrollHeight;
  return el;
}

function card(r) {
  let h = `<div class="banner ${r.color}"><h2>${esc(r.level)}</h2><p>${esc(r.message)}</p></div>`;
  r.predictions.forEach(p => h += `<div class="pred"><b>${esc(p.name)}</b><em>${p.score}%</em><div class="bar"><u style="width:${p.score}%"></u></div></div>`);
  const p = r.predictions[0];
  if (p) h += `<p><strong>Consult:</strong> ${esc(p.specialist)}</p><ul>${p.advice.map(a => `<li>${esc(a)}</li>`).join('')}</ul>
    <p class="note">Match score only, not a diagnosis.</p>`;
  return h;
}

async function send(text) {
  if (busy || !text.trim()) return;
  busy = true; quick.innerHTML = '';
  bubble('me', esc(text));
  const typing = bubble('them', '<span class="dots">● ● ●</span>');
  try {
    const res = await fetch('/api/chat', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({message: text, state})});
    const d = await res.json();
    state = d.state; typing.innerHTML = esc(d.reply);
    say(d.reply + (d.result ? '. ' + d.result.level + '. ' + d.result.message : ''));
    if (d.result) bubble('them wide', card(d.result));
    d.options.forEach(o => { const b = document.createElement('button'); b.textContent = o; b.onclick = () => send(o); quick.append(b); });
  } catch { typing.textContent = 'Connection problem. Please try again. In an emergency call 112.'; }
  busy = false; log.scrollTop = log.scrollHeight;
}

document.getElementById('send').addEventListener('submit', e => { e.preventDefault(); const t = input.value; input.value = ''; send(t); });
function start() {
  state = {}; log.innerHTML = ''; quick.innerHTML = '';
  bubble('them', 'Hi! I am <b>Medi</b> 👋 Tell me what you are feeling. I am not a doctor. For emergencies call 112.');
  ['I have fever and body ache', 'I have sneezing and a runny nose', 'I have a headache'].forEach(o => {
    const b = document.createElement('button'); b.textContent = o; b.onclick = () => send(o); quick.append(b); });
}
document.getElementById('new').onclick = start;

// Voice output
const speakBtn = document.getElementById('speak');
let voiceOn = false;
function say(text) {
  if (!voiceOn || !window.speechSynthesis) return;
  speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance(text.replace(/[⚠️→👋]/g, ' ')));
}
speakBtn.onclick = () => {
  voiceOn = !voiceOn; speakBtn.textContent = voiceOn ? '🔊 Voice on' : '🔇 Voice off';
  speakBtn.setAttribute('aria-pressed', voiceOn); if (!voiceOn) window.speechSynthesis?.cancel();
};

// Voice input (Chrome / Edge, needs internet)
const mic = document.getElementById('mic'), Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!Recognition) mic.hidden = true;
else {
  const rec = new Recognition(); rec.lang = 'en-IN';
  mic.onclick = () => { try { rec.start(); mic.classList.add('live'); } catch { rec.stop(); } };
  rec.onresult = e => send(e.results[0][0].transcript);
  rec.onend = () => mic.classList.remove('live');
  rec.onerror = () => bubble('them', 'I could not hear you. Please check the microphone permission or type instead.');
}
start();
