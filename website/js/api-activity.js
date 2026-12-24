// The API Activity panel: the calls one investigation made, as the server recorded them. Text only, never markup.
import { h } from './dom.js';

const SOURCE = { core_banking: 'Core banking (simulated)', upi_switch: 'UPI switch (simulated)', npci_status: 'NPCI status (simulated)' };
const AGENT = { intake: 'Intake', decision: 'Decision', reply: 'Communication' };
const TYPE = { llm: 'LLM API', rest: 'REST API, not an LLM', local: 'Local file, no API' };
const TRANSPORT = { network: ['ok', 'real network call'], loopback: ['gold', 'real HTTP, this computer'], test_stub: ['warn', 'test stub'],
  local_file: ['warn', 'local file, no network'], not_sent: ['warn', 'not sent'] };

export function apiActivity(calls, mock) {
  const list = calls || [];
  const count = (kind) => list.filter((c) => c.kind === kind && c.transport !== 'not_sent').length;
  const rows = list.map((c) => {
    const [tone, label] = TRANSPORT[c.transport] || ['warn', c.transport];
    return h('tr', {},
      h('td', {}, String(c.at || '').slice(11, 23)),
      h('td', {}, TYPE[c.kind] || c.kind),
      h('td', {}, SOURCE[c.system] || c.system,
        c.model ? h('div', { class: 'faint' }, c.model) : null,
        c.agent ? h('div', { class: 'faint' }, (AGENT[c.agent] || c.agent) + ' Agent' + (c.role === 'secondary' ? ', secondary provider' : '')) : null,
        c.fallback_reason ? h('div', {}, h('span', { class: 'tag tag-warn' }, 'fallback: ' + c.fallback_reason)) : null),
      h('td', {}, h('code', {}, (c.method ? c.method + ' ' : '') + c.path || '–'),
        c.response ? h('details', {}, h('summary', {}, 'Response (identifiers masked)'), h('pre', {}, JSON.stringify(c.response, null, 2))) : null),
      h('td', {}, c.status == null ? '–' : String(c.status), h('div', { class: 'faint' }, String(c.outcome || '').replace(/_/g, ' '))),
      h('td', {}, c.latency_ms == null ? '–' : c.latency_ms + ' ms'),
      h('td', {}, h('span', { class: 'tag tag-' + tone }, label)));
  });
  return h('div', { class: 'panel stage api-activity' }, h('h3', {}, 'API Activity ',
    h('span', { class: 'faint' }, count('llm') + ' LLM call(s), ' + count('rest') + ' non-LLM REST call(s). The banking service is simulated: it is not a real bank or NPCI.')),
  mock ? h('p', { class: 'muted' }, 'Mock mode: scripted models made no LLM API call.') : null,
  list.length ? h('div', { class: 'table-wrap' }, h('table', {},
    h('thead', {}, h('tr', {}, ...['Time', 'Type', 'Source system', 'Method and path', 'HTTP status', 'Latency', 'How'].map((t) => h('th', { scope: 'col' }, t)))),
    h('tbody', {}, ...rows)))
    : h('p', { class: 'muted' }, 'No API calls were recorded for this investigation.'));
}
