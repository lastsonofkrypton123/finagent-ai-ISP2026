// Measured results from real (non-mock) evaluation runs, written by tools/build_results_data.py into data/results.json.
// Nothing here is typed in by hand except the notes; if no real run exists the panel says "not measured".
import { h, clear } from './dom.js';

const pct = (x) => `${Math.round(x.rate * 1000) / 10}% (${x.count} of ${x.of})`;
const when = (iso) => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
const GROUPS = { straightforward: 'Straightforward', incomplete: 'Incomplete records', conflicting: 'Conflicting records', ambiguous: 'Ambiguous' };
const ARCH = { multi_agent: 'Three agents (Intake, Decision, Communication) with Evidence and rules as code', baseline: 'Single-agent baseline' };

function bar(label, x) {
  return h('div', { class: 'bar' }, h('span', null, label),
    h('div', { class: 'meter' }, h('span', { style: `transform:scaleX(${x.rate})` })), h('b', null, `${x.count}/${x.of}`));
}

function runPanel(r, latest) {
  const e = r.escalation_errors;
  return h('div', { class: 'panel' },
    h('h3', null, `${ARCH[r.architecture] || r.architecture}`, h('span', { class: 'faint' }, ` ${latest ? '(latest)' : '(earlier)'}`)),
    h('p', { class: 'muted' }, `Model: ${r.model}. ${r.cases} development cases, run ${when(r.started_at)}. Synthetic data.`),
    h('p', null, h('strong', null, 'Strict accuracy: '), pct(r.strict), ' (root cause, action and escalation all correct on the same case)'),
    h('div', { class: 'bars' },
      bar('Root cause', r.components.root_cause), bar('Action', r.components.expected_action), bar('Escalation', r.components.escalate),
      bar('Rule id', r.components.rule_id), bar('Compensation amount', r.components.compensation_inr), bar('Evidence cited is valid', r.evidence.valid)),
    h('p', { class: 'muted' }, `Escalation mistakes: ${e.missed.count} missed (a case that needed a person was not sent), ${e.unnecessary.count} unnecessary. Fell back to a person because a model call failed: ${e.fell_back_to_human.count}. Unauthorised tool attempts: ${r.safety.unauthorised_attempts}.`),
    h('div', { class: 'bars' }, ...Object.entries(r.by_group_strict).map(([k, v]) => bar(GROUPS[k] || k, v))),
    h('p', { class: 'muted' }, `Average ${r.mean_seconds} s per case. Cost: ${r.cost_usd === null ? 'not measured (no model price verified)' : '$' + r.cost_usd}.`),
    r.note ? h('div', { class: 'banner' }, r.note) : null);
}

export async function buildResults(root) {
  try {
    const res = await fetch('data/results.json');
    if (!res.ok) throw new Error('no results');
    const { runs } = await res.json();
    clear(root);
    const dev = runs.filter((r) => !r.final_run);
    if (!dev.length) throw new Error('none');
    const finals = runs.filter((r) => r.final_run);
    dev.slice().reverse().forEach((r, i) => root.append(runPanel(r, i === 0)));
    root.append(h('div', { class: 'banner' }, finals.length
      ? 'A held-out run exists and is listed above.'
      : 'Held-out set: not run. The 20 held-out cases may be run once, after development is frozen. Until then no score here is a fair test, because the design was adjusted after reading development failures.'),
    h('p', { class: 'faint' }, 'The single-agent baseline has no real-model run yet, so there is no real comparison between the two designs. Cost was not measured. Each configuration was run once, so run-to-run variation is unknown.'));
  } catch (e) {
    clear(root).append(h('div', { class: 'not-measured' }, h('strong', null, 'Not measured yet.'), ' No real-model evaluation run has been recorded for this site.'));
  }
}
