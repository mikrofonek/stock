'use strict';
for (const form of document.querySelectorAll('[data-restore]')) {
  const file = form.querySelector('[type=file]');
  const status = form.querySelector('[role=status]');
  const progress = form.querySelector('progress');
  const submit = form.querySelector('[type=submit]');
  const cancel = form.querySelector('[data-cancel]');
  let upload = null;
  let abort = false;
  const csrf = form.querySelector('[name=csrf]').value;
  async function api(url, data, extra = {}) {
    const r = await fetch(url, {method: 'POST', headers: {'X-CSRF-Token': csrf, ...extra}, body: data});
    const result = await r.json();
    if (!r.ok) throw new Error(result.error || 'Operace selhala.');
    return result;
  }
  cancel.addEventListener('click', () => { abort = true; status.textContent = 'Rušení nahrávání…'; });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const f = file.files[0];
    if (!f || f.size > 5000000000) { status.textContent = 'Vyberte zálohu do 5 GB.'; return; }
    submit.disabled = true;
    cancel.hidden = false;
    abort = false;
    try {
      const start = await api('/backup-api/start', JSON.stringify({size: f.size}), {'Content-Type': 'application/json'});
      upload = start.id;
      progress.max = f.size;
      for (let offset = 0; offset < f.size;) {
        if (abort) throw new Error('Nahrávání bylo zrušeno. Data zůstala zachována.');
        status.textContent = 'Nahrávání zálohy: ' + Math.floor(offset * 100 / f.size) + ' %';
        const part = f.slice(offset, Math.min(offset + start.chunk, f.size));
        const next = await api('/backup-api/chunk/' + upload, part, {'Content-Type': 'application/octet-stream', 'X-Upload-Offset': String(offset)});
        offset = next.offset;
        progress.value = offset;
      }
      if (abort) throw new Error('Nahrávání bylo zrušeno.');
      cancel.hidden = true;
      status.textContent = 'Záloha je nahraná. Probíhá bezpečná obnova…';
      const result = await api('/backup-api/restore/' + upload, JSON.stringify({password: form.querySelector('[name=password]').value, confirm: form.querySelector('[name=confirm]').checked ? 'yes' : ''}), {'Content-Type': 'application/json'});
      form.querySelector('[name=password]').value = '';
      upload = null;
      while (true) {
        await new Promise(resolve => setTimeout(resolve, 500));
        const r = await fetch('/backup-api/status/' + result.job);
        const job = await r.json();
        if (!r.ok) throw new Error(job.error);
        status.textContent = job.stage + (job.error ? ' ' + job.error : '');
        progress.max = job.total;
        progress.value = job.done;
        if (job.finished) {
          if (job.success) { window.location.assign('/'); return; }
          throw new Error(status.textContent);
        }
      }
    } catch (error) {
      if (upload) { await api('/backup-api/cancel/' + upload, '').catch(() => {}); upload = null; }
      status.textContent = error.message;
    } finally { submit.disabled = false; cancel.hidden = true; }
  });
}
