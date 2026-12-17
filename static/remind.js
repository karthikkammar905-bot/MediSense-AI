// Shows a pop-up when a medicine reminder is due (while the site is open)
const shown = new Set();
async function checkReminders() {
  try {
    const list = await (await fetch('/api/reminders')).json();
    const now = new Date().toTimeString().slice(0, 5);
    list.filter(r => r.at === now && !r.taken && !shown.has(r.id + now)).forEach(r => {
      shown.add(r.id + now);
      const t = document.getElementById('toast');
      t.textContent = `💊 Reminder: ${r.name} ${r.note ? '(' + r.note + ')' : ''}`;
      t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 20000);
      if (window.Notification && Notification.permission === 'granted') new Notification('Medicine reminder', {body: r.name});
    });
  } catch {}
}
document.getElementById('allow')?.addEventListener('click', () => window.Notification && Notification.requestPermission());
checkReminders(); setInterval(checkReminders, 20000);
