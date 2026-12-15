# Business takeaways: ResolveUPI AI

From the Roast Room quick council of 15 Dec 2026 (Graham, Hormozi, Buffett, Elon). Full record: `verdict.md`. The advisors are simulations built from public work. Their views are opinion, not fact.

## Main advisor criticisms
- **Demand is unproven (Graham).** No bank has been interviewed. A synthetic evaluation shows the code works, not that anyone wants it.
- **Price is a guess (Hormozi).** At 4 minutes saved, Rs 20 per case charges all the value created. He suggested about 12 minutes saved before a price makes sense. That is his rule of thumb, not a measured figure.
- **The AI may add nothing (Buffett, Elon).** If a rule engine scores close to the AI on the hard cases, the rule engine is the product.
- **Too much at once (Hormozi, Graham, Elon).** Four agents, three simulated systems and multilingual text, with no customer and about nine days.
- **Self-graded tests (Buffett).** The same team wrote the agent and the test cases, so a good score proves little.
- **Model access (Elon).** The agent has only run on a mock, and real model access is unconfirmed.

## Commercial recommendations (advisor opinion)
- Treat Rs 20 per case as an untested assumption. Measure minutes per dispute first.
- Pilot terms were not settled. Graham and Elon favoured a free pilot; Hormozi and Buffett favoured a small, paid, capped one.
- A rule checklist may be easier for a regulated bank to audit than a model (Hormozi, Buffett). This is speculation.
- The council's recommendation was to drop the four-agent plan. Our proposed team decision keeps it as the project vision, subject to feasibility and evaluation results.

## Unvalidated assumptions
- Ours (from the brief): Rs 5 per minute of analyst time, Rs 20 per case, 4 minutes to break even, bank dispute volumes, willingness to pay, and that banks feel a meaningful investigation problem.
- Advisors' (not given by us): "rules may do 80%", the 12-minute threshold, a 3:1 lifetime-value-to-acquisition-cost floor, a Rs 5 to 10 pilot fee, model cost far below Rs 1 per case, and a free or local model being good enough.
- The council's numbers are inputs to test, not findings.
- Competitor and regulatory research exists from earlier project sessions, but manual source verification and current regulatory applicability are still pending.

## Proposed next steps
1. Confirm a working real model, and record every earlier result as "mock" until then.
2. Write the stop rule before testing: the AI must beat the deterministic baseline by at least 10 percentage points on the conflicting and ambiguous held-out cases, with no additional unsafe recommendations. Report case counts with percentages and state the small-sample limits.
3. Have someone outside the team write or correct held-out cases, and have the rules baseline written by someone other than the agent's author.
4. Run the first experiment: Decision Agent versus the rule engine on the same held-out cases.
5. Contact people who handle UPI disputes. Get one real figure for minutes per dispute and who holds the budget.
6. Finish manual source verification and confirm current regulatory applicability.
7. Report where the AI beats the rules and where it adds nothing.
