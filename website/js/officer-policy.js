// What the officer panel offers each role. This only decides which buttons the PAGE shows. The database enforces the same rules
// (migration 0007, ADR 0011), so a page that is changed or bypassed still cannot record a decision the role may not make.
//
//   officer          approves a normal recommendation; for a case the agent recommends escalating, or any case they disagree with,
//                    can only REFER it to a senior officer (final resolution of an escalated case is not theirs)
//   senior_officer / admin   resolve escalated cases, approve, and override with a written justification
//   auditor          reviews only; no decision buttons
//   role unknown (null)  the page is running without a database (local demo): decisions stay in the page; no override
export const MIN_REASON = 10;
export const REFER_LABEL = 'Refer to senior officer';
export const RESOLVER_ROLES = ['senior_officer', 'admin'];

// The same blank characters the server and database ignore, so the page's count matches theirs.
const EDGE_BLANKS = /^[\s\x1c-\x1f\x85\u180e\u200b-\u200d\u2060]+|[\s\x1c-\x1f\x85\u180e\u200b-\u200d\u2060]+$/g;
export const reasonLength = (reason) => String(reason || '').replace(EDGE_BLANKS, '').length;

export const canResolve = (role) => RESOLVER_ROLES.includes(role);

export function officerControls(role, rec) {
  const escalate = Boolean(rec && rec.escalate);
  const refer = { id: 'refer', decision: 'rejected_escalate', label: REFER_LABEL, needsTicks: false, variant: 'ghost' };
  if (role === 'auditor') {
    return { buttons: [], override: false, note: 'Auditors review investigations and the audit history. They do not run cases or record decisions.' };
  }
  if (!rec) {
    return { buttons: [refer], override: false, note: 'There is no recommendation to approve or override. You can refer the case to a senior officer.' };
  }
  if (canResolve(role)) {
    const approve = { id: 'approve', decision: 'approved', needsTicks: true, variant: 'ok',
      label: escalate ? 'Approve escalation (resolve this case)' : 'Approve recommendation' };
    return { buttons: [approve], override: true, note: escalate ? 'The agent recommends escalation. As a senior officer or admin you can resolve it.' : '' };
  }
  if (escalate) {
    return { buttons: [refer], override: false,
      note: 'The agent recommends escalation. You refer the case; a senior officer or admin makes the final decision.' };
  }
  return { buttons: [{ id: 'approve', decision: 'approved', needsTicks: true, variant: 'ok', label: 'Approve recommendation' },
    { id: 'refer', decision: 'rejected_escalate', label: 'Reject and refer to senior officer', needsTicks: false, variant: 'ghost' }], override: false, note: '' };
}

// Override form check: an action different from the recommendation, a justification of at least MIN_REASON characters, all ticks.
export function overrideReady({ action, reason, ticks }) {
  return Boolean(action) && reasonLength(reason) >= MIN_REASON && ticks === true;
}
