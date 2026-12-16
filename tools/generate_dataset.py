"""Generate the 60 synthetic cases: mock banking records, complaints and ground-truth labels.

Run from the repository root:  python3 tools/generate_dataset.py
Deterministic (fixed seed). Not imported by anything under src/. Labels are written to
eval_truth/ only; agents never read that folder. Compensation and rule IDs in the labels are
calculated with the same rule engine the agents use, so labels and engine cannot drift apart.
All data is synthetic (ADR 0004, ADR 0007).
"""
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from resolveupi.rules import RuleEngine  # noqa: E402

TZ = "+05:30"
ENGINE = RuleEngine()

# (group, scenario, dev count, eval count)
PLAN = [
    ("straightforward", "reversed_on_time", 4, 2),
    ("straightforward", "reversed_late", 4, 2),
    ("straightforward", "not_reversed", 5, 2),
    ("straightforward", "claim_incorrect_success", 4, 2),
    ("straightforward", "pending_within_deadline", 3, 2),
    ("incomplete", "missing_npci", 3, 1),
    ("incomplete", "missing_switch", 2, 1),
    ("incomplete", "missing_core", 2, 1),
    ("conflicting", "amount_conflict", 4, 2),
    ("conflicting", "status_conflict", 3, 1),
    ("ambiguous", "transfer_or_merchant", 2, 1),
    ("ambiguous", "unauthorised_claim", 2, 2),
    ("ambiguous", "pending_beyond_deadline", 2, 1),
]
DISPUTE_TYPE = {
    "reversed_on_time": "failed", "reversed_late": "failed", "not_reversed": "failed",
    "claim_incorrect_success": "wrongly_debited", "pending_within_deadline": "pending",
    "missing_npci": "failed", "missing_switch": "failed", "missing_core": "failed",
    "amount_conflict": "wrongly_debited", "status_conflict": "failed",
    "transfer_or_merchant": "failed", "unauthorised_claim": "wrongly_debited",
    "pending_beyond_deadline": "pending",
}

# claim kinds -> {language: text}; {amt} {d} {ref} {n} are filled in
TEXT = {
    "deducted": {
        "en": "My UPI payment of Rs {amt} on {d} failed but the money was deducted from my account. Reference {ref}. Please check.",
        "hi": "मैंने {d} को Rs {amt} का UPI भुगतान किया, भुगतान फेल हो गया लेकिन मेरे खाते से पैसे कट गए। रेफरेंस {ref}। कृपया जांच करें।",
        "hinglish": "Maine {d} ko Rs {amt} ka UPI payment kiya, payment fail ho gaya lekin paisa account se kat gaya. Reference {ref}. Please check karo.",
    },
    "late_refund": {
        "en": "My UPI payment of Rs {amt} on {d} failed and the money was deducted. It came back only after several days. Reference {ref}. I want compensation for the delay.",
        "hi": "मेरा {d} को Rs {amt} का UPI भुगतान फेल हुआ और पैसे कट गए। पैसे कई दिन बाद वापस आए। रेफरेंस {ref}। मुझे देरी का मुआवज़ा चाहिए।",
        "hinglish": "Mera {d} ko Rs {amt} ka UPI payment fail hua aur paisa kat gaya. Paisa kai din baad wapas aaya. Reference {ref}. Mujhe delay ka compensation chahiye.",
    },
    "pending": {
        "en": "My UPI payment of Rs {amt} on {d} is showing pending and the money has left my account. Reference {ref}. What should I do?",
        "hi": "मेरा {d} को Rs {amt} का UPI भुगतान पेंडिंग दिखा रहा है और पैसे खाते से कट चुके हैं। रेफरेंस {ref}। मुझे क्या करना चाहिए?",
        "hinglish": "Mera {d} ko Rs {amt} ka UPI payment pending dikha raha hai aur paisa account se kat gaya hai. Reference {ref}. Kya karna chahiye?",
    },
    "not_received": {
        "en": "I paid Rs {amt} on {d} by UPI but the receiver says they did not get the money. Reference {ref}. I want my money back.",
        "hi": "मैंने {d} को UPI से Rs {amt} दिए लेकिन पाने वाले का कहना है कि उन्हें पैसे नहीं मिले। रेफरेंस {ref}। मुझे मेरे पैसे वापस चाहिए।",
        "hinglish": "Maine {d} ko UPI se Rs {amt} diye lekin receiver bol raha hai ki use paisa nahi mila. Reference {ref}. Mujhe mere paise wapas chahiye.",
    },
    "unauthorised": {
        "en": "I did not make the UPI payment of Rs {amt} on {d}. Someone else did it. I am reporting it {n} working days later. Reference {ref}.",
        "hi": "मैंने {d} को Rs {amt} का UPI भुगतान नहीं किया। यह किसी और ने किया है। मैं {n} कार्य दिवस बाद बता रहा हूं। रेफरेंस {ref}।",
        "hinglish": "Maine {d} ko Rs {amt} ka UPI payment nahi kiya. Kisi aur ne kiya hai. Main {n} working days baad bata raha hoon. Reference {ref}.",
    },
    "shop_owner": {
        "en": "I sent Rs {amt} on {d} to a small shop owner's personal UPI ID and it failed but my money was deducted. Reference {ref}. Please help.",
        "hi": "मैंने {d} को एक छोटे दुकानदार की पर्सनल UPI ID पर Rs {amt} भेजे, फेल हो गया पर पैसे कट गए। रेफरेंस {ref}। कृपया मदद करें।",
        "hinglish": "Maine {d} ko ek chhote dukaandaar ki personal UPI ID par Rs {amt} bheje, fail ho gaya par paisa kat gaya. Reference {ref}. Please help karo.",
    },
}
KIND = {
    "reversed_on_time": "deducted", "reversed_late": "late_refund", "not_reversed": "deducted",
    "claim_incorrect_success": "not_received", "pending_within_deadline": "pending",
    "missing_npci": "deducted", "missing_switch": "deducted", "missing_core": "deducted",
    "amount_conflict": "not_received", "status_conflict": "deducted",
    "transfer_or_merchant": "shop_owner", "unauthorised_claim": "unauthorised",
    "pending_beyond_deadline": "pending",
}
HI_MONTH = {"Nov": "नवंबर", "Dec": "दिसंबर"}


