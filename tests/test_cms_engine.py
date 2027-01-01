#!/usr/bin/env python3
"""Unit tests for BillShield's deterministic CMS rules engine & demo scenarios."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.cms_engine import run_cms_audit
from backend.demo_bills import DEMO_BILLS


def test_er_surprise_bill_rules() -> None:
    bill = next(b for b in DEMO_BILLS if b["id"] == "er-surprise-nsa")
    res = run_cms_audit(bill)
    s = res["summary"]
    assert s["nsa_violation_lines"] >= 3, f"Expected NSA hits for 99285/74177/93010, got {s}"
    assert s["unbundled_lines"] >= 2, f"Expected NCCI hits for 82565/93010, got {s}"
    assert s["duplicate_lines"] >= 1, f"Expected duplicate 84484, got {s}"
    assert s["vague_revcode_lines"] == 1, f"Expected vague rev code 0250, got {s}"
    assert s["charity_care_501r_applicable"] is True
    assert s["estimated_disputable_savings_usd"] > 3000.0
    # Verify real-world ground ambulance nuance (excluded from federal NSA!)
    amb = next(f for f in res["findings"] if f["code"] == "A0427")
    assert any("GROUND_AMBULANCE_NOTE" in fl for fl in amb["flags"])
    assert not any("NSA_PROTECTION" in fl for fl in amb["flags"])
    print(
        f"[PASS] ER Surprise Bill: ${s['total_patient_responsibility_usd']:,.2f} due -> "
        f"${s['estimated_disputable_savings_usd']:,.2f} disputable | risk={s['deterministic_risk_score']}/100"
    )


def test_surgical_unbundling_rules() -> None:
    bill = next(b for b in DEMO_BILLS if b["id"] == "surgical-unbundling")
    res = run_cms_audit(bill)
    s = res["summary"]
    assert s["unbundled_lines"] == 2, f"Expected 45378 + 85027 unbundled, got {s}"
    assert s["nsa_violation_lines"] == 1, f"Expected OON anesthesia 00840 NSA, got {s}"
    assert s["charity_care_501r_applicable"] is False
    print(
        f"[PASS] Surgical Unbundling: ${s['total_patient_responsibility_usd']:,.2f} due -> "
        f"${s['estimated_disputable_savings_usd']:,.2f} disputable | risk={s['deterministic_risk_score']}/100"
    )


def test_duplicate_outpatient_rules() -> None:
    bill = next(b for b in DEMO_BILLS if b["id"] == "duplicate-outpatient")
    res = run_cms_audit(bill)
    s = res["summary"]
    assert s["duplicate_lines"] == 1, f"Expected duplicate 71046, got {s}"
    assert s["unbundled_lines"] == 1, f"Expected 80048 bundled in 80053, got {s}"
    assert s["charity_care_501r_applicable"] is True
    assert "190% FPL" in (s["charity_care_note"] or "")
    print(
        f"[PASS] Duplicate Outpatient: ${s['total_patient_responsibility_usd']:,.2f} due -> "
        f"${s['estimated_disputable_savings_usd']:,.2f} disputable | risk={s['deterministic_risk_score']}/100"
    )


def test_zero_secrets_in_repo() -> None:
    patterns = [
        r"AIza[0-9A-Za-z\-_]{35}",
        r"-----BEGIN (RSA |EC )?PRIVATE KEY-----",
        r"gh[pousr]_[A-Za-z0-9]{20,}",
        r"ya29\.[0-9A-Za-z\-_]+",
    ]
    scanned = 0
    for path in ROOT.rglob("*"):
        if path.is_dir() or "node_modules" in path.parts or "dist" in path.parts or ".venv" in path.parts:
            continue
        if path.name == "test_cms_engine.py":
            continue
        if path.suffix.lower() in {".py", ".js", ".jsx", ".json", ".md", ".css", ".html", ".example", ""}:
            txt = path.read_text(encoding="utf-8", errors="ignore")
            scanned += 1
            for pat in patterns:
                assert not re.search(pat, txt), f"Secret pattern matched in {path.relative_to(ROOT)}"
    print(f"[PASS] Zero-secret scan passed across {scanned} files")


def main() -> None:
    test_er_surprise_bill_rules()
    test_surgical_unbundling_rules()
    test_duplicate_outpatient_rules()
    test_zero_secrets_in_repo()
    print("\nALL BILLSHIELD TESTS PASSED!")


if __name__ == "__main__":
    main()
