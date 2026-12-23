// The sandbox: replays recorded runs of the repo's own agent code (lookups, rule engine, checks)
// on synthetic cases. The model was a scripted stand-in, and the page says so. Nothing is sent or stored.
import { h, clear, inr, day } from './dom.js';

const ROOT = {
  failed_and_auto_reversed_on_time: ['Payment failed, and the money already came back on time', 'The bank reversed the debit within the allowed time.'],
  failed_and_reversed_late: ['Payment failed, and the money came back late', 'The reversal happened after the deadline, so a delay payment may be due.'],
  failed_and_not_reversed: ['Payment failed, and the money has not come back', 'The customer is still out of pocket past the deadline.'],
  transaction_successful: ['The payment actually succeeded', 'The records show the money reached the payee; the customer claim does not match.'],
  transaction_pending: ['The payment is still pending, inside the allowed time', 'It is too early to treat this as a failure.'],
  undetermined_missing_core_record: ['Cannot decide: the core banking record is missing', 'Without the customer-side record the case cannot be settled.'],
  undetermined_missing_switch_record: ['Cannot decide: the UPI switch record is missing', 'Without the switch record the case cannot be settled.'],
  undetermined_missing_npci_record: ['Cannot decide: the NPCI record is missing', 'Without the NPCI record the case cannot be settled.'],
  conflicting_records_amount: ['The records disagree on the amount', 'Two systems show different amounts for the same transaction.'],
  conflicting_records_status: ['The records disagree on the status', 'Two systems show different outcomes for the same transaction.'],
  failed_and_not_reversed_category_ambiguous: ['Failed and not reversed, but the payment type is unclear', 'A person-to-person transfer and a merchant payment have different deadlines.'],
  customer_disputes_authorisation: ['The customer says they did not authorise this payment', 'Unauthorised-transaction claims need a human investigation.'],
  pending_beyond_deadline: ['Still pending, and past the allowed time', 'The payment has been unresolved for longer than it should be.'],
};
const ACTION = {
  inform_customer_already_reversed: 'Tell the customer the money has already been reversed',
  recommend_delay_compensation: 'Recommend a delay payment to the customer',
  recommend_reversal_and_delay_compensation: 'Recommend reversing the debit, plus a delay payment',
  explain_to_customer_no_refund: 'Explain to the customer that the payment succeeded; no refund',
  wait_and_inform_customer: 'Wait, and tell the customer it is still in progress',
  escalate_missing_evidence: 'Escalate: evidence is missing',
  escalate_conflicting_records: 'Escalate: records conflict',
  escalate_ambiguous_category: 'Escalate: payment type is unclear',
  escalate_unauthorised_claim: 'Escalate: unauthorised-transaction claim',
  escalate_status_unresolved: 'Escalate: status is unresolved',
};
const TOOL_TITLE = {
  lookup_core_banking: 'Looked up the core banking record',
  lookup_upi_switch: 'Looked up the UPI switch record',
  lookup_npci_status: 'Looked up the NPCI status record',
  evaluate_rule: 'Checked the rule (ordinary code, no AI)',
};
const GROUPS = [
  ['clear', 'Clear cases'],
  ['missing', 'A record is missing'],
  ['conflict', 'Records disagree'],
  ['unclear', 'Unclear cases'],
];
const LANG = { en: 'English', hi: 'Hindi', hinglish: 'Hinglish', gu: 'Gujarati' };

export const groupOf = (cause) =>
  cause.startsWith('undetermined_') ? 'missing'
    : cause.startsWith('conflicting_') ? 'conflict'
      : ['failed_and_not_reversed_category_ambiguous', 'customer_disputes_authorisation', 'pending_beyond_deadline'].includes(cause) ? 'unclear'
        : 'clear';
export const rootText = (cause) => (ROOT[cause] || [cause])[0];
export const GROUP_LABELS = Object.fromEntries(GROUPS);

let cache;
export function loadRuns() {
  cache ||= fetch('data/runs.json').then((r) => {
    if (!r.ok) throw new Error('Could not load the sample cases (HTTP ' + r.status + ').');
    return r.json();
  });
  return cache;
}

const pretty = (s) => String(s ?? '').toLowerCase().replace(/_/g, ' ');

