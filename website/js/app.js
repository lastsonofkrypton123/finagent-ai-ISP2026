import { h, clear } from './dom.js';
import { createScene } from './scene.js';
import { initSandbox, loadRuns, groupOf, rootText, GROUP_LABELS } from './sandbox.js';
import { createAuth, authConfigured } from './auth.js';
import { initIntake } from './intake.js';
import { buildResults } from './results.js';

const DEFAULTS = {
  teamName: 'ResolveUPI AI',
  boothNumber: '',                // set at the expo, e.g. 'B-12'
  repoUrl: 'https://github.com/lastsonofkrypton123/finagent-ai-ISP2026',
  slidesUrl: '',                  // link to the slides or poster once it exists
  contactEmail: '',               // team contact address, to be chosen by the team
  siteUrl: '',                    // public address for the QR code; defaults to the current address
  requireLoginForTry: true,
  supabaseUrl: '',
  supabaseKey: '',
};
const cfg = { ...DEFAULTS, ...(window.RESOLVEUPI_CONFIG || {}) };
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

/* ---------- Settings shown on the page ---------- */
function applyConfig() {
  $$('[data-cfg]').forEach((el) => { const v = cfg[el.dataset.cfg]; if (v) el.textContent = v; });
  $$('[data-cfg-href]').forEach((el) => { const v = cfg[el.dataset.cfgHref]; if (v && /^https:\/\//.test(v)) el.href = v; });
  $$('[data-cfg-link]').forEach((el) => {
    const v = cfg[el.dataset.cfgLink];
    if (v && /^https?:\/\//.test(v)) el.replaceChildren(h('a', { href: v, rel: 'noopener' }, 'Open the slides or poster'));
  });
  $$('[data-cfg-email]').forEach((el) => {
    const v = cfg[el.dataset.cfgEmail];
    if (v && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)) el.replaceChildren(h('a', { href: 'mailto:' + v }, v));
  });
}

/* ---------- 3D scene ---------- */
const scene = createScene($('#scene'), $('#labels'), { reducedMotion: reduced });
if (!scene) document.documentElement.classList.add('no-webgl');

/* ---------- Pointer tilt on cards ---------- */
if (!reduced && window.matchMedia('(pointer: fine)').matches) {
  document.addEventListener('pointermove', (e) => {
    const card = e.target.closest && e.target.closest('.tilt');
    $$('.tilt').forEach((el) => { if (el !== card) el.style.transform = ''; });
    if (!card) return;
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    card.style.transform = `perspective(900px) rotateX(${(-y * 7).toFixed(2)}deg) rotateY(${(x * 9).toFixed(2)}deg) translateZ(0)`;
  }, { passive: true });
  document.addEventListener('pointerleave', () => $$('.tilt').forEach((el) => { el.style.transform = ''; }));
}

/* ---------- How it works: the step diagram ---------- */
const STEPS = [
  { n: 1, name: 'Complaint', short: 'A customer reports a problem', who: 'The customer', human: false,
    what: 'A customer says a UPI payment failed or was wrongly debited. Complaints can be in English, Hindi or Hinglish.',
    uses: 'The complaint text and when it arrived. Nothing else.',
    status: 'Sample complaints are synthetic. We do not build a live complaint channel.' },
  { n: 2, name: 'Intake', short: 'Reads it and notes the claim', who: 'AI model', human: false,
    what: 'Pulls out what the customer is claiming: the transaction reference, the amount, the date and the problem. Every value must come with an exact quote from the complaint. Gaps stay empty; nothing is guessed. Instructions hidden inside a complaint are ignored.',
    uses: 'No tools and no lookups: it only reads the complaint.',
    status: 'Built and tested against canned model outputs. The real prompt has not been run on a live model.' },
  { n: 3, name: 'Evidence', short: 'Looks in three record systems', who: 'Ordinary code', human: false,
    what: 'Looks up the same transaction in core banking, the UPI switch and the NPCI status record. It only reads. If a record is missing or two records disagree, it keeps that fact instead of smoothing it over.',
    uses: 'Three mock record files joined by one transaction reference.',
    status: 'Built and tested. A proposal (not yet agreed by the team) is to treat this as plain code, not an AI agent.' },
  { n: 4, name: 'Rule check', short: 'Calculates deadline and amount', who: 'Ordinary code', human: false,
    what: 'Works out the deadline, how many days late a reversal was and what amount the cited rule gives. Rules are written down with their source. If a rule is unclear, outdated or missing, the case goes to a person.',
    uses: 'rules.json (five rules, none marked as current) and a calculator with no AI in it.',
    status: 'Built and tested. Currency of the 2019 circular is unverified, so amounts are demonstrations.' },
  { n: 5, name: 'Recommend', short: 'Proposes cause and action', who: 'AI model', human: false,
    what: 'Reads the evidence and rule result and proposes a root cause and an action, from a fixed list. Code then checks that it cited only real evidence, that any amount came from the rule engine and that nothing forbidden was requested. Anything doubtful becomes an escalation.',
    uses: 'The three lookups and the rule check, read only.',
    status: 'A single-agent version is built and runs in mock mode. A live model run has not been done yet.' },
  { n: 6, name: 'Reply draft', short: 'Drafts a message to the customer', who: 'AI model', human: false,
    what: 'Writes a short, careful draft reply in the customer\'s language. It may not promise money, reveal internal findings or ask for a PIN or OTP. It is marked as unsent.',
    uses: 'The recommendation and the original complaint. Sarvam AI writes Hindi and Gujarati drafts.',
    status: 'Built and live-checked on a few cases. A native speaker has not yet reviewed the tone.' },
  { n: 7, name: 'Officer decides', short: 'A person approves or escalates', who: 'A human bank officer', human: true,
    what: 'The officer reads the evidence, the rule and the draft, ticks each warning and then approves, changes or escalates. Only the officer can act. The agent cannot reverse a transaction, move money or contact the customer.',
    uses: 'The case view with the agent\'s trace beside it.',
    status: 'Designed as wireframes; the working screen is not built. The sandbox on this site is a stand-in.' },
];

function buildFlow() {
  const flow = $('#flow');
  const detail = $('#flow-detail');
  const show = (s) => {
    $$('button', flow).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.n === String(s.n))));
    clear(detail).append(
      h('span', { class: 'chip ' + (s.human ? 'chip-ok' : 'chip-gold') }, `Step ${s.n} of ${STEPS.length}`),
      h('h3', { style: 'margin-top:10px' }, s.name),
      h('dl', null,
        h('dt', null, 'What it does'), h('dd', null, s.what),
        h('dt', null, 'Done by'), h('dd', null, s.who),
        h('dt', null, 'Uses'), h('dd', null, s.uses),
        h('dt', null, 'Status today'), h('dd', null, s.status),
        h('dt', null, 'Human approval'), h('dd', null, s.human ? 'Yes: this is the human decision point.' : 'No decision is made here; everything is reviewed at step 7.')));
  };
  STEPS.forEach((s) => {
    flow.append(h('div', { class: 'flow-step' + (s.human ? ' human' : '') },
      h('button', { type: 'button', 'data-n': s.n, 'aria-pressed': 'false', onclick: () => show(s) },
        h('span', { class: 'num' }, s.n), h('b', null, s.name), h('small', null, s.short))));
  });
  show(STEPS[2]);
}

