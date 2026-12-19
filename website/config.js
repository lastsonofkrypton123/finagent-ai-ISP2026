// Public, non-secret settings for the website. Edit these before the expo.
// The Supabase URL and publishable key are NOT kept here: tools/serve_website.py adds them
// from your local .env through /supabase-config.js (git-ignored).
window.RESOLVEUPI_CONFIG = Object.assign({
  teamName: 'ResolveUPI AI',
  boothNumber: '',            // e.g. 'B-12' once the booth is assigned
  repoUrl: 'https://github.com/lastsonofkrypton123/finagent-ai-ISP2026',
  slidesUrl: '',              // link to the slides or poster, e.g. a Google Drive or GitHub link
  contactEmail: '',           // a team address chosen by the team
  siteUrl: '',                // public address of the published site; the QR code uses it
  requireLoginForTry: true,   // false lets visitors open the sandbox without signing in
}, window.RESOLVEUPI_CONFIG || {});
