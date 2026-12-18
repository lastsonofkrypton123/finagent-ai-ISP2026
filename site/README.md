# ResolveUPI AI website

A static, dependency-free site for the ISP Expo: no build step, no npm packages, no CDN scripts. Fonts come from Google Fonts when online and fall back to system fonts when offline. The 3D scene, the QR code and the sign-in client are plain JavaScript in this folder.

| Page | What it is |
|---|---|
| `index.html#overview` | The pitch, team and booth, a recorded demo (video or screenshot), a "try it" button |
| `index.html#how` | The task in plain words, a 3D diagram of the steps, tools and data, where a person approves |
| `index.html#try` | A real example run (open to all) and a sandbox on sample cases (needs sign-in) |
| `index.html#proof` | Tests, accuracy, cost and speed (including what is not measured), what it gets wrong, controls, disclaimer |
| `index.html#team` | Who built it, repository, slides link, contact, QR code for the site |
| `login.html` | Sign in, create account, forgot password (Supabase Auth) |

## Run it

The complaint box on the **try it** page is live: it posts to the Intake Agent through a small Python server (`src/resolveupi/web.py`, standard library only). From the repository root:

```bash
PYTHONPATH=src python3 -m resolveupi.web --sarvam --port 8000     # then open http://localhost:8000
```

`--sarvam` uses the Sarvam model; the key is read from `SARVAM_API_KEY` in `.env` (never committed). Without a key the box answers "no model is configured". The server serves this folder too, so one command runs the whole site. Requests are limited (6 a minute per address, 120 an hour overall), complaint text is not stored or logged, and the box accepts up to 2,000 characters. If the site is hosted somewhere else (GitHub Pages, say), run the server separately, start it with `--allow-origin <the site's address>` and set `apiUrl` in `js/config.js`.

A static copy with no server (including the claude.ai artifact) shows the same page, but the complaint box tells the visitor the intake service is not running. The recorded example and the sandbox replay still work.

To look at the pages only: `cd site && python3 -m http.server 8000`.

## Fill in before the expo

Everything the repository does not know is an empty value in `js/config.js`, and the page shows "to be added" until you fill it:

- `teamName`, `boothNumber`, `contactEmail`, `slidesUrl`: not recorded anywhere in the repository.
- `siteUrl`: the public address of the deployed site. The QR code encodes it. If left empty the QR encodes the address the page was opened from, which is wrong for a visitor when that is `localhost`.
- `supabaseUrl` and `supabaseAnonKey`: see below.

`config.js` ships to every visitor. Never put a `service_role` key, a password or any other secret in it. `tests/test_site.py` fails if a JWT with a role other than `anon` appears anywhere in `site/`.

## Sign-in with Supabase Auth

1. Create a Supabase project and enable the Email provider (Authentication, Providers).
2. In Authentication, URL configuration, set the Site URL to your deployed address and add it, and `http://localhost:8000`, to the redirect URLs.
3. Copy the project URL and the **anon / publishable** key (Project Settings, API) into `js/config.js`.
4. Decide whether email confirmation is required. If it is, the sign-up form tells people to check their email.

`js/auth.js` talks to Supabase's REST endpoints (`/auth/v1/token`, `signup`, `logout`, `recover`) directly, so no SDK is loaded. The session is kept in `localStorage` on the visitor's device.

**What sign-in protects:** it gates the sandbox screen in the browser. The sample data is synthetic and is also public in this repository, so this is an access control for the demo, not protection of secret data. Do not put anything confidential behind it.

**Not yet tested against a real Supabase project.** The flow was tested in a browser against a local stand-in that mimics the same endpoints (wrong password, unconfirmed sign-up, sign-in, token refresh, sign-out). Do one real sign-up and sign-in on your project before the expo.

## Where the numbers come from

`data/walkthrough.json` (and `.js`, the same data as a script so the page works without `fetch`) is produced by `python tools/build_site_data.py`. It runs the real lookups and rule engine on five **development** cases with the **scripted stand-in model** (mock mode, no API call). The recommendation text therefore shows the plumbing, not how a live model performs, and the page says so. Held-out cases are never used.

Rerun the script after any change to the mock data, the rules or the baseline. `tests/test_site.py` checks the two data files agree and contain no held-out or answer-key content.

`assets/demo-run.png` and `assets/demo-run.webm` are recordings of the sandbox page itself. Retake them if the sandbox changes.

## Deploying

Any static host works. With GitHub Pages, publish the `site/` folder (for example with a Pages workflow that uploads `site/`), then set `siteUrl` to the resulting address.

## Honesty notes

- Accuracy and cost are shown as "not measured": no live model run exists yet. The speed figure is lookups and rule sums only.
- Rule currency is unverified; the page says so wherever a compensation figure appears.
- The QR encoder is our own (`js/qr.js`). It was checked by decoding its output with an independent decoder in Python (format bits, Reed-Solomon checks, text round trip) for versions 1, 4, 5 and 6. It has **not** been scanned with a phone camera: scan the code on the real page before printing it.
- Design follows the Hallmark Atelier theme (light, editorial; redesigned from an earlier dark Lumen build). Fonts load from Fontshare (Sentient) and Google Fonts (Hanken Grotesk). `sloplint` reports 0 FAIL and 0 WARN; its render tier did not run (no puppeteer here), so pages were checked with Playwright screenshots instead.