/* ---------- Trust: outcome bars from the recorded runs ---------- */
async function buildOutcomes() {
  const box = $('#outcome-bars');
  try {
    const { runs } = await loadRuns();
    const counts = {};
    runs.forEach((r) => { const k = r.recommendation ? r.recommendation.root_cause : 'none'; counts[k] = (counts[k] || 0) + 1; });
    const max = Math.max(...Object.values(counts));
    const esc = runs.filter((r) => r.recommendation && r.recommendation.escalate).length;
    clear(box);
    Object.entries(counts).sort((a, b) => b[1] - a[1]).forEach(([k, v]) => {
      box.append(h('div', { class: 'bar' }, h('span', null, rootText(k)),
        h('div', { class: 'meter' }, h('span', { style: `transform:scaleX(${v / max})` })), h('b', null, v)));
    });
    box.append(h('p', { class: 'faint', style: 'margin:10px 0 0' }, `${esc} of ${runs.length} runs recommended escalation to a person. Group names: ${Object.values(GROUP_LABELS).join(', ').toLowerCase()}.`));
  } catch (err) {
    clear(box).append(h('p', { class: 'muted' }, 'Run counts need the site to be served over HTTP.'));
  }
}

/* ---------- About: QR code ---------- */
let qrDone = false;
async function buildQr() {
  if (qrDone) return;
  qrDone = true;
  const url = cfg.siteUrl || (location.origin + location.pathname);
  $('#qr-url').textContent = url;
  if (/^https?:\/\/(localhost|127\.|192\.168\.|10\.)/.test(url)) $('#qr-warn').hidden = false;
  try {
    if (!window.qrcode) {
      await new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'vendor/qrcode.js'; s.onload = res; s.onerror = rej; document.head.append(s); });
    }
    const qr = window.qrcode(0, 'M');
    qr.addData(url);
    qr.make();
    const svg = new DOMParser().parseFromString(qr.createSvgTag({ cellSize: 4, margin: 0, scalable: true }), 'image/svg+xml').documentElement;
    $('#qr').replaceChildren(document.importNode(svg, true));
  } catch (err) {
    $('#qr').replaceChildren(h('span', { style: 'color:#000;line-height:1.4;font-size:.9rem' }, 'QR code unavailable'));
  }
}

