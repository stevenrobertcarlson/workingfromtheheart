/* Cookie choice for EU and UK visitors: Analytics stays off until they say yes.
   Visitors are recognised by time zone, so no location lookup is needed.
   Load before the Analytics tag. */
(() => {
  const id = 'G-FMD4VX3XDJ', off = 'ga-disable-' + id;
  const has = (c) => document.cookie.split('; ').includes(c);
  let tz = '';
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch {}
  const europe = /^Europe\/|^Atlantic\/(Azores|Canary|Madeira|Reykjavik|Faroe)$|^Asia\/(Nicosia|Famagusta)$/.test(tz);
  const optedOut = has('wfth_notrack=1') || /[?&]notrack=1/.test(location.search);
  if (europe && !has('wfth_consent=yes')) window[off] = true;

  const site = location.hostname.endsWith('workingfromtheheart.com') ? '; Domain=workingfromtheheart.com' : '';
  function choose(yes) {
    document.cookie = 'wfth_consent=' + (yes ? 'yes' : 'no') + '; Max-Age=15552000; Path=/; SameSite=Lax; Secure' + site;
    window[off] = !yes || optedOut;
    if (yes) { if (europe && !optedOut) location.reload(); return; } // reload so Analytics starts normally
    for (const c of document.cookie.split('; ')) {
      const name = c.split('=')[0];
      if (/^_ga(_|$)/.test(name)) for (const d of ['', site]) document.cookie = name + '=; Max-Age=0; Path=/' + d;
    }
  }

  function show() {
    if (document.getElementById('wfth-consent')) return;
    const style = document.createElement('style');
    style.textContent = `
#wfth-consent{position:fixed;inset:auto 16px 16px 16px;z-index:1000;box-sizing:border-box;max-width:560px;margin:0 auto;padding:20px 24px;background:#fff;border:1px solid #b0bec5;border-radius:32px;font:400 17px/1.5 "Plus Jakarta Sans",sans-serif;color:#333;text-align:left}
#wfth-consent p{margin:0 0 14px;font:inherit;color:inherit}
#wfth-consent a{color:#1c7c7d;text-decoration:underline}
#wfth-consent div{display:flex;flex-wrap:wrap;gap:10px}
#wfth-consent button{flex:1 1 160px;width:auto;min-height:48px;margin:0;padding:0 20px;background:#0f4c5c;color:#fff;border:0;border-radius:32px;font:600 17px/1.2 "Plus Jakarta Sans",sans-serif;cursor:pointer}
#wfth-consent button:hover{background:#0b3b47}
#wfth-consent button:focus-visible{outline:2px solid #1c7c7d;outline-offset:3px}`;
    const box = document.createElement('section');
    box.id = 'wfth-consent';
    box.setAttribute('aria-label', 'Cookie choice');
    box.innerHTML = '<p>May I count your visit? Google Analytics uses cookies to show me which pages help. It stays off unless you say yes. <a href="https://workingfromtheheart.com/privacy/">Privacy</a></p><div><button type="button" data-yes="1">Yes, count me</button><button type="button" data-yes="">No, thanks</button></div>';
    box.addEventListener('click', (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      choose(Boolean(b.dataset.yes));
      box.remove(); style.remove();
    });
    document.head.append(style);
    document.body.append(box);
  }
  window.wfthCookieChoice = show;

  const ready = () => { if (europe && !optedOut && !has('wfth_consent=yes') && !has('wfth_consent=no')) show(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
})();