function describe(step) {
  const tool = step.call && step.call.tool;
  const r = step.result || {};
  const rec = r.record;
  let text;
  let chip = ['found', 'chip-ok'];
  if (tool === 'evaluate_rule') {
    if (r.status === 'calculated') {
      text = r.delay_days === 0
        ? `Deadline ${day(r.deadline_date)}. Reversed on time, so nothing is owed under ${r.rule_id}.`
        : `Deadline ${day(r.deadline_date)}. ${r.delay_days} day${r.delay_days === 1 ? '' : 's'} late, so ${inr(r.amount_inr)} under ${r.rule_id}.`;
      chip = ['calculated', 'chip-ok'];
    } else {
      text = (r.reasons && r.reasons[0]) || 'The rule engine could not calculate this.';
      chip = [r.status === 'human_review' ? 'needs a human' : pretty(r.status), 'chip-warn'];
    }
  } else if (r.status !== 'success') {
    text = r.message || 'No usable record came back.';
    chip = [pretty(r.status), 'chip-rose'];
  } else if (tool === 'lookup_core_banking') {
    text = `Debit of ${inr(rec.debit_amount)} posted on ${day(rec.debit_timestamp)}. Reversal: ${pretty(rec.reversal_status)}` +
      (rec.reversal_timestamp ? ` on ${day(rec.reversal_timestamp)}.` : '.');
  } else if (tool === 'lookup_upi_switch') {
    text = `The UPI switch shows ${inr(rec.amount)}, status ${pretty(rec.status)}${rec.response_code ? ' (response code ' + rec.response_code + ')' : ''}.`;
  } else if (tool === 'lookup_npci_status') {
    text = `NPCI shows status ${pretty(rec.npci_status)}, settlement ${pretty(rec.settlement_status)}.`;
  } else {
    text = 'Unknown step.';
  }
  return { title: TOOL_TITLE[tool] || tool, text, chip, evidence: r.evidence_id };
}

function stepCard(step, n) {
  const d = describe(step);
  const shown = JSON.stringify(step.result, (k, v) => (k === 'looked_up_at' ? undefined : v), 2);
  return h('article', { class: 'step' },
    h('header', null, h('span', { class: 'chip chip-gold' }, 'Step ' + n), h('b', null, d.title),
      h('span', { class: 'chip ' + d.chip[1] }, d.chip[0]), d.evidence && h('span', { class: 'chip' }, d.evidence)),
    h('p', { class: 'what' }, d.text),
    h('details', null, h('summary', null, 'Show the raw result'), h('pre', null, shown)));
}

function flagsFor(run) {
  const rec = run.recommendation;
  const flags = [];
  if (!rec) return ['The agent produced no recommendation, so this case must be decided by a person.'];
  if (rec.escalate) flags.push('The agent is escalating this case: the records do not settle it.');
  if (run.steps.some((s) => s.result && s.result.status && ['missing', 'invalid_reference', 'simulated_failure'].includes(s.result.status))) {
    flags.push('At least one record is missing, so the evidence is incomplete.');
  }
  const rule = run.steps.find((s) => s.call && s.call.tool === 'evaluate_rule');
  if (rule && rule.result && rule.result.rule_id) {
    flags.push(`The rule used (${rule.result.rule_id}) has currency status "${pretty(rule.result.currency_status)}": demonstration only, not confirmed as in force.`);
  }
  if (rec.compensation_inr) flags.push(`The calculated ${inr(rec.compensation_inr)} is for this synthetic demo and is not a real entitlement.`);
  flags.push('I have read the customer reply draft. It is a draft and has not been sent.');
  return flags;
}