/* ---------- Auth ---------- */
let auth = null;
let user = null;
let authReady = false;
let nextRoute = 'try';
const authMsg = (kind, text) => { const box = $('#auth-msg'); clear(box); if (text) box.append(h('div', { class: 'msg msg-' + kind }, text)); };

function renderUser() {
  const who = $('#who');
  who.hidden = !user;
  $('#signout').hidden = !user;
  $('#signin').hidden = Boolean(user);
  if (user) who.textContent = user.email || 'Signed in';
}

function onAuthChange(event, session) {
  user = session ? session.user : null;
  renderUser();
  if (event === 'PASSWORD_RECOVERY') { setMode('recover'); location.hash = '#login'; return; }
  if (event === 'SIGNED_IN' && currentRoute() === 'login') location.hash = '#' + nextRoute;
  else route();
}

let mode = 'in';
function setMode(m) {
  mode = m;
  const recover = m === 'recover';
  $('#tab-in').setAttribute('aria-selected', String(m === 'in'));
  $('#tab-up').setAttribute('aria-selected', String(m === 'up'));
  $('.tabs').hidden = recover;
  $('#email').closest('.field').hidden = recover;
  $('#forgot-row').hidden = m !== 'in';
  $('#h-login').textContent = recover ? 'Choose a new password' : 'Welcome';
  $('#auth-submit').textContent = recover ? 'Save new password' : m === 'in' ? 'Sign in' : 'Create account';
  $('#password').autocomplete = m === 'in' ? 'current-password' : 'new-password';
  authMsg('', '');
}

function wireLogin() {
  $('#tab-in').addEventListener('click', () => setMode('in'));
  $('#tab-up').addEventListener('click', () => setMode('up'));
  $('#pw-toggle').addEventListener('click', (e) => {
    const input = $('#password');
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    e.currentTarget.textContent = show ? 'Hide' : 'Show';
    e.currentTarget.setAttribute('aria-pressed', String(show));
  });
  $('#signout').addEventListener('click', async () => { if (auth) await auth.signOut(); location.hash = '#home'; });
  $('#forgot').addEventListener('click', async () => {
    const email = $('#email').value.trim();
    if (!email) return authMsg('err', 'Type your email above first, then choose Forgot your password.');
    if (!auth) return authMsg('info', 'Sign-in is not configured on this server.');
    const { error } = await auth.resetPassword(email);
    authMsg(error ? 'err' : 'ok', error ? auth.friendly(error) : 'If that email has an account, a reset link is on its way.');
  });
  $('#google-btn').addEventListener('click', async () => {
    if (!auth) return authMsg('info', 'Sign-in is not configured on this server.');
    const { error } = await auth.signInWithGoogle();
    if (error) authMsg('err', /provider is not enabled|unsupported provider/i.test(error.message || '') ? 'Google sign-in is not enabled on this Supabase project yet.' : auth.friendly(error));
  });
  $('#auth-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!auth) return authMsg('info', 'Sign-in is not set up on this server yet. The team needs to add the Supabase URL and publishable key (see website/README.md).');
    const email = $('#email').value.trim();
    const password = $('#password').value;
    if (mode !== 'recover' && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return authMsg('err', 'Please enter a valid email address.');
    if (password.length < 8) return authMsg('err', 'Use a password of at least 8 characters.');
    const btn = $('#auth-submit');
    btn.disabled = true;
    authMsg('', '');
    try {
      if (mode === 'recover') {
        const { error } = await auth.setPassword(password);
        if (error) return authMsg('err', auth.friendly(error));
        authMsg('ok', 'Password updated. You are signed in.');
        setMode('in');
        location.hash = '#' + nextRoute;
      } else if (mode === 'in') {
        const { error } = await auth.signIn(email, password);
        if (error) return authMsg('err', auth.friendly(error));
        $('#password').value = '';
      } else {
        const { data, error } = await auth.signUp(email, password);
        if (error) return authMsg('err', auth.friendly(error));
        $('#password').value = '';
        if (!data.session) authMsg('ok', 'Almost there: we sent a confirmation link to your email. Open it, then sign in here.');
      }
    } catch (err) {
      authMsg('err', auth ? auth.friendly(err) : 'Something went wrong.');
    } finally {
      btn.disabled = false;
    }
  });
  if (!authConfigured(cfg)) {
    authMsg('info', 'Sign-in is not set up on this server yet. The team needs to add the Supabase project URL and publishable key (see website/README.md). The public pages work without it.');
  }
}