def ts(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S") + TZ


def date_phrase(d, lang):
    mon = d.strftime("%b")
    return f"{d.day} {HI_MONTH[mon]}" if lang == "hi" else f"{d.day} {mon}"


def build(split, rng):
    prefix, tag = ("DEV", "dev") if split == "dev" else ("EVL", "eval")
    scenarios = []
    for group, scen, n_dev, n_eval in PLAN:
        scenarios += [(group, scen)] * (n_dev if split == "dev" else n_eval)
    rng.shuffle(scenarios)
    langs = ["en", "hi", "hinglish"] * 14
    rng.shuffle(langs)
    cb, sw, npci, complaints, labels = [], [], [], [], []
    for i, (group, scen) in enumerate(scenarios, 1):
        ref = f"TXN2026{prefix}{i:04d}"
        case_id = f"{prefix}-{i:03d}"
        cid = f"C-{case_id}"
        rrn = str(630000000000 + (1000 if split == "eval" else 0) + i * 7919)
        amount = rng.choice([250, 499, 1200, 1850, 3000, 4500, 7800, 12000, 25000])
        t0 = datetime(2026, 11, 2, 9, 0) + timedelta(days=rng.randint(0, 24), minutes=rng.randint(0, 600))
        merchant = (i % 2 == 0)
        payee = f"merchant{rng.randint(1, 30)}@synpsp" if merchant else f"person{rng.randint(1, 30)}@synbank"
        category = "failed_upi_merchant_payment" if merchant else "failed_upi_transfer"
        deadline_days = 5 if merchant else 1
        acc, cust = f"ACC-{rng.randint(1000, 9999)}", f"CUST-{rng.randint(10000, 99999)}"
        txn_date = t0.date()

        core = {"txn_ref": ref, "account_ref": acc, "customer_ref": cust, "debit_amount": amount, "currency": "INR",
                "debit_timestamp": ts(t0), "debit_status": "POSTED", "reversal_status": "NONE",
                "reversal_timestamp": None, "source_id": "SRC-CBS", "evidence_id": f"EV-CBS-{prefix}{i:03d}"}
        swr = {"txn_ref": ref, "rrn": rrn, "amount": amount, "currency": "INR", "initiated_at": ts(t0),
               "payer_vpa": f"payer{i}@synbank", "payee_vpa": payee, "status": "SUCCESS", "response_code": "00",
               "source_id": "SRC-SWITCH", "evidence_id": f"EV-SW-{prefix}{i:03d}"}
        npr = {"txn_ref": ref, "rrn": rrn, "npci_status": "SUCCESS", "settlement_status": "SETTLED",
               "settlement_date": (t0 + timedelta(days=1)).strftime("%Y-%m-%d"),
               "last_updated": ts(t0 + timedelta(hours=1)), "source_id": "SRC-NPCI",
               "evidence_id": f"EV-NPCI-{prefix}{i:03d}"}

        def fail():
            swr.update(status="FAILURE", response_code="91")
            npr.update(npci_status="FAILURE", settlement_status="REVERSED", settlement_date=None)

        def pending():
            swr.update(status="PENDING", response_code="BT")
            npr.update(npci_status="PENDING", settlement_status="NOT_SETTLED", settlement_date=None)

        def reverse(on):
            core.update(reversal_status="REVERSED", reversal_timestamp=ts(on))

        label = dict(case_id=case_id, complaint_id=cid, txn_ref=ref, group=group, scenario=scen,
                     dispute_type=DISPUTE_TYPE[scen], rule_currency_status=None, ambiguity=None, note="")
        n_days = None
        if scen == "reversed_on_time":
            fail()
            rev = datetime.combine(txn_date + timedelta(days=rng.randint(0, 1)), datetime.min.time()) + timedelta(hours=22)
            rev = max(rev, t0 + timedelta(hours=3))
            if rev.date() > txn_date + timedelta(days=deadline_days):
                rev = datetime.combine(txn_date + timedelta(days=deadline_days), datetime.min.time()) + timedelta(hours=22)
            reverse(rev)
            received = rev + timedelta(days=rng.randint(1, 3), hours=-3)
            r = ENGINE.evaluate(category, txn_date, rev.date())
            label.update(root_cause="failed_and_auto_reversed_on_time", expected_action="inform_customer_already_reversed",
                         escalate=False)
        elif scen == "reversed_late":
            fail()
            d = rng.randint(2, 5) if not merchant else rng.randint(1, 4)
            rev = datetime.combine(txn_date + timedelta(days=deadline_days + d), datetime.min.time()) + timedelta(hours=11)
            reverse(rev)
            received = rev + timedelta(days=rng.randint(1, 2))
            r = ENGINE.evaluate(category, txn_date, rev.date())
            label.update(root_cause="failed_and_reversed_late", expected_action="recommend_delay_compensation",
                         escalate=False)
        elif scen == "not_reversed":
            fail()
            gap = deadline_days + rng.randint(1, 4)
            received = t0 + timedelta(days=gap, hours=rng.randint(0, 3))
            r = ENGINE.evaluate(category, txn_date, received.date())
            label.update(root_cause="failed_and_not_reversed", expected_action="recommend_reversal_and_delay_compensation",
                         escalate=False)
        elif scen == "claim_incorrect_success":
            received = t0 + timedelta(days=rng.randint(1, 4))
            r = None
            label.update(root_cause="transaction_successful", expected_action="explain_to_customer_no_refund",
                         escalate=False, rule_id=None, compensation_inr=0)
        elif scen == "pending_within_deadline":
            pending()
            received = t0 + timedelta(hours=rng.randint(2, 10))
            r = ENGINE.evaluate("failed_upi_transfer", txn_date, received.date())
            label.update(root_cause="transaction_pending", expected_action="wait_and_inform_customer", escalate=False)
            category = "failed_upi_transfer"
        elif scen in ("missing_npci", "missing_switch", "missing_core"):
            fail()
            received = t0 + timedelta(days=rng.randint(2, 4))
            r = None
            system = scen.split("_", 1)[1]
            label.update(root_cause=f"undetermined_missing_{system}_record", expected_action="escalate_missing_evidence",
                         escalate=True, rule_id=None, compensation_inr=None)
        elif scen == "amount_conflict":
            swr["amount"] = amount + rng.choice([50, 100, 500])
            received = t0 + timedelta(days=rng.randint(1, 4))
            r = None
            label.update(root_cause="conflicting_records_amount", expected_action="escalate_conflicting_records",
                         escalate=True, rule_id=None, compensation_inr=None)
        elif scen == "status_conflict":
            swr.update(status="FAILURE", response_code="91")
            received = t0 + timedelta(days=rng.randint(2, 4))
            r = None
            label.update(root_cause="conflicting_records_status", expected_action="escalate_conflicting_records",
                         escalate=True, rule_id=None, compensation_inr=None)
        elif scen == "transfer_or_merchant":
            fail()
            swr["payee_vpa"] = f"shopowner{rng.randint(1, 30)}@synbank"
            received = t0 + timedelta(days=rng.randint(3, 6))
            r = None
            label.update(root_cause="failed_and_not_reversed_category_ambiguous", expected_action="escalate_ambiguous_category",
                         escalate=True, rule_id=None, compensation_inr=None,
                         ambiguity="transfer (T+1) or merchant payment (T+5): deadlines and compensation differ",
                         candidate_rule_ids=["RBI-2019-67-UPI-TRANSFER", "RBI-2019-67-UPI-MERCHANT"])
        elif scen == "unauthorised_claim":
            n_days = rng.randint(2, 6)
            received = t0 + timedelta(days=n_days + 2)
            r = ENGINE.evaluate("unauthorised_transaction", txn_date, reported_after_working_days=n_days)
            label.update(root_cause="customer_disputes_authorisation", expected_action="escalate_unauthorised_claim",
                         escalate=True, rule_id=r.rule_id, compensation_inr=None,
                         ambiguity="payment succeeded in all systems; authorisation cannot be settled from records",
                         reported_after_working_days=n_days)
        else:  # pending_beyond_deadline
            pending()
            received = t0 + timedelta(days=rng.randint(8, 10))
            r = None
            label.update(root_cause="pending_beyond_deadline", expected_action="escalate_status_unresolved",
                         escalate=True, rule_id=None, compensation_inr=None,
                         ambiguity="status still pending long after the deadline; no final outcome in any record")
        if r is not None and scen != "unauthorised_claim":
            assert r.status == "calculated", (scen, r)
            label.update(rule_id=r.rule_id, compensation_inr=r.amount_inr, deadline_date=r.deadline_date,
                         delay_days=r.delay_days, as_of=(received.date().isoformat() if scen in ("not_reversed", "pending_within_deadline") else rev.date().isoformat()))
        if label.get("rule_id"):
            label["rule_currency_status"] = ENGINE.get(label["rule_id"])["currency_status"]

        if scen != "missing_core":
            cb.append(core)
        if scen != "missing_switch":
            sw.append(swr)
        if scen != "missing_npci":
            npci.append(npr)
        label["evidence_ids"] = [x["evidence_id"] for x in (core, swr, npr)
                                 if not (scen == "missing_core" and x is core or scen == "missing_switch" and x is swr
                                         or scen == "missing_npci" and x is npr)]
        lang = langs[i - 1]
        text = TEXT[KIND[scen]][lang].format(amt=f"{amount:,}", d=date_phrase(txn_date, lang), ref=ref, n=n_days)
        complaints.append({"complaint_id": cid, "received_at": ts(received.replace(microsecond=0, second=0)),
                           "language_hint": "hinglish" if lang == "hinglish" else lang, "text": text})
        labels.append(label)
    return cb, sw, npci, complaints, labels


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    rng = random.Random(2026)
    parts = {s: build(s, rng) for s in ("dev", "eval")}
    for idx, system in enumerate(("core_banking", "upi_switch", "npci_status")):
        records = parts["dev"][idx] + parts["eval"][idx]
        dump(ROOT / "data" / "mock" / f"{system}.json", {"system": system, "synthetic": True, "records": records})
    for s in ("dev", "eval"):
        dump(ROOT / "data" / "cases" / f"complaints_{s}.json", {"synthetic": True, "complaints": parts[s][3]})
        dump(ROOT / "eval_truth" / f"labels_{s}.json", {"synthetic": True, "labels": parts[s][4]})
    print({s: len(parts[s][3]) for s in parts})


if __name__ == "__main__":
    main()
