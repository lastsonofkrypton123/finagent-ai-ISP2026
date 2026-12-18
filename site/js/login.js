/* Login page: sign in, create an account, or ask for a password-reset email, through ResolveAuth (Supabase Auth). */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("form"), msg = $("msg"), submit = $("submit"), email = $("email"), password = $("password");
  const params = new URLSearchParams(location.search);
  let mode = params.get("mode") === "signup" ? "signup" : "signin";
  const dest = () => (params.get("next") === "try" ? "index.html#try" : "index.html");

  function say(text, bad) { msg.textContent = text; msg.classList.toggle("is-error", Boolean(bad)); }
  function setMode(m) {
    mode = m;
    $("tab-in").setAttribute("aria-selected", String(m === "signin"));
    $("tab-up").setAttribute("aria-selected", String(m === "signup"));
    $("h-login").textContent = m === "signin" ? "sign in" : "create account";
    submit.textContent = m === "signin" ? "sign in" : "create account";
    password.autocomplete = m === "signin" ? "current-password" : "new-password";
    say("");
  }
  document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  setMode(mode);

  if (!ResolveAuth.configured()) {
    const n = $("setup-note");
    n.hidden = false;
    n.textContent = "Sign-in is not set up on this copy of the site: add the Supabase project URL and anon key in site/js/config.js.";
    submit.disabled = true; $("forgot").disabled = true;
  }

  ResolveAuth.session().then((s) => { if (s) location.replace(dest()); });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const em = email.value.trim(), pw = password.value;
    if (!/^\S+@\S+\.\S+$/.test(em)) return say("Enter a valid email address.", true);
    if (pw.length < 8) return say("Use a password of at least 8 characters.", true);
    submit.disabled = true; say("Working on it...");
    try {
      if (mode === "signin") { await ResolveAuth.signIn(em, pw); location.replace(dest()); return; }
      const r = await ResolveAuth.signUp(em, pw);
      if (r.session) { location.replace(dest()); return; }
      say("Account created. Check your email to confirm it, then sign in.");
      setMode("signin"); say("Account created. Check your email to confirm it, then sign in.");
    } catch (err) {
      say(err.message || "Something went wrong. Try again.", true);
    } finally { submit.disabled = !ResolveAuth.configured(); }
  });

  $("forgot").addEventListener("click", async () => {
    const em = email.value.trim();
    if (!/^\S+@\S+\.\S+$/.test(em)) return say("Enter your email above first.", true);
    try { await ResolveAuth.resetPassword(em); say("If that email has an account, a reset link is on its way."); }
    catch (err) { say(err.message, true); }
  });
})();