/* ---------- Router ---------- */
const VIEWS = ['intro', 'home', 'how', 'try', 'pricing', 'trust', 'about', 'login'];
const TITLES = { intro: 'Welcome', home: 'ResolveUPI AI: UPI dispute resolution agent', how: 'How it works', try: 'Try it', pricing: 'Pricing', trust: 'Trust and limits', about: 'Team and contact', login: 'Sign in' };
let sandbox = null;
let sandboxStarted = false;
let intakeStarted = false;
let lastRoute = null;

function currentRoute() {
  const r = location.hash.replace(/^#\/?/, '').split('?')[0];
  if (!r) return 'intro';   // a fresh visit opens on the title screen
  return VIEWS.includes(r) ? r : 'home';
}

function route() {
  let r = currentRoute();
  const locked = r === 'try' && cfg.requireLoginForTry && !user;
  $$('.view').forEach((v) => { v.hidden = v.dataset.view !== r; });
  $$('[data-nav]').forEach((a) => { if (a.dataset.nav === r) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  document.title = (r === 'home' ? '' : TITLES[r] + ' | ') + 'ResolveUPI AI' + (r === 'home' ? ': UPI dispute resolution agent' : '');
  document.body.dataset.route = r;
  if (scene) scene.setPose(r);

  if (r === 'try') {
    $('#try-gate').hidden = !locked;
    $('#try-app').hidden = locked;
    if (!locked && !intakeStarted && location.protocol !== 'file:') {
      intakeStarted = true;
      initIntake({ root: $('#live-intake'), getToken: () => (auth ? auth.accessToken() : Promise.resolve(null)), isSignedIn: () => Boolean(user) });
    }
    if (!locked && !sandboxStarted && location.protocol !== 'file:') {
      sandboxStarted = true;
      initSandbox({ listEl: $('#case-list'), runEl: $('#run'), officer: user && user.email, reducedMotion: reduced }).then((s) => { sandbox = s; });
    }
  }
  if (r === 'login') {
    if (user) { location.hash = '#' + nextRoute; return; }
  }
  if (r === 'about') buildQr();
  if (r !== lastRoute) {
    window.scrollTo(0, 0);
    const heading = $(`[data-view="${r}"] h1`);
    if (heading) { heading.setAttribute('tabindex', '-1'); heading.focus({ preventScroll: true }); }
    lastRoute = r;
  }
}

document.addEventListener('click', (e) => {
  const a = e.target.closest && e.target.closest('a[data-next]');
  if (a) nextRoute = a.dataset.next;
  const tryLink = e.target.closest && e.target.closest('a[href="#try"]');
  if (tryLink) nextRoute = 'try';
});
window.addEventListener('hashchange', route);

/* ---------- Start ---------- */
applyConfig();
buildFlow();
buildOutcomes();
buildResults($('#results-dash'));
wireLogin();
setMode('in');
route();
if (location.protocol === 'file:') {
  document.body.prepend(h('div', { class: 'banner', style: 'position:relative;z-index:50;margin:70px 20px 0' },
    h('strong', null, 'Open this site through a web server. '), 'Browsers block the 3D scene and data files when a page is opened straight from a folder. Run: python tools/serve_website.py'));
}
createAuth(cfg, onAuthChange).then((a) => {
  auth = a;
  authReady = true;
  if (a && a.session) { user = a.session.user; renderUser(); }
  if (a) history.replaceState(null, '', location.pathname + location.hash);
  route();
}).catch((err) => {
  console.warn('Sign-in service unavailable:', err.message);
  authReady = true;
  authMsg('err', 'The sign-in service could not be loaded.');
});
