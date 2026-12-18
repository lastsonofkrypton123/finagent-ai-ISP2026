window.WALKTHROUGH = {
 "synthetic": true,
 "mock_model": true,
 "runs": [
  {
   "complaint_id": "C-DEV-007",
   "language_hint": "hinglish",
   "received_at": "2026-11-17T11:00:00+05:30",
   "complaint_text": "Mera 10 Nov ko Rs 25,000 ka UPI payment fail hua aur paisa kat gaya. Paisa kai din baad wapas aaya. Reference TXN2026DEV0007. Mujhe delay ka compensation chahiye.",
   "status": "recommendation",
   "recommendation": {
    "root_cause": "failed_and_reversed_late",
    "expected_action": "recommend_delay_compensation",
    "escalate": false,
    "rule_id": "RBI-2019-67-UPI-TRANSFER",
    "compensation_inr": 500,
    "evidence_ids": [
     "EV-CBS-DEV007",
     "EV-SW-DEV007",
     "EV-NPCI-DEV007"
    ],
    "customer_reply_draft": "Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. No action has been taken on your account yet."
   },
   "reasons": [],
   "steps": [
    {
     "call": {
      "tool": "lookup_core_banking",
      "args": {
       "txn_ref": "TXN2026DEV0007"
      }
     },
     "result": {
      "system": "core_banking",
      "txn_ref": "TXN2026DEV0007",
      "status": "success",
      "source_id": "SRC-CBS",
      "record": {
       "txn_ref": "TXN2026DEV0007",
       "account_ref": "ACC-3999",
       "customer_ref": "CUST-65807",
       "debit_amount": 25000,
       "currency": "INR",
       "debit_timestamp": "2026-11-10T16:43:00+05:30",
       "debit_status": "POSTED",
       "reversal_status": "REVERSED",
       "reversal_timestamp": "2026-11-16T11:00:00+05:30",
       "source_id": "SRC-CBS",
       "evidence_id": "EV-CBS-DEV007"
      },
      "evidence_id": "EV-CBS-DEV007",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_upi_switch",
      "args": {
       "txn_ref": "TXN2026DEV0007"
      }
     },
     "result": {
      "system": "upi_switch",
      "txn_ref": "TXN2026DEV0007",
      "status": "success",
      "source_id": "SRC-SWITCH",
      "record": {
       "txn_ref": "TXN2026DEV0007",
       "rrn": "630000055433",
       "amount": 25000,
       "currency": "INR",
       "initiated_at": "2026-11-10T16:43:00+05:30",
       "payer_vpa": "payer7@synbank",
       "payee_vpa": "person30@synbank",
       "status": "FAILURE",
       "response_code": "91",
       "source_id": "SRC-SWITCH",
       "evidence_id": "EV-SW-DEV007"
      },
      "evidence_id": "EV-SW-DEV007",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_npci_status",
      "args": {
       "txn_ref": "TXN2026DEV0007"
      }
     },
     "result": {
      "system": "npci_status",
      "txn_ref": "TXN2026DEV0007",
      "status": "success",
      "source_id": "SRC-NPCI",
      "record": {
       "txn_ref": "TXN2026DEV0007",
       "rrn": "630000055433",
       "npci_status": "FAILURE",
       "settlement_status": "REVERSED",
       "settlement_date": null,
       "last_updated": "2026-11-10T17:43:00+05:30",
       "source_id": "SRC-NPCI",
       "evidence_id": "EV-NPCI-DEV007"
      },
      "evidence_id": "EV-NPCI-DEV007",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "evaluate_rule",
      "args": {
       "category": "failed_upi_transfer",
       "transaction_date": "2026-11-10",
       "as_of": "2026-11-16"
      }
     },
     "result": {
      "status": "calculated",
      "category": "failed_upi_transfer",
      "rule_id": "RBI-2019-67-UPI-TRANSFER",
      "deadline_date": "2026-11-11",
      "delay_days": 5,
      "amount_inr": 500,
      "amount_type": "per_day_of_delay",
      "source_name": "RBI/2019-20/67, Harmonisation of TAT and customer compensation for failed transactions (Annex, UPI row)",
      "source_url": "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11693",
      "currency_status": "unverified",
      "labels": [
       "Rule currency unverified: use only as a labelled synthetic demonstration",
       "Calendar days: assumption, not checked against the circular text"
      ],
      "reasons": []
     }
    }
   ],
   "llm_calls": 5,
   "tool_calls": 4
  },
  {
   "complaint_id": "C-DEV-016",
   "language_hint": "en",
   "received_at": "2026-12-04T11:26:00+05:30",
   "complaint_text": "My UPI payment of Rs 4,500 on 26 Nov failed but the money was deducted from my account. Reference TXN2026DEV0016. Please check.",
   "status": "recommendation",
   "recommendation": {
    "root_cause": "failed_and_not_reversed",
    "expected_action": "recommend_reversal_and_delay_compensation",
    "escalate": false,
    "rule_id": "RBI-2019-67-UPI-MERCHANT",
    "compensation_inr": 300,
    "evidence_ids": [
     "EV-CBS-DEV016",
     "EV-SW-DEV016",
     "EV-NPCI-DEV016"
    ],
    "customer_reply_draft": "Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. No action has been taken on your account yet."
   },
   "reasons": [],
   "steps": [
    {
     "call": {
      "tool": "lookup_core_banking",
      "args": {
       "txn_ref": "TXN2026DEV0016"
      }
     },
     "result": {
      "system": "core_banking",
      "txn_ref": "TXN2026DEV0016",
      "status": "success",
      "source_id": "SRC-CBS",
      "record": {
       "txn_ref": "TXN2026DEV0016",
       "account_ref": "ACC-9362",
       "customer_ref": "CUST-72393",
       "debit_amount": 4500,
       "currency": "INR",
       "debit_timestamp": "2026-11-26T09:26:00+05:30",
       "debit_status": "POSTED",
       "reversal_status": "NONE",
       "reversal_timestamp": null,
       "source_id": "SRC-CBS",
       "evidence_id": "EV-CBS-DEV016"
      },
      "evidence_id": "EV-CBS-DEV016",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_upi_switch",
      "args": {
       "txn_ref": "TXN2026DEV0016"
      }
     },
     "result": {
      "system": "upi_switch",
      "txn_ref": "TXN2026DEV0016",
      "status": "success",
      "source_id": "SRC-SWITCH",
      "record": {
       "txn_ref": "TXN2026DEV0016",
       "rrn": "630000126704",
       "amount": 4500,
       "currency": "INR",
       "initiated_at": "2026-11-26T09:26:00+05:30",
       "payer_vpa": "payer16@synbank",
       "payee_vpa": "merchant1@synpsp",
       "status": "FAILURE",
       "response_code": "91",
       "source_id": "SRC-SWITCH",
       "evidence_id": "EV-SW-DEV016"
      },
      "evidence_id": "EV-SW-DEV016",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_npci_status",
      "args": {
       "txn_ref": "TXN2026DEV0016"
      }
     },
     "result": {
      "system": "npci_status",
      "txn_ref": "TXN2026DEV0016",
      "status": "success",
      "source_id": "SRC-NPCI",
      "record": {
       "txn_ref": "TXN2026DEV0016",
       "rrn": "630000126704",
       "npci_status": "FAILURE",
       "settlement_status": "REVERSED",
       "settlement_date": null,
       "last_updated": "2026-11-26T10:26:00+05:30",
       "source_id": "SRC-NPCI",
       "evidence_id": "EV-NPCI-DEV016"
      },
      "evidence_id": "EV-NPCI-DEV016",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "evaluate_rule",
      "args": {
       "category": "failed_upi_merchant_payment",
       "transaction_date": "2026-11-26",
       "as_of": "2026-12-04"
      }
     },
     "result": {
      "status": "calculated",
      "category": "failed_upi_merchant_payment",
      "rule_id": "RBI-2019-67-UPI-MERCHANT",
      "deadline_date": "2026-12-01",
      "delay_days": 3,
      "amount_inr": 300,
      "amount_type": "per_day_of_delay",
      "source_name": "RBI/2019-20/67, Harmonisation of TAT and customer compensation for failed transactions (Annex, row 4(b))",
      "source_url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11693",
      "currency_status": "unverified",
      "labels": [
       "Rule currency unverified: use only as a labelled synthetic demonstration",
       "Calendar days: assumption, not checked against the circular text"
      ],
      "reasons": []
     }
    }
   ],
   "llm_calls": 5,
   "tool_calls": 4
  },
  {
   "complaint_id": "C-DEV-009",
   "language_hint": "hinglish",
   "received_at": "2026-11-03T10:34:00+05:30",
   "complaint_text": "Maine 2 Nov ko UPI se Rs 12,000 diye lekin receiver bol raha hai ki use paisa nahi mila. Reference TXN2026DEV0009. Mujhe mere paise wapas chahiye.",
   "status": "recommendation",
   "recommendation": {
    "root_cause": "transaction_successful",
    "expected_action": "explain_to_customer_no_refund",
    "escalate": false,
    "rule_id": null,
    "compensation_inr": 0,
    "evidence_ids": [
     "EV-CBS-DEV009",
     "EV-SW-DEV009",
     "EV-NPCI-DEV009"
    ],
    "customer_reply_draft": "Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. No action has been taken on your account yet."
   },
   "reasons": [],
   "steps": [
    {
     "call": {
      "tool": "lookup_core_banking",
      "args": {
       "txn_ref": "TXN2026DEV0009"
      }
     },
     "result": {
      "system": "core_banking",
      "txn_ref": "TXN2026DEV0009",
      "status": "success",
      "source_id": "SRC-CBS",
      "record": {
       "txn_ref": "TXN2026DEV0009",
       "account_ref": "ACC-8392",
       "customer_ref": "CUST-86105",
       "debit_amount": 12000,
       "currency": "INR",
       "debit_timestamp": "2026-11-02T10:34:00+05:30",
       "debit_status": "POSTED",
       "reversal_status": "NONE",
       "reversal_timestamp": null,
       "source_id": "SRC-CBS",
       "evidence_id": "EV-CBS-DEV009"
      },
      "evidence_id": "EV-CBS-DEV009",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_upi_switch",
      "args": {
       "txn_ref": "TXN2026DEV0009"
      }
     },
     "result": {
      "system": "upi_switch",
      "txn_ref": "TXN2026DEV0009",
      "status": "success",
      "source_id": "SRC-SWITCH",
      "record": {
       "txn_ref": "TXN2026DEV0009",
       "rrn": "630000071271",
       "amount": 12000,
       "currency": "INR",
       "initiated_at": "2026-11-02T10:34:00+05:30",
       "payer_vpa": "payer9@synbank",
       "payee_vpa": "person1@synbank",
       "status": "SUCCESS",
       "response_code": "00",
       "source_id": "SRC-SWITCH",
       "evidence_id": "EV-SW-DEV009"
      },
      "evidence_id": "EV-SW-DEV009",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_npci_status",
      "args": {
       "txn_ref": "TXN2026DEV0009"
      }
     },
     "result": {
      "system": "npci_status",
      "txn_ref": "TXN2026DEV0009",
      "status": "success",
      "source_id": "SRC-NPCI",
      "record": {
       "txn_ref": "TXN2026DEV0009",
       "rrn": "630000071271",
       "npci_status": "SUCCESS",
       "settlement_status": "SETTLED",
       "settlement_date": "2026-11-03",
       "last_updated": "2026-11-02T11:34:00+05:30",
       "source_id": "SRC-NPCI",
       "evidence_id": "EV-NPCI-DEV009"
      },
      "evidence_id": "EV-NPCI-DEV009",
      "message": ""
     }
    }
   ],
   "llm_calls": 4,
   "tool_calls": 3
  },
  {
   "complaint_id": "C-DEV-001",
   "language_hint": "hinglish",
   "received_at": "2026-11-27T18:18:00+05:30",
   "complaint_text": "Maine 24 Nov ko Rs 12,000 ka UPI payment kiya, payment fail ho gaya lekin paisa account se kat gaya. Reference TXN2026DEV0001. Please check karo.",
   "status": "recommendation",
   "recommendation": {
    "root_cause": "undetermined_missing_switch_record",
    "expected_action": "escalate_missing_evidence",
    "escalate": true,
    "rule_id": null,
    "compensation_inr": null,
    "evidence_ids": [
     "EV-CBS-DEV001",
     "EV-NPCI-DEV001"
    ],
    "customer_reply_draft": "Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. No action has been taken on your account yet."
   },
   "reasons": [],
   "steps": [
    {
     "call": {
      "tool": "lookup_core_banking",
      "args": {
       "txn_ref": "TXN2026DEV0001"
      }
     },
     "result": {
      "system": "core_banking",
      "txn_ref": "TXN2026DEV0001",
      "status": "success",
      "source_id": "SRC-CBS",
      "record": {
       "txn_ref": "TXN2026DEV0001",
       "account_ref": "ACC-7587",
       "customer_ref": "CUST-97785",
       "debit_amount": 12000,
       "currency": "INR",
       "debit_timestamp": "2026-11-24T18:18:00+05:30",
       "debit_status": "POSTED",
       "reversal_status": "NONE",
       "reversal_timestamp": null,
       "source_id": "SRC-CBS",
       "evidence_id": "EV-CBS-DEV001"
      },
      "evidence_id": "EV-CBS-DEV001",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_upi_switch",
      "args": {
       "txn_ref": "TXN2026DEV0001"
      }
     },
     "result": {
      "system": "upi_switch",
      "txn_ref": "TXN2026DEV0001",
      "status": "missing",
      "source_id": "SRC-SWITCH",
      "record": null,
      "evidence_id": null,
      "message": "no record for this reference in upi_switch"
     }
    },
    {
     "call": {
      "tool": "lookup_npci_status",
      "args": {
       "txn_ref": "TXN2026DEV0001"
      }
     },
     "result": {
      "system": "npci_status",
      "txn_ref": "TXN2026DEV0001",
      "status": "success",
      "source_id": "SRC-NPCI",
      "record": {
       "txn_ref": "TXN2026DEV0001",
       "rrn": "630000007919",
       "npci_status": "FAILURE",
       "settlement_status": "REVERSED",
       "settlement_date": null,
       "last_updated": "2026-11-24T19:18:00+05:30",
       "source_id": "SRC-NPCI",
       "evidence_id": "EV-NPCI-DEV001"
      },
      "evidence_id": "EV-NPCI-DEV001",
      "message": ""
     }
    }
   ],
   "llm_calls": 4,
   "tool_calls": 3
  },
  {
   "complaint_id": "C-DEV-003",
   "language_hint": "hi",
   "received_at": "2026-11-15T13:35:00+05:30",
   "complaint_text": "मैंने 11 नवंबर को UPI से Rs 1,850 दिए लेकिन पाने वाले का कहना है कि उन्हें पैसे नहीं मिले। रेफरेंस TXN2026DEV0003। मुझे मेरे पैसे वापस चाहिए।",
   "status": "recommendation",
   "recommendation": {
    "root_cause": "conflicting_records_amount",
    "expected_action": "escalate_conflicting_records",
    "escalate": true,
    "rule_id": null,
    "compensation_inr": null,
    "evidence_ids": [
     "EV-CBS-DEV003",
     "EV-SW-DEV003",
     "EV-NPCI-DEV003"
    ],
    "customer_reply_draft": "Thank you for contacting us. We are reviewing your complaint and a bank officer will confirm the outcome. No action has been taken on your account yet."
   },
   "reasons": [],
   "steps": [
    {
     "call": {
      "tool": "lookup_core_banking",
      "args": {
       "txn_ref": "TXN2026DEV0003"
      }
     },
     "result": {
      "system": "core_banking",
      "txn_ref": "TXN2026DEV0003",
      "status": "success",
      "source_id": "SRC-CBS",
      "record": {
       "txn_ref": "TXN2026DEV0003",
       "account_ref": "ACC-1542",
       "customer_ref": "CUST-29640",
       "debit_amount": 1850,
       "currency": "INR",
       "debit_timestamp": "2026-11-11T13:35:00+05:30",
       "debit_status": "POSTED",
       "reversal_status": "NONE",
       "reversal_timestamp": null,
       "source_id": "SRC-CBS",
       "evidence_id": "EV-CBS-DEV003"
      },
      "evidence_id": "EV-CBS-DEV003",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_upi_switch",
      "args": {
       "txn_ref": "TXN2026DEV0003"
      }
     },
     "result": {
      "system": "upi_switch",
      "txn_ref": "TXN2026DEV0003",
      "status": "success",
      "source_id": "SRC-SWITCH",
      "record": {
       "txn_ref": "TXN2026DEV0003",
       "rrn": "630000023757",
       "amount": 2350,
       "currency": "INR",
       "initiated_at": "2026-11-11T13:35:00+05:30",
       "payer_vpa": "payer3@synbank",
       "payee_vpa": "person1@synbank",
       "status": "SUCCESS",
       "response_code": "00",
       "source_id": "SRC-SWITCH",
       "evidence_id": "EV-SW-DEV003"
      },
      "evidence_id": "EV-SW-DEV003",
      "message": ""
     }
    },
    {
     "call": {
      "tool": "lookup_npci_status",
      "args": {
       "txn_ref": "TXN2026DEV0003"
      }
     },
     "result": {
      "system": "npci_status",
      "txn_ref": "TXN2026DEV0003",
      "status": "success",
      "source_id": "SRC-NPCI",
      "record": {
       "txn_ref": "TXN2026DEV0003",
       "rrn": "630000023757",
       "npci_status": "SUCCESS",
       "settlement_status": "SETTLED",
       "settlement_date": "2026-11-12",
       "last_updated": "2026-11-11T14:35:00+05:30",
       "source_id": "SRC-NPCI",
       "evidence_id": "EV-NPCI-DEV003"
      },
      "evidence_id": "EV-NPCI-DEV003",
      "message": ""
     }
    }
   ],
   "llm_calls": 4,
   "tool_calls": 3
  }
 ]
};
