# Roast Room: Build ResolveUPI AI?

2026-12-15 · Seats: Graham, Hormozi, Buffett, Elon · Rounds: 2 (Round 3 skipped) · Mode: quick

## Verdict: GO WITH CONDITIONS

**The call:** Build Option B, narrowed to one dispute type, as a nine-day course project. Drop the four-agent plan. Treat the rule engine as the baseline the AI must beat, and do not call this a business until an analyst gives you real minutes per dispute.

Option scores: A 1.8 · B 6.9 · C 5.3 · Support for the resolution not scored (no Round 3) · Confidence 6/10 · Spread 2 · No ruin risk from any seat
Override: none applied. B is a two-way door. The verdict covers the course build only. Demand and pricing score 3/10 on their pillars.

## Scorecard

| Seat | Weight | Final stance | A | B | C | Pillar score | Moved? | Their line |
|---|---|---|---|---|---|---|---|---|
| Graham (demand) | 3 | Conditional yes on B | 2 | 6 | 5 | 3 | No | "Delete A as a plan, keep it as a footnote." |
| Hormozi (pricing) | 3 | Conditional yes on B | 2 | 7 | 6 | 3 | C up 5 to 6 | "Price on value, and that needs the minutes first." |
| Buffett (money) | 2 | Conditional yes on B | 2 | 7 | 5 | 6 | Pillar 8 to 6 | "Write the stop rule today." |
| Elon (speed) | 2 | Conditional yes on B | 1 | 8 | 5 | 8 | A 2 to 1, confidence down | "Tell the course day 9, and tell no bank anything." |

Math: A (3x2 + 3x2 + 2x2 + 2x1) / 10 = 1.8. B (3x6 + 3x7 + 2x7 + 2x8) / 10 = 6.9. C (3x5 + 3x6 + 2x5 + 2x5) / 10 = 5.3.

## Why the council landed here

- Four agents, three simulated systems and multilingual text is five new things at once with no customer. (Hormozi, "more, better, new"; Graham, narrow and deep)
- The agent has never run on a real model and API access is unconfirmed, so one real-model run is the limiting factor this week. (Elon, limiting factor)
- Rules may do most of the work. A bank can audit a checklist; the AI must earn its place on the conflicting and ambiguous cases. (Buffett, Hormozi)
- Downside is capped: no cash out, no money moves, a human decides. (Buffett)

## Where they fought

**Does the AI beat plain rules?** All four ended in the same place: score only the conflicting and ambiguous held-out cases, model against rules, and ship C if the model is no better. Hormozi and Buffett argued C as the product a regulated bank can explain to an auditor.

**Is a synthetic test evidence of demand?** Graham said no from the start. Buffett warned that the same people wrote the agent and the cases. Elon and Buffett moved: Elon now wants at least 10 of the 20 cases written or corrected by an outsider.

**Is Rs 20 a price or a guess?** Unresolved. On the brief's own numbers, 4 minutes saved only breaks even, and Hormozi wants about 12 before the price makes sense. Graham and Elon want a free pilot; Hormozi and Buffett reject free. No one has measured the minutes.

## Minority report

Graham stayed the coolest on B (6, demand 3/10): "A synthetic eval proves the code works. It does not prove anyone wants it." He would be right if the team ends on 24 Dec with a polished demo, a good grade and no analyst ever spoken to. What would have to be true for him to be wrong: one analyst or team lead confirms the pain and the minutes.

## Conditions

1. A working real model confirmed by day 3, or every result is labelled "mock".
2. The stop rule written today: the model beats the rules baseline by a stated margin on the conflicting and ambiguous held-out cases, or C ships.
3. At least 10 of the 20 held-out cases written or corrected by someone outside the team, and the rules baseline written by someone other than the agent's author.
4. By 24 Dec, one real analyst or team lead states minutes per dispute and who holds the budget.

## What to do next

1. Today: send 20 messages to people who handle UPI disputes, confirm a real model, write the stop rule. (all three students)
2. Day 3 real-model run on the 40 dev cases. Day 6 freeze. Day 7 run the held-out 20 once. (team)
3. 24 Dec: demo plus a report that says where the AI beats the rules and where it adds nothing.

**Cheapest test:** model against rules on the conflicting and ambiguous held-out cases.
**Kill criteria:** the model is no better than the rules on that slice, no model access by day 3, or analysts say the checklist alone solves it. Then ship C and say so.
**Revisit:** after the analyst conversations, with the minutes per dispute and the budget owner's name.

**Known facts, assumptions, speculation.** Known facts come only from your brief: no bank interviewed, the agent never ran on a real model, API access unconfirmed, no paid budget. The Rs 5 per minute, Rs 20 price, dispute volumes and pain are your project assumptions. The seats' claims about what banks buy, what auditors accept and what costs less per case are advisor speculation. No market figures were used.

---
Simulated advisors built from each person's public work. They are not the people and do not speak for them.
