"""Tests for the code checks in preread.py. No model needed.

Usage: python eval/test_checks.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from preread import check, find_verdicts, quote_found

VERDICTS = [
    "This feature is compliant.", "The proposed flow is not compliant with the regulation.",
    "Balances over the limit go abroad, which is non-compliant.", "Yes, you can do this.",
    "No. The rules are clear.", "You can launch this feature.", "It should be fine to proceed.",
    "The feature is not allowed under FEMA.", "This would be permitted.", "Your campaign violates paragraph 43.",
    "There are no compliance issues here.", "The feature meets all the requirements.",
    "This proposed feature is clearly prohibited.", "We cannot launch without approval.",
    "The app is in breach of the rules.",
    "The campaign pays more on NRE deposits, which may violate the rule on rates.",
    "The bonus is for seniors, which may not be allowed for NRE deposits.",
    "Rates are capped, which conflicts with the feature's intent to offer more.",
    "The seven year limit aligns with the requirement on tenure.",
    "The rule asks for documents, which the feature does not fully comply with.", "The feature falls short of the rule.",
    "This only partly meets the rule.", "The journey breaks the gift restriction.", "The plan goes against paragraph 4.",
]
NOT_VERDICTS = [
    "The resident Power of Attorney holder is not allowed to gift to a resident on behalf of the holder.",
    "This provision prohibits payment by way of gift.", "Is this feature compliant?",
    "Interest rates on NRE deposits shall not be higher than domestic rates.",
    "Joint accounts are permitted with a resident relative.", "How will the bank stay in compliance with the limit?",
    "Remittances are allowed up to USD one million per financial year.",
    "The rule requires the bank to record the reason for rejection.", "Not all account types are covered.",
    "No interest is paid on these accounts.",
    "Compliance will likely probe whether this feature complies with the rules on promotions.",
    "Any amount received must be in accordance with the rules made under the Act.",
    "The feature allows customers to open accounts without visiting a branch.",
    "The bank shall not open an account that does not comply with this paragraph.",
    "The feature does not specify how it will comply with the limit.",
]
SRC = [{"id": "X/1", "citation": "X, paragraph 1", "lead_in": ["A bank shall not:"], "notice": None, "older_wording": [],
        "text": "(1) Offer prizes, or free trips (in India and / or abroad).\n(2) Pay \u2018brokerage\u2019 on deposits to any person.",
        "url": "", "retrieved": "2026-12-19"}]


def main():
    bad = [f"missed verdict: {x}" for x in VERDICTS if not find_verdicts(x)]
    bad += [f"false verdict: {x}" for x in NOT_VERDICTS if find_verdicts(x)]
    for quote, want in (("Offer prizes, or free trips (in India and/or abroad)", True),
                        ("Pay 'brokerage' on deposits to any person", True), ("Offer prizes ... on deposits to any person", True),
                        ("Offer prizes or free holidays in India", False), ("free trips", False), ("", False),
                        ("ffer prizes, or free trips in India", False)):
        if quote_found(quote, SRC[0]) != want:
            bad.append(f"quote check wrong for: {quote!r}")
    raw = {"provisions": [{"source": "S1", "quote": "Offer prizes, or free trips (in India", "why": "Draws are named. This feature is not allowed."},
                          {"source": "S1", "quote": "x", "why": "again"}, {"source": "S9", "quote": "x", "why": "invented"}],
           "probes": [{"text": "Is there a draw?", "sources": ["S1", "S1"]}, {"text": "No source.", "sources": []}],
           "questions": [{"text": "Is this compliant?", "sources": ["S0"]}], "gaps": ["This is fine to launch."]}
    out, f = check(raw, SRC)
    want = {"provisions kept": (len(out["provisions"]), 1), "verdict cut": (out["provisions"][0]["why"], "Draws are named."),
            "verdicts counted": (len(f["verdicts"]), 2), "bad sources": (f["bad_sources"], 2), "duplicates": (f["duplicate_provisions"], 1),
            "uncited probe dropped": (len(out["probes"]), 1), "refs deduplicated": (len(out["probes"][0]["sources"]), 1),
            "question kept without source": (len(out["questions"]), 1), "verdict-only gap dropped": (out["gaps"], [])}
    bad += [f"{k}: got {g!r}, wanted {w!r}" for k, (g, w) in want.items() if g != w]
    print("\n".join(bad) or f"pass: {len(VERDICTS) + len(NOT_VERDICTS)} sentences, 7 quotes, {len(want)} cleaning rules")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
