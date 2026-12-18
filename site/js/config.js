/* Site settings. Everything here ships to the browser, so it is PUBLIC.
 * Never put a Supabase service_role key, a password or any secret in this file.
 * The Supabase "anon" (publishable) key is designed to be public; access is controlled by Supabase Auth
 * settings and row-level security, not by hiding this key. Leave a value empty to show "to be added". */
window.SITE_CONFIG = {
  projectName: "ResolveUPI AI",
  teamName: "",              // TODO: the team's name for the expo. Not recorded anywhere in the repo yet.
  boothNumber: "",           // TODO: the booth number given by the organisers.
  contactEmail: "",          // TODO: a team contact address. Do not use a personal address by accident.
  repoUrl: "https://github.com/lastsonofkrypton123/finagent-ai-ISP2026",
  slidesUrl: "",             // TODO: link to the slides or poster once the team publishes them.
  siteUrl: "",               // TODO: the public address of this site (used for the QR code). Empty = this page's address.
  apiUrl: "",                // Where the intake service runs. Empty = the same address as this page (python3 -m resolveupi.web).
  supabaseUrl: "",           // TODO: https://<project-ref>.supabase.co
  supabaseAnonKey: "",       // TODO: the project's anon / publishable key (Project Settings > API).
};
