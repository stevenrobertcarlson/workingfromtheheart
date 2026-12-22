// Friday call signup: posts to the SendFox "The Free Support Call" form (list: Pulse).
// Used by /friday-call/ and every question page. Invisible reCAPTCHA, as on SendFox's own form;
// it loads only when someone starts using the form.
{
  const SITEKEY = '6Lemwu0UAAAAAJghn3RQZjwkYxnCTuYDCAcrJJ7S';
  const BLOCKED = 'This is taking too long. Please try again. If it keeps happening, turn off your ad blocker for this page.';
  const form = document.getElementById('optin');
  const status = document.getElementById('status');
  const button = form.querySelector('button');
  const label = button.textContent;
  let widget = null, script = null, sending = false, timer = null;

  form.noValidate = true;   // our own messages; without JavaScript the browser checks the fields

  const say = (text, isError) => { status.textContent = text; status.classList.toggle('error', Boolean(isError)); };
  const reset = () => { clearTimeout(timer); sending = false; button.disabled = false; button.textContent = label; };
  const fail = (text) => { reset(); say(text, true); };
  const reject = (field, text) => { field.setAttribute('aria-invalid', 'true'); say(text, true); field.focus(); };

  window.signupReady = () => {
    widget = grecaptcha.render('rc', {
      sitekey: SITEKEY,
      size: 'invisible',
      callback: () => { clearTimeout(timer); window.gtag?.('event', 'signup_submit', { form_name: 'friday_call' }); form.submit(); },
      'error-callback': () => fail('Verification failed. Please try again.'),
      'expired-callback': reset,
    });
    if (sending) grecaptcha.execute(widget);
  };

  const loadCheck = () => {
    if (script) return;
    script = document.createElement('script');
    script.src = 'https://www.google.com/recaptcha/api.js?onload=signupReady&render=explicit';
    script.async = true;
    script.onerror = () => { script.remove(); script = null; if (sending) fail(BLOCKED); };
    document.head.append(script);
  };

  form.addEventListener('focusin', loadCheck);
  form.addEventListener('input', (event) => { event.target.removeAttribute('aria-invalid'); say(''); });
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    if (sending) return;
    if (!form.email.value || !form.email.checkValidity()) return reject(form.email, 'Please enter a valid email address.');
    if (!form.gdpr.checked) return reject(form.gdpr, 'Please tick the box to continue.');
    say('');
    sending = true;
    button.disabled = true;
    button.textContent = 'Sending…';
    timer = setTimeout(() => fail(BLOCKED), 12000);
    if (widget === null) loadCheck(); else grecaptcha.execute(widget);
  });
  // Coming back with the browser's Back button: make the form usable again.
  window.addEventListener('pageshow', (event) => { if (event.persisted) { reset(); if (widget !== null) grecaptcha.reset(widget); } });
}
