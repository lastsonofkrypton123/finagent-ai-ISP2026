# Idea card: ResolveUPI AI (Roast Room submission)

This is the submission put to the Roast Room on 15 Dec 2026 (`/roast-room --quick`), kept as written, with all three options. The three options are implementation approaches to the same project, not three different project ideas. The council's verdict is in `verdict.md`, unchanged.

---

/roast-room --quick Should we build ResolveUPI AI as a commercially viable AI-powered UPI dispute investigation assistant for Indian banks, and what should our first agent deliver to make banks willing to pay for it?

Idea:
ResolveUPI AI helps bank dispute-resolution analysts investigate failed, pending and debited-but-not-credited UPI transactions. Today, analysts may need to manually inspect multiple banking systems, identify the likely cause, check applicable regulatory deadlines and determine the appropriate next action.

Our proposed system uses AI to understand complaints, interpret transaction evidence, recommend resolutions and draft customer communications. All financial decisions remain under human control.

Our first agent is the Decision Agent. It receives a structured Case Card, an Evidence Timeline and deterministic regulatory rule results. It produces an evidence-backed Recommendation Pack containing the likely cause, recommended action, applicable rule, compensation information and escalation decision.

Option A — Build the complete four-agent system:
Develop Intake, Evidence, Decision and Communication Agents, supported by a deterministic Python orchestrator, three simulated banking systems, a regulatory rule engine, multilingual text support and a human approval interface. Compare this architecture against a single-agent baseline.

Option B — Build a focused Decision Agent first:
Develop a narrow, reliable Decision Agent that receives structured transaction evidence, identifies the likely dispute cause, recommends the appropriate next action and flags uncertain cases for human investigation. Use deterministic Python functions for regulatory calculations. Validate its usefulness before expanding into the complete four-agent system.

Option C — Do not build an AI agent:
Develop a deterministic Python rule engine, decision tree and investigation checklist that bank analysts can use to classify disputes, calculate deadlines and determine the appropriate next action manually.

Numbers and assumptions:

* Three undergraduate computer science students.
* Project completion deadline: 24 December 2026.
* 60 planned synthetic dispute cases, including straightforward, incomplete, conflicting and ambiguous cases.
* 40 development cases and 20 held-out evaluation cases.
* Three simulated banking systems: Core Banking Ledger, UPI Switch Logs and NPCI Status System.
* Hypothetical bank analyst salary: ₹6 lakh annually.
* Hypothetical productive working time: 1,980 hours annually.
* Estimated analyst labour cost under these assumptions: approximately ₹5 per minute.
* Hypothetical pricing: ₹20 per investigated case with an accepted resolution recommendation.
* Under these assumptions, approximately four minutes of analyst time savings would offset the proposed per-case price, before considering integration, supervision and other costs.
* Actual bank dispute volumes, analyst processing times, willingness to pay and customer acquisition costs have not been validated.
* We have not interviewed any potential bank customers yet.
* The Decision Agent has an initial mock-model implementation with eight reported passing unit tests. It has not yet been validated using a real AI model.

Limits:

* Three students and approximately nine days remaining.
* No additional paid API budget assumed.
* Synthetic data only.
* No actual bank integrations or confidential customer records.
* Strictly text-based; no multimodal functionality, OCR, screenshots, PDF processing or voice inputs.
* AI recommends; an authorised human officer decides.
* No autonomous refunds, reversals, transfers, compensation payments or account modifications.
* Regulatory calculations are performed deterministically.
* Regulatory applicability must be independently verified.
* Real Claude API access remains unconfirmed.

Success:
By 24 December 2026, demonstrate a functional prototype.
As an initial proposed target, correctly identify the root cause, recommended action and escalation decision in at least 8 out of 10 representative synthetic test cases.
The final evaluation should use 20 held-out cases and compare AI-based investigation against a deterministic alternative.
The system must produce traceable evidence, correctly flag uncertain cases and perform zero unauthorised financial actions.
Commercial success after the course would require evidence that banks experience a meaningful investigation problem, that our system reduces total analyst effort without compromising safety and that a bank is willing to pay for a pilot.
We are leaning toward Option A as our final project vision, but Option B as our immediate implementation priority because the Decision Agent provides the core investigation and recommendation value.
Please challenge our assumptions rather than agreeing with us.
In particular, evaluate:

1. Whether this solves a sufficiently painful problem for banks.
2. Who would actually purchase this product and control the budget.
3. Whether the proposed ₹20-per-case pricing model is commercially sensible.
4. Whether a single Decision Agent could provide most of the value of the four-agent system.
5. Whether a deterministic rule engine could solve the problem without AI.
6. How we could differentiate from established banking dispute-resolution platforms.
7. What minimum features would make a bank willing to pilot the product.
8. How three students could validate the business opportunity after the course.
9. What security, integration, trust and regulatory barriers could prevent adoption.
10. What we should build, remove, test and validate first.

Provide a genuine critical debate, option scores, a verdict, the strongest objection, conditions for proceeding, measurable next steps and clear criteria for abandoning or reshaping the idea.
Clearly distinguish known facts, project assumptions and advisor speculation. Do not invent market statistics, customer interviews or confirmed commercial demand.
