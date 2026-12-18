/* Supabase Auth over its REST API (GoTrue), with no SDK, so there is nothing to load from a CDN.
 * Endpoints used: /auth/v1/signup, /auth/v1/token, /auth/v1/logout, /auth/v1/recover, /auth/v1/user.
 * The session lives in localStorage on this device only.
 * Note: signing in gates the sandbox screen in the browser. The sample data it shows is synthetic and public in
 * the repository, so this is an access control for the demo, not a protection of secret data. */
(function () {
  "use strict";
  const KEY = "resolveupi.session";
  const cfg = () => window.SITE_CONFIG || {};
  const configured = () => Boolean(cfg().supabaseUrl && cfg().supabaseAnonKey);
  const base = () => cfg().supabaseUrl.replace(/\/+$/, "") + "/auth/v1";

  function read() { try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; } }
  function write(s) { try { s ? localStorage.setItem(KEY, JSON.stringify(s)) : localStorage.removeItem(KEY); } catch (e) { /* storage blocked: stay signed out */ } }

  async function call(path, { method = "POST", body, token } = {}) {
    if (!configured()) throw new AuthError("Sign-in is not set up yet: the Supabase project URL and key are missing from site/js/config.js.");
    let res;
    try {
      res = await fetch(base() + path, {
        method,
        headers: Object.assign({ apikey: cfg().supabaseAnonKey, "Content-Type": "application/json" }, token ? { Authorization: "Bearer " + token } : {}),
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (e) { throw new AuthError("Could not reach the sign-in service. Check the connection and try again."); }
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch (e) { /* not json */ }
    if (!res.ok) {
      const msg = (data && (data.msg || data.error_description || data.message || data.error)) || `Sign-in service error (${res.status}).`;
      throw new AuthError(String(msg), res.status);
    }
    return data;
  }
  function AuthError(message, status) { this.name = "AuthError"; this.message = message; this.status = status; }
  AuthError.prototype = Object.create(Error.prototype);

  function keep(data) {
    const now = Math.floor(Date.now() / 1000);
    const s = { access_token: data.access_token, refresh_token: data.refresh_token, expires_at: data.expires_at || now + (data.expires_in || 3600), email: (data.user && data.user.email) || "" };
    write(s);
    return s;
  }

  const Auth = {
    configured,
    async signIn(email, password) { return keep(await call("/token?grant_type=password", { body: { email, password } })); },
    async signUp(email, password) {
      const data = await call("/signup", { body: { email, password } });
      if (data && data.access_token) return { session: keep(data), needsConfirmation: false };
      return { session: null, needsConfirmation: true }; // project requires email confirmation first
    },
    async resetPassword(email) { await call("/recover", { body: { email } }); },
    async signOut() {
      const s = read(); write(null);
      if (s && configured()) { try { await call("/logout", { token: s.access_token }); } catch (e) { /* already signed out locally */ } }
    },
    /* Returns a valid session or null. Refreshes a session that has expired or is about to. */
    async session() {
      const s = read();
      if (!s || !s.access_token) return null;
      if (s.expires_at - 30 > Math.floor(Date.now() / 1000)) return s;
      if (!s.refresh_token || !configured()) { write(null); return null; }
      try { const r = await call("/token?grant_type=refresh_token", { body: { refresh_token: s.refresh_token } }); r.user = r.user || { email: s.email }; return keep(r); }
      catch (e) { write(null); return null; }
    },
    peek: read,
  };
  window.ResolveAuth = Auth;
})();
