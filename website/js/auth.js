// Supabase Auth (email and password). Only the project URL and the publishable key are used in the
// browser; they are designed to be public. Row-level security on any table is what protects data.
// The supabase-js library is vendored in ../vendor and loaded on first use.

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = resolve;
    s.onerror = () => reject(new Error('Could not load ' + src));
    document.head.append(s);
  });
}

export function authConfigured(cfg) {
  return Boolean(cfg.supabaseUrl && cfg.supabaseKey && /^https:\/\/[a-z0-9-]+\.supabase\.(co|in)\/?$/i.test(cfg.supabaseUrl));
}

export async function createAuth(cfg, onChange) {
  if (!authConfigured(cfg)) return null;
  if (!window.supabase) await loadScript('vendor/supabase.js');
  const client = window.supabase.createClient(cfg.supabaseUrl, cfg.supabaseKey, {
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true, flowType: 'pkce' },
  });
  client.auth.onAuthStateChange((event, session) => onChange(event, session));
  const { data } = await client.auth.getSession();

  const friendly = (error) => {
    const m = (error && error.message) || 'Something went wrong. Please try again.';
    if (/invalid login credentials/i.test(m)) return 'That email and password do not match. If you are new, choose Create account.';
    if (/email not confirmed/i.test(m)) return 'Please confirm your email first: open the link we sent you, then sign in.';
    if (/rate limit|too many/i.test(m)) return 'Too many attempts. Please wait a minute and try again.';
    if (/failed to fetch|network/i.test(m)) return 'Could not reach the sign-in service. Check your internet connection.';
    return m;
  };

  return {
    session: data.session,
    friendly,
    async accessToken() {
      const { data: s } = await client.auth.getSession();  // refreshes an expired token
      return s.session ? s.session.access_token : null;
    },
    async signIn(email, password) {
      return client.auth.signInWithPassword({ email, password });
    },
    async signInWithGoogle() {
      // Supabase sends the visitor to Google and back to this page (PKCE); detectSessionInUrl completes the sign-in.
      return client.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: location.origin + location.pathname } });
    },
    async signUp(email, password) {
      return client.auth.signUp({ email, password, options: { emailRedirectTo: location.origin + location.pathname } });
    },
    async signOut() {
      return client.auth.signOut();
    },
    async resetPassword(email) {
      return client.auth.resetPasswordForEmail(email, { redirectTo: location.origin + location.pathname });
    },
    async setPassword(password) {
      return client.auth.updateUser({ password });
    },
  };
}