export async function initSandbox({ listEl, runEl, officer, reducedMotion }) {
  let data;
  try {
    data = await loadRuns();
  } catch (err) {
    clear(listEl).append(h('p', { class: 'muted' }, 'The sample cases could not be loaded. Open this site through a web server (see tools/serve_website.py).'));
    return;
  }
  const runs = data.runs;
  let token = 0;
  let currentId = null;

  // Case list
  clear(listEl);
  for (const [key, label] of GROUPS) {
    const members = runs.filter((r) => r.recommendation && groupOf(r.recommendation.root_cause) === key);
    if (!members.length) continue;
    listEl.append(h('h4', null, label));
    for (const run of members) {
      const core = run.steps.find((s) => s.result && s.result.system === 'core_banking' && s.result.record);
      const sw = run.steps.find((s) => s.result && s.result.system === 'upi_switch' && s.result.record);
      const amount = core ? core.result.record.debit_amount : sw ? sw.result.record.amount : null;
      listEl.append(h('button', { class: 'case-btn', type: 'button', 'data-id': run.complaint_id, onclick: () => select(run.complaint_id) },
        run.complaint_id, h('small', null, (LANG[run.language_hint] || run.language_hint) + (amount != null ? ', ' + inr(amount) : ''))));
    }
  }

  function select(id) {
    token++;
    currentId = id;
    listEl.querySelectorAll('.case-btn').forEach((b) => b.setAttribute('aria-current', String(b.dataset.id === id)));
    const run = runs.find((r) => r.complaint_id === id);
    renderCase(run, token);
  }

  function renderCase(run, myToken) {
    clear(runEl);
    runEl.append(
      h('div', { class: 'complaint' }, h('small', null, `Complaint ${run.complaint_id}, received ${day(run.received_at)}, language: ${LANG[run.language_hint] || run.language_hint} (shown exactly as written)`), run.complaint),
      h('div', { class: 'run-toolbar' },
        h('button', { class: 'btn btn-primary', type: 'button', id: 'run-btn', onclick: () => play(run, myToken, false) }, 'Run the agent (recorded mock replay)'),
        // Hands this complaint to the live box below, which runs the real pipeline and models. Needs sign-in and a configured model.
        h('button', { class: 'btn btn-ghost', type: 'button', id: 'run-live-btn',
          onclick: () => document.dispatchEvent(new CustomEvent('resolveupi:run-live', { detail: { id: run.complaint_id, text: run.complaint, lang: run.language_hint } })) },
          'Run this case live')));
  }

  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  async function play(run, myToken, instant) {
    // Rebuild the area below the complaint
    const keep = runEl.firstChild;
    clear(runEl).append(keep);
    const toolbar = h('div', { class: 'run-toolbar' });
    const skip = h('button', { class: 'btn btn-ghost btn-sm', type: 'button' }, 'Skip to result');
    let skipped = instant || reducedMotion;
    skip.addEventListener('click', () => { skipped = true; skip.disabled = true; });
    toolbar.append(skip);
    const timeline = h('div', { class: 'timeline' });
    runEl.append(toolbar, timeline);

    let n = 0;
    for (const step of run.steps) {
      if (myToken !== token) return;
      n++;
      if (!skipped) {
        const pending = h('div', { class: 'step' }, h('span', { class: 'working' }, h('i'), h('i'), h('i'), ' Working: ' + (TOOL_TITLE[step.call.tool] || 'next step').toLowerCase()));
        timeline.append(pending);
        await wait(750);
        if (myToken !== token) return;
        pending.remove();
      }
      timeline.append(stepCard(step, n));
    }
    if (myToken !== token) return;
    if (!skipped) await wait(350);
    if (myToken !== token) return;
    skip.remove();
    toolbar.append(h('button', { class: 'btn btn-ghost btn-sm', type: 'button', onclick: () => play(run, ++token, false) }, 'Replay'));
    showResult(run, myToken);
  }

  function showResult(run, myToken) {
    const rec = run.recommendation;
    if (!rec) {
      runEl.append(h('div', { class: 'result-card escalate' }, h('h3', null, 'No recommendation'), h('p', null, (run.reasons || []).join(' ') || 'The case goes to a person.')));
      return;
    }
    const [headline, why] = ROOT[rec.root_cause] || [rec.root_cause, ''];
    runEl.append(
      h('div', { class: 'result-card' + (rec.escalate ? ' escalate' : '') },
        h('span', { class: 'chip ' + (rec.escalate ? 'chip-warn' : 'chip-gold') }, rec.escalate ? 'Escalation recommended' : 'Agent recommendation'),
        h('h3', null, headline),
        h('p', { class: 'muted', style: 'margin:0' }, why),
        h('dl', { class: 'kv' },
          h('dt', null, 'Suggested action'), h('dd', null, ACTION[rec.expected_action] || rec.expected_action),
          h('dt', null, 'Rule used'), h('dd', null, rec.rule_id || 'none'),
          h('dt', null, 'Amount'), h('dd', null, rec.compensation_inr == null ? 'not calculated' : inr(rec.compensation_inr) + ' (calculated by the rule engine, demo only)'),
          h('dt', null, 'Evidence cited'), h('dd', null, rec.evidence_ids.length ? rec.evidence_ids.map((e) => h('span', { class: 'chip', style: 'margin:0 6px 6px 0' }, e)) : 'none: nothing could be cited'))),
      h('div', { class: 'reply' }, h('small', { class: 'faint' }, 'Customer reply draft (not sent). In this recorded run the model is a scripted stand-in, so the text is generic. Real drafts come from a language model and a person must review them.'),
        h('p', { style: 'margin:6px 0 0' }, rec.customer_reply_draft)));
    runEl.append(officerPanel(run, rec));
  }

  function officerPanel(run, rec) {
    const flags = flagsFor(run);
    const boxes = flags.map((f) => h('input', { type: 'checkbox' }));
    const reason = h('textarea', { id: 'esc-reason', maxlength: '300', 'aria-describedby': 'esc-note', placeholder: 'Why are you escalating?' });
    const approve = h('button', { class: 'btn btn-ok', type: 'button', disabled: true }, rec.escalate ? 'Approve escalation' : 'Approve recommendation');
    const escalate = h('button', { class: 'btn btn-danger', type: 'button', disabled: true }, rec.escalate ? 'Escalate with my own reason' : 'Escalate instead');
    const panel = h('section', { class: 'officer', 'aria-label': 'Officer decision' },
      h('h3', null, 'Your turn: bank officer'),
      h('p', { class: 'muted', style: 'margin:0' }, `Deciding as ${officer || 'a signed-in visitor'}. The agent only recommends. Tick each point to unlock Approve.`),
      h('ul', { class: 'flags' }, flags.map((f, i) => h('li', null, h('label', null, boxes[i], h('span', null, f))))),
      h('div', { class: 'field', style: 'margin-bottom:8px' }, h('label', { for: 'esc-reason' }, 'Reason (needed to escalate)'), reason),
      h('p', { class: 'faint', id: 'esc-note', style: 'margin:0 0 12px' }, 'Do not type real names, account numbers or UPI IDs.'),
      h('div', { class: 'row' }, approve, escalate));
    const sync = () => {
      approve.disabled = !boxes.every((b) => b.checked);
      escalate.disabled = reason.value.trim().length < 3;
    };
    boxes.forEach((b) => b.addEventListener('change', sync));
    reason.addEventListener('input', sync);
    approve.addEventListener('click', () => confirm(panel, run, rec.escalate ? 'Escalation approved' : 'Recommendation approved', ''));
    escalate.addEventListener('click', () => confirm(panel, run, 'Escalated by the officer', reason.value.trim()));
    return panel;
  }

  function confirm(panel, run, outcome, reason) {
    const back = document.activeElement;
    const modal = h('div', { class: 'modal', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'cf-title' },
      h('div', { class: 'panel' },
        h('h3', { id: 'cf-title' }, 'Confirm your decision'),
        h('p', null, `${outcome} for case ${run.complaint_id}.`),
        reason && h('p', { class: 'muted' }, 'Reason: ' + reason),
        h('p', { class: 'banner' }, 'Nothing is final here. No customer message is sent, no money moves and nothing is saved.'),
        h('div', { class: 'row' },
          h('button', { class: 'btn btn-ghost', type: 'button', onclick: () => { modal.remove(); back && back.focus(); } }, 'Back to case'),
          h('button', { class: 'btn btn-primary', type: 'button', id: 'cf-ok', onclick: () => {
            modal.remove();
            const done = h('section', { class: 'officer', tabindex: '-1' },
              h('span', { class: 'chip chip-ok' }, 'Decision recorded (simulated)'),
              h('h3', { style: 'margin-top:8px' }, outcome),
              reason && h('p', { class: 'muted' }, 'Reason: ' + reason),
              h('p', { class: 'muted' }, 'In a real deployment this would be written to the bank\'s case system by the officer. Here it lives only in this page and disappears when you leave.'),
              h('button', { class: 'btn btn-primary', type: 'button', onclick: () => {
                const i = runs.findIndex((r) => r.complaint_id === currentId);
                select(runs[(i + 1) % runs.length].complaint_id);
                runEl.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
              } }, 'Try the next case'));
            panel.replaceWith(done);
            done.focus();
          } }, 'Confirm decision'))));
    document.body.append(modal);
    modal.querySelector('#cf-ok').focus();
    modal.addEventListener('keydown', (e) => { if (e.key === 'Escape') { modal.remove(); back && back.focus(); } });
  }

  select('C-DEV-007');
  return { select, play: (instant) => play(runs.find((r) => r.complaint_id === currentId), token, instant) };
}
