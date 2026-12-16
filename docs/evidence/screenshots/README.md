# Screenshots from the Playwright MCP demonstration (16 December 2026)

Captured with the Playwright MCP browser tools during a development session. Playwright is a research and
demonstration tool only; the standalone product (ADR 0009) never uses it. Only public pages were opened. No login,
form or personal data was involved. The temporary Playwright logs, page snapshots and other browser artifacts in
`.playwright-mcp/` are Git-ignored and not kept.

| File | Page (as reached on 16 Dec 2026) | What it shows | Limits |
|---|---|---|---|
| `example-com-playwright-demo.png` | https://example.com | The Playwright MCP could open a page and capture it. | Demonstration only. Not evidence about UPI. The page text was multilingual, which differs from the usual single-language example page; it contained nothing actionable. |
| `rbi-2019-20-67-tat-circular.png` | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11693 | Top of RBI circular RBI/2019-20/67 dated 20 September 2019, "Harmonisation of Turn Around Time (TAT) and customer compensation for failed transactions using authorised Payment Systems". | **Currency unverified** (project rule): we have not confirmed that this circular is still in force or unamended. Viewport shot of the opening paragraphs only; the UPI rows (T+1 and T+5) are in the page text we read but are not visible here. It does not mention DEEMED or response code DE. |
| `npci-transactions-settlement-lifecycle-index.png` | https://www.npci.org.in/transaction-settlement-lifecycle | NPCI's "Transactions & Settlement Lifecycle" index, which lists a "UPI Settlement Process" PDF among others. Kept only as a lead for future manual verification. | **Index page only.** We did not open or read any of the PDFs, so it supports no claim about DEEMED, response code DE or settlement status. |

## What these screenshots do not show
- The meaning of **DEEMED** or response code **DE** is **still unverified**. No official source we read defines either.
- Nothing here has been manually verified against the team's checklist, and none of it is approved by the TA.
- A screenshot proves what a page showed on the capture date, not that the text is current or complete.
