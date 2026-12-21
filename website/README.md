# ResolveUPI AI website

A static site (no build step, no npm) for the ISP Expo: 3D home page with pitch, demo video and "Try it"; a
"How it works" page; a sandbox on synthetic cases; "Trust and limits"; "Team and contact" with a QR code; and a
Supabase Auth login. Libraries are vendored in `vendor/` (three.js, supabase-js, qrcode-generator; MIT) so it works
without internet.

## Run it in Chrome
From the repository root, one server for the site and the live Intake API (same origin, so no CORS):

```bash
python tools/run_web.py              # add --sarvam to force Sarvam; --port 8080 to change the port
```

Open http://localhost:8000 yourself. `/api/intake` and `/api/draft-reply` (a reply in the complaint's own language, acknowledgement only) need a signed-in Supabase user (the page sends the access token), a model key in `.env` (`LLM_PROVIDER=sarvam` and `SARVAM_API_KEY`) and the two Supabase values below. Without them it answers 503 or 401 and the page says so. `--no-auth` skips the sign-in check on 127.0.0.1 for development. Stop any other server on port 8000 first.

The older `python tools/serve_website.py` still serves only the static site (no API). Open it through this script, not by double-clicking `index.html`
(Chrome blocks the 3D scene and data files on `file://` pages).

## Turn on login (Supabase Auth)
1. In `.env` (never committed) set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
   (the **publishable** key only; never the secret or service-role key).
2. In the Supabase dashboard: Authentication, Providers, Email must be on. Under URL Configuration add
   `http://localhost:8000` (and your public site address) as allowed redirect URLs, for confirmation and reset emails.
   If "Confirm email" is on, new accounts must click the emailed link before signing in.
3. Restart the script. It injects the URL and key at `/supabase-config.js`; the file is git-ignored.
   On a static host, create `website/supabase-config.js` by hand with the same content the script serves.

## Settings to fill in before the expo (`config.js`)
`boothNumber`, `slidesUrl`, `contactEmail`, `siteUrl` (public address; the QR code uses it), `repoUrl`,
`requireLoginForTry` (set to `false` to let visitors open the sandbox without signing in). Anything left empty shows
"to be added" on the page; nothing is invented.

## Sandbox data
`python tools/build_website_data.py` re-records `data/runs.json` from the repo's own lookups, rule engine and checks
with the scripted stand-in model (mock mode). It is a replay, not a live model, and the page says so.
`assets/demo.webm` and `assets/demo.png` are recordings of the sandbox.

`entrance.html` is the earlier standalone scroll-animation page (doors opening), kept for reference.
