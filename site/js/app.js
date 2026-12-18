/* ResolveUPI AI site: view routing, 3D scenes, config, QR, account state, example run and sandbox.
 * All recorded-run text is inserted with textContent, never innerHTML. */
(function () {
  "use strict";
  const cfg = window.SITE_CONFIG || {};
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, props, children) {
    const n = document.createElement(tag);
    for (const k in props || {}) {
      if (k === "class") n.className = props[k]; else if (k === "text") n.textContent = props[k]; else n.setAttribute(k, props[k]);
    }
    (children || []).forEach((c) => c && n.append(c));
    return n;
  }

  /* ---- views ------------------------------------------------------------------------------ */
  const VIEWS = $$("[data-view]").map((v) => v.id);
  const TITLES = { overview: "investigate UPI disputes with evidence", how: "how it works", try: "try it", proof: "proof", team: "team" };
  function show(id, move) {
    if (!VIEWS.includes(id)) id = "overview";
    $$("[data-view]").forEach((v) => { v.hidden = v.id !== id; });
    $$("[data-nav]").forEach((a) => { if (a.closest(".nav__list")) { if (a.dataset.nav === id) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); } });
    document.title = `ResolveUPI AI: ${TITLES[id]}`;
    if (move) { window.scrollTo(0, 0); }
    window.dispatchEvent(new Event("resize")); // canvases that were hidden measure themselves again
  }
  window.addEventListener("hashchange", () => show(location.hash.slice(1), true));
  show(location.hash.slice(1), false);

  /* ---- config values --------------------------------------------------------------------- */
  $$("[data-cfg]").forEach((n) => { const v = cfg[n.dataset.cfg]; if (v) n.textContent = v; else n.classList.add("missing"); });
  $$("[data-cfg-link]").forEach((n) => {
    const v = cfg[n.dataset.cfgLink];
    if (v) { const a = el("a", { href: v, text: v.replace(/^https?:\/\//, "") }); n.textContent = ""; n.append(a); } else n.classList.add("missing");
  });
  $$("[data-cfg-mail]").forEach((n) => {
    const v = cfg[n.dataset.cfgMail];
    if (v) { n.textContent = ""; n.append(el("a", { href: "mailto:" + v, text: v })); } else n.classList.add("missing");
  });
  if (cfg.repoUrl) { const a = $("#repo-link"); a.href = cfg.repoUrl; a.textContent = cfg.repoUrl.replace(/^https?:\/\//, ""); }

  /* ---- QR code ---------------------------------------------------------------------------- */
  (function drawQr() {
    const box = $("#qr"), label = $("#qr-url");
    let url = cfg.siteUrl, note = "";
    if (!url && /^https?:$/.test(location.protocol)) {
      url = location.origin + location.pathname.replace(/index\.html$/, "");
      if (/^(localhost|127\.|\[::1\])/.test(location.hostname)) note = " (works only on this computer: set siteUrl in config.js before the expo)";
    }
    if (!url) { label.textContent = "set siteUrl in site/js/config.js to show the code"; return; }
    try { box.innerHTML = QR.svg(url); label.textContent = url + note; } // QR.svg output is generated locally from the address
    catch (e) { label.textContent = "address too long for the built-in QR code: " + url; }
  })();

  /* ---- 3D scenes ---------------------------------------------------------------------------- */
  const heroScene = ResolveScene.create($("#scene-hero"), { labels: true, zoom: 1 });
  const stepButtons = $$("#steps button");
  const howScene = ResolveScene.create($("#scene-how"), {
    labels: true, zoom: 1,
    onSelect: (i) => stepButtons.forEach((b, k) => { if (k === i) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current"); }),
  });
  stepButtons.forEach((b, i) => {
    const row = b.closest("li");
    row.addEventListener("click", () => howScene.select(i));
    row.addEventListener("mouseenter", () => howScene.setActive(i));
    b.addEventListener("focus", () => howScene.setActive(i));
  });
  howScene.select(0);

  /* ---- account state ---------------------------------------------------------------------- */
  const account = $("#account");
  function setSignedIn(session) {
    account.textContent = "";
    if (session) {
      account.append(el("span", { class: "readout", text: session.email || "signed in" }));
      const out = el("button", { class: "btn btn--ghost", type: "button", text: "sign out" });
      out.addEventListener("click", async () => { await ResolveAuth.signOut(); setSignedIn(null); });
      account.append(out);
    } else {
      account.append(el("a", { class: "btn btn--ghost", href: "login.html", text: "sign in" }));
    }
    $("#gate").hidden = Boolean(session);
    $("#live").hidden = !session;
  }
  setSignedIn(ResolveAuth.peek() ? ResolveAuth.peek() : null);
  ResolveAuth.session().then(setSignedIn);

  /* ---- recorded runs ---------------------------------------------------------------------- */
  const RUNS = (window.WALKTHROUGH && window.WALKTHROUGH.runs) || [];
  const SCENARIO = {
    "C-DEV-007": "payment failed, money returned late",
    "C-DEV-016": "payment failed, money not returned",
    "C-DEV-009": "customer says it failed, it succeeded",
    "C-DEV-001": "one system has no record",
    "C-DEV-003": "records disagree on the amount",
  };
  const words = (s) => String(s || "").replace(/_/g, " ");
  const rs = (n) => "Rs " + Number(n).toLocaleString("en-IN");

  function stepLine(step) {
    const call = step.call || {}, r = step.result || {};
    if (step.error) return { head: "step failed", body: step.error };
    if (call.tool === "evaluate_rule") {
      if (r.status === "calculated") {
        return { head: "rule check: calculated", body: `deadline ${r.deadline_date}, ${r.delay_days} days late, ${rs(r.amount_inr)} under ${r.rule_id}. Rule currency: ${r.currency_status}.` };
      }
      return { head: `rule check: ${words(r.status)}`, body: (r.reasons && r.reasons.join(" ")) || "" };
    }
    const rec = r.record || {};
    let facts = "";
    if (r.system === "core_banking") facts = `debit ${rs(rec.debit_amount)}, ${words(rec.debit_status)}, reversal ${words(rec.reversal_status)}`;
    else if (r.system === "upi_switch") facts = `amount ${rs(rec.amount)}, status ${words(rec.status)}, code ${rec.response_code}`;
    else if (r.system === "npci_status") facts = `status ${words(rec.npci_status)}, settlement ${words(rec.settlement_status)}`;
    if (r.status !== "success") facts = r.message || words(r.status);
    return { head: `${words(r.system || call.tool)}: ${words(r.status)}`, body: facts, evidence: r.evidence_id || "" };
  }

  function colInput(run) {
    return el("section", { class: "run__col", "aria-label": "input" }, [
      el("h4", { text: "input" }),
      el("p", { class: "readout", text: `${run.complaint_id}, received ${run.received_at.slice(0, 10)}, language hint ${run.language_hint}` }),
      el("blockquote", { text: run.complaint_text }),
      el("p", { class: "readout", text: "Shown exactly as received, not translated." }),
    ]);
  }
  function stepItem(step) {
    const s = stepLine(step);
    return el("li", {}, [el("strong", { text: s.head }), el("span", { text: s.body }), s.evidence ? el("code", { text: s.evidence }) : null]);
  }
  function outputBlock(run) {
    const rec = run.recommendation, box = el("div", { class: "out" });
    if (!rec) { box.append(el("p", { text: "No recommendation. The case goes to a person: " + (run.reasons || []).join(" ") })); return box; }
    box.append(el("p", { class: "out__head", text: words(rec.expected_action) }));
    box.append(el("p", { class: "readout", text: "cause: " + words(rec.root_cause) + (rec.escalate ? ", escalated to a person" : "") }));
    if (rec.rule_id) box.append(el("p", { text: `Rule ${rec.rule_id}. Compensation worked out by code: ${rec.compensation_inr != null ? rs(rec.compensation_inr) : "none"}. Rule currency is unverified, so this is a labelled demonstration only.` }));
    box.append(el("p", { class: "readout", text: "evidence: " + ((rec.evidence_ids || []).join(", ") || "none cited") }));
    box.append(el("h5", { text: "customer reply draft, not sent" }));
    box.append(el("p", { class: "draft", text: rec.customer_reply_draft }));
    box.append(el("p", { class: "readout", text: "This reply text is canned by the scripted stand-in model." }));
    return box;
  }
  function renderStatic(container, run) {
    container.textContent = "";
    const list = el("ol", { class: "log" });
    run.steps.forEach((st) => list.append(stepItem(st)));
    container.append(colInput(run),
      el("section", { class: "run__col", "aria-label": "agent steps" }, [el("h4", { text: "agent steps" }), list]),
      el("section", { class: "run__col", "aria-label": "output" }, [el("h4", { text: "output" }), outputBlock(run)]));
  }

  const example = RUNS.find((r) => r.complaint_id === "C-DEV-007") || RUNS[0];
  if (example) renderStatic($("#run-example"), example); else $("#run-example").textContent = "The example data failed to load.";

  /* ---- sandbox ---------------------------------------------------------------------------- */
  const picker = $("#picker");
  let chosen = RUNS[0] ? RUNS[0].complaint_id : null;
  RUNS.forEach((r) => {
    const b = el("button", { type: "button", class: "pick", "aria-pressed": String(r.complaint_id === chosen), "data-id": r.complaint_id }, [
      el("span", { class: "pick__id", text: r.complaint_id }), el("span", { text: SCENARIO[r.complaint_id] || "sample case" })]);
    b.addEventListener("click", () => {
      chosen = r.complaint_id;
      $$(".pick", picker).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      resetRun();
    });
    picker.append(b);
  });

  const live = $("#run-live"), decide = $("#decide"), status = $("#run-status");
  let timer = 0, current = null;
  function resetRun() { clearTimeout(timer); live.textContent = ""; decide.hidden = true; status.textContent = ""; $("#run").disabled = false; current = null; }

  function showDecision(run) {
    const rec = run.recommendation, flags = $("#flags");
    flags.querySelectorAll("label").forEach((l) => l.remove());
    const list = [];
    if (rec && rec.escalate) list.push("The agent did not decide this case: records are missing or disagree, so it asks a person.");
    const rule = run.steps.find((s) => s.call && s.call.tool === "evaluate_rule" && s.result && s.result.labels);
    if (rule) rule.result.labels.forEach((t) => list.push(t));
    list.push("The customer reply is a draft. It has not been sent.");
    list.forEach((t, i) => {
      const cb = el("input", { type: "checkbox", id: "flag" + i });
      cb.addEventListener("change", sync);
      flags.append(el("label", { class: "check", for: "flag" + i }, [cb, el("span", { text: t })]));
    });
    $("#approve").textContent = rec && rec.escalate ? "confirm escalation" : "approve recommendation";
    $("#escalate").hidden = Boolean(rec && rec.escalate);
    $("#reason").value = ""; $("#decision-out").textContent = "";
    decide.hidden = false; sync();
    current = run;
  }
  function sync() {
    const all = $$("#flags input").every((c) => c.checked);
    const rec = current && current.recommendation;
    $("#approve").disabled = !all;
    $("#escalate").disabled = !(all && $("#reason").value.trim().length >= 3);
    if (rec && rec.escalate) $("#approve").disabled = !all;
  }
  $("#reason").addEventListener("input", sync);
  function record(text) {
    $("#decision-out").textContent = text + " Recorded in this tab only. Nothing was sent, reversed or paid.";
    $("#approve").disabled = true; $("#escalate").disabled = true;
  }
  $("#approve").addEventListener("click", () => record(current && current.recommendation && current.recommendation.escalate ? "Officer confirmed the escalation." : "Officer approved the recommendation."));
  $("#escalate").addEventListener("click", () => record("Officer escalated the case with a reason."));

  $("#run").addEventListener("click", () => {
    const run = RUNS.find((r) => r.complaint_id === chosen);
    if (!run) return;
    resetRun();
    $("#run").disabled = true;
    status.textContent = "Replaying a recorded run. No live model is called.";
    const list = el("ol", { class: "log" });
    const stepsCol = el("section", { class: "run__col", "aria-label": "agent steps" }, [el("h4", { text: "agent steps" }), list]);
    const outCol = el("section", { class: "run__col", "aria-label": "output" }, [el("h4", { text: "output" })]);
    live.append(colInput(run), stepsCol, outCol);
    let i = 0;
    const gap = reduceMotion() ? 0 : 650;
    (function next() {
      if (i < run.steps.length) { list.append(stepItem(run.steps[i++])); timer = setTimeout(next, gap); return; }
      outCol.append(outputBlock(run));
      status.textContent = "Run finished. Waiting for the officer.";
      showDecision(run);
      $("#run").disabled = false;
    })();
  });

  /* ---- demo video, if one has been recorded --------------------------------------------- */
  const vid = $("#demo-video");
  vid.addEventListener("loadedmetadata", () => { vid.hidden = false; $("#demo-shot").hidden = true; });
  vid.load();
})();
