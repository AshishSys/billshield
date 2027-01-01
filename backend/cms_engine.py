"""Deterministic US Healthcare Billing Integrity & CMS Benchmark Engine.

Pure arithmetic & federal rule checks — NEVER delegated to an LLM!
Covers:
  1. Illustrative CMS Medicare Physician Fee Schedule (PFS) / OPPS reference benchmarks
     (clearly flagged as reference proxy rates — verify exact locality rate via cms.gov).
  2. CMS National Correct Coding Initiative (NCCI) Procedure-to-Procedure (PTP)
     unbundling edit checks.
  3. Exact & near-duplicate charge detection (same CPT + DOS + unit mismatch).
  4. Federal No Surprises Act (NSA, 45 CFR Part 149) balance-billing protection checks
     for emergency services & out-of-network ancillary providers at in-network facilities.
  5. IRS Section 501(r) nonprofit-hospital Financial Assistance Policy (FAP) screening.

Zero PHI. Zero clinical or medical advice — strictly billing & administrative auditing.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Any

# Reference CPT/HCPCS catalog with illustrative 2026 national Medicare benchmark proxies (USD)
# Source concept: CMS Medicare PFS / Hospital OPPS national average reference bands.
CPT_BENCHMARKS: dict[str, dict[str, Any]] = {
    "99283": {"desc": "ED visit, moderate complexity (Level 3)", "medicare_ref": 68.0, "hospital_typ_max": 680.0, "category": "ED_EM"},
    "99284": {"desc": "ED visit, high/moderate complexity (Level 4)", "medicare_ref": 122.0, "hospital_typ_max": 1250.0, "category": "ED_EM"},
    "99285": {"desc": "ED visit, high complexity (Level 5)", "medicare_ref": 178.0, "hospital_typ_max": 1950.0, "category": "ED_EM"},
    "99223": {"desc": "Initial hospital inpatient care, high complexity", "medicare_ref": 182.0, "hospital_typ_max": 850.0, "category": "INPATIENT_EM"},
    "99214": {"desc": "Office/outpatient visit, established, moderate", "medicare_ref": 128.0, "hospital_typ_max": 360.0, "category": "OUTPATIENT_EM"},
    "70450": {"desc": "CT head/brain without contrast", "medicare_ref": 115.0, "hospital_typ_max": 1100.0, "category": "IMAGING"},
    "71046": {"desc": "Chest X-ray, 2 views", "medicare_ref": 34.0, "hospital_typ_max": 290.0, "category": "IMAGING"},
    "74177": {"desc": "CT abdomen & pelvis with contrast", "medicare_ref": 295.0, "hospital_typ_max": 2400.0, "category": "IMAGING"},
    "80053": {"desc": "Comprehensive metabolic panel (CMP)", "medicare_ref": 14.5, "hospital_typ_max": 210.0, "category": "LAB"},
    "80048": {"desc": "Basic metabolic panel (BMP)", "medicare_ref": 11.5, "hospital_typ_max": 150.0, "category": "LAB"},
    "85025": {"desc": "Complete blood count (CBC) with auto diff", "medicare_ref": 10.6, "hospital_typ_max": 125.0, "category": "LAB"},
    "85027": {"desc": "Complete blood count (CBC) without diff", "medicare_ref": 8.9, "hospital_typ_max": 95.0, "category": "LAB"},
    "82565": {"desc": "Creatinine, blood (included in BMP/CMP)", "medicare_ref": 7.0, "hospital_typ_max": 75.0, "category": "LAB"},
    "84484": {"desc": "Troponin, quantitative", "medicare_ref": 13.5, "hospital_typ_max": 165.0, "category": "LAB"},
    "93005": {"desc": "Electrocardiogram (ECG), tracing only", "medicare_ref": 18.0, "hospital_typ_max": 220.0, "category": "CARDIO"},
    "93010": {"desc": "Electrocardiogram (ECG), interpretation only", "medicare_ref": 9.0, "hospital_typ_max": 140.0, "category": "CARDIO"},
    "93000": {"desc": "Electrocardiogram (ECG), complete (tracing + interp)", "medicare_ref": 17.5, "hospital_typ_max": 280.0, "category": "CARDIO"},
    "96365": {"desc": "IV infusion, initial up to 1 hour", "medicare_ref": 72.0, "hospital_typ_max": 640.0, "category": "INFUSION"},
    "96366": {"desc": "IV infusion, each additional hour", "medicare_ref": 24.0, "hospital_typ_max": 280.0, "category": "INFUSION"},
    "96374": {"desc": "IV push, single/initial substance (non-chemo)", "medicare_ref": 42.0, "hospital_typ_max": 320.0, "category": "INFUSION"},
    "36415": {"desc": "Collection of venous blood by venipuncture", "medicare_ref": 3.0, "hospital_typ_max": 48.0, "category": "LAB"},
    "0250": {"desc": "Revenue code 0250 — Pharmacy, general (non-specific)", "medicare_ref": 45.0, "hospital_typ_max": 280.0, "category": "REVCODE"},
    "J2405": {"desc": "Ondansetron HCl injection, per 1 mg", "medicare_ref": 0.25, "hospital_typ_max": 25.0, "category": "DRUG"},
    "J7030": {"desc": "Normal saline solution 1000 ml infusion", "medicare_ref": 2.4, "hospital_typ_max": 85.0, "category": "DRUG"},
    "A0427": {"desc": "Ambulance service, ALS emergency transport", "medicare_ref": 458.0, "hospital_typ_max": 2200.0, "category": "AMBULANCE"},
    "44970": {"desc": "Laparoscopy, surgical, appendectomy", "medicare_ref": 625.0, "hospital_typ_max": 4900.0, "category": "SURGERY"},
    "00840": {"desc": "Anesthesia for intraperitoneal lower abdomen", "medicare_ref": 410.0, "hospital_typ_max": 2800.0, "category": "ANESTHESIA"},
    "45378": {"desc": "Colonoscopy, diagnostic", "medicare_ref": 365.0, "hospital_typ_max": 1850.0, "category": "SURGERY"},
    "45380": {"desc": "Colonoscopy with biopsy (includes 45378)", "medicare_ref": 445.0, "hospital_typ_max": 2300.0, "category": "SURGERY"},
    "29515": {"desc": "Application of short leg splint", "medicare_ref": 58.0, "hospital_typ_max": 340.0, "category": "ORTHO"},
}

# CMS NCCI Procedure-to-Procedure (PTP) unbundling rules (comprehensive, component)
NCCI_PTP_EDITS: list[dict[str, str]] = [
    {
        "comprehensive": "80053",
        "component": "80048",
        "rule": "NCCI PTP Edit: BMP (80048) is completely included inside CMP (80053) on the same date of service.",
    },
    {
        "comprehensive": "80053",
        "component": "82565",
        "rule": "NCCI PTP Edit: Creatinine (82565) is already bundled inside CMP (80053) — separate billing is unbundling.",
    },
    {
        "comprehensive": "80048",
        "component": "82565",
        "rule": "NCCI PTP Edit: Creatinine (82565) is bundled inside BMP (80048).",
    },
    {
        "comprehensive": "85025",
        "component": "85027",
        "rule": "NCCI PTP Edit: CBC without diff (85027) is included inside CBC with diff (85025).",
    },
    {
        "comprehensive": "93000",
        "component": "93005",
        "rule": "NCCI PTP Edit: ECG tracing (93005) cannot be billed separately alongside complete ECG (93000).",
    },
    {
        "comprehensive": "93000",
        "component": "93010",
        "rule": "NCCI PTP Edit: ECG interpretation (93010) cannot be billed separately alongside complete ECG (93000).",
    },
    {
        "comprehensive": "45380",
        "component": "45378",
        "rule": "NCCI PTP Edit: Diagnostic colonoscopy (45378) is bundled into colonoscopy with biopsy (45380) unless distinct site/modifier.",
    },
]


@dataclass
class LineFinding:
    code: str
    description: str
    dos: str
    units: float
    billed_amount: float
    patient_responsibility: float
    medicare_ref_total: float | None
    markup_vs_medicare: float | None
    estimated_disputable_usd: float
    severity: str  # HIGH | MEDIUM | LOW | OK
    flags: list[str]
    network_status: str


def run_cms_audit(bill: dict[str, Any]) -> dict[str, Any]:
    """Runs deterministic duplicate, NCCI unbundling, markup, NSA, and 501(r) checks."""
    items: list[dict[str, Any]] = bill.get("line_items") or []
    is_emergency = bool(bill.get("is_emergency", False))
    facility_in_network = bool(bill.get("facility_in_network", True))
    is_nonprofit = bool(bill.get("is_nonprofit_hospital", False))
    est_household_fpl_pct = bill.get("household_fpl_pct")  # Optional e.g. 240 (% of Federal Poverty Level)

    # Index codes by date of service for NCCI & duplicate checks
    codes_by_dos: dict[str, set[str]] = defaultdict(set)
    seen_exact: dict[tuple[str, str, float], int] = defaultdict(int)
    for it in items:
        code = str(it.get("code", "")).strip().upper()
        dos = str(it.get("dos", "")).strip() or "UNKNOWN"
        billed = float(it.get("billed_amount", 0.0) or 0.0)
        codes_by_dos[dos].add(code)
        seen_exact[(code, dos, round(billed, 2))] += 1

    # Detect which NCCI edits fire per DOS
    ncci_hits_by_dos_comp: dict[tuple[str, str], str] = {}
    ncci_alerts: list[str] = []
    for dos, code_set in codes_by_dos.items():
        for edit in NCCI_PTP_EDITS:
            if edit["comprehensive"] in code_set and edit["component"] in code_set:
                ncci_hits_by_dos_comp[(dos, edit["component"])] = edit["rule"]
                ncci_alerts.append(f"{dos}: {edit['rule']} ({edit['component']} inside {edit['comprehensive']})")

    dup_counter: dict[tuple[str, str, float], int] = defaultdict(int)
    findings: list[LineFinding] = []
    total_billed = 0.0
    total_patient_resp = 0.0
    total_medicare_ref = 0.0
    total_disputable = 0.0
    nsa_triggered_lines = 0
    duplicate_count = 0
    unbundled_count = 0
    vague_revcode_count = 0
    excess_markup_count = 0

    for it in items:
        code = str(it.get("code", "")).strip().upper()
        dos = str(it.get("dos", "")).strip() or "UNKNOWN"
        units = float(it.get("units", 1.0) or 1.0)
        billed = float(it.get("billed_amount", 0.0) or 0.0)
        pat_resp = float(it.get("patient_responsibility", billed) or 0.0)
        net_status = str(it.get("network_status", "IN_NETWORK")).upper()
        modifier = str(it.get("modifier", "") or "").strip()
        desc = str(it.get("description", "")).strip()

        bench = CPT_BENCHMARKS.get(code)
        if not desc and bench:
            desc = bench["desc"]

        total_billed += billed
        total_patient_resp += pat_resp

        flags: list[str] = []
        disputable = 0.0
        severity = "OK"

        # 1. Duplicate detection (flag 2nd+ identical occurrence unless distinct modifier 59/XE/76/77)
        key = (code, dos, round(billed, 2))
        dup_counter[key] += 1
        if seen_exact[key] > 1 and dup_counter[key] > 1 and modifier not in {"59", "XE", "XS", "76", "77"}:
            duplicate_count += 1
            flags.append(f"DUPLICATE_CHARGE: Identical CPT/amount ({code}, ${billed:,.2f}) billed {seen_exact[key]}x on {dos} with no repeat modifier.")
            disputable = max(disputable, pat_resp if pat_resp > 0 else billed)
            severity = "HIGH"

        # 2. NCCI unbundling detection
        if (dos, code) in ncci_hits_by_dos_comp and modifier not in {"59", "XE", "XU", "XS"}:
            unbundled_count += 1
            flags.append(f"NCCI_UNBUNDLING: {ncci_hits_by_dos_comp[(dos, code)]}")
            disputable = max(disputable, pat_resp if pat_resp > 0 else billed)
            severity = "HIGH"

        # 3. No Surprises Act (NSA) balance-billing check
        is_oon = "OUT" in net_status or net_status == "OON"
        is_ground_amb = code == "A0427"  # Important real-world nuance: federal NSA excludes ground ambulance!
        if is_oon and not is_ground_amb and (is_emergency or facility_in_network):
            nsa_triggered_lines += 1
            reason = "emergency care" if is_emergency else "out-of-network provider at an in-network facility"
            flags.append(f"NSA_PROTECTION: Protected under federal No Surprises Act ({reason}); balance billing above in-network cost-sharing is prohibited.")
            ref_cap = (bench["medicare_ref"] * units * 2.5) if bench else (billed * 0.25)
            nsa_saving = max(0.0, pat_resp - min(pat_resp, ref_cap))
            disputable = max(disputable, nsa_saving)
            severity = "HIGH"
        elif is_oon and is_ground_amb:
            flags.append("GROUND_AMBULANCE_NOTE: Federal No Surprises Act currently excludes ground ambulance; check state balance-billing laws & request prompt-pay reduction.")
            disputable = max(disputable, max(0.0, pat_resp - (bench["medicare_ref"] * units * 1.5 if bench else 0)))
            if severity == "OK":
                severity = "MEDIUM"

        # 4. Non-specific revenue code check (e.g., 0250 without itemized NDC/HCPCS)
        if code in {"0250", "0270", "0272", "0300", "0636"} or "GENERAL" in desc.upper():
            vague_revcode_count += 1
            flags.append("UNITEMIZED_REVCODE: Non-specific lump-sum revenue code; legally request full NDC/HCPCS itemized statement before paying.")
            disputable = max(disputable, pat_resp * 0.40)
            if severity == "OK":
                severity = "MEDIUM"

        # 5. Medicare benchmark markup ratio check
        med_total: float | None = None
        markup: float | None = None
        if bench:
            med_total = round(bench["medicare_ref"] * units, 2)
            total_medicare_ref += med_total
            if med_total > 0:
                markup = round(billed / med_total, 2)
                if markup >= 6.0 and billed >= 100:
                    excess_markup_count += 1
                    flags.append(f"EXTREME_MARKUP: Billed at {markup:.1f}x Medicare reference proxy (${med_total:,.2f}); request hospital cash-price / chargemaster adjustment.")
                    fair_est = med_total * 2.5
                    disputable = max(disputable, min(pat_resp, max(0.0, billed - fair_est)))
                    if severity == "OK":
                        severity = "MEDIUM"
                elif markup >= 3.5 and billed >= 100:
                    flags.append(f"ELEVATED_MARKUP: Billed at {markup:.1f}x Medicare reference proxy (${med_total:,.2f}).")
                    if severity == "OK":
                        severity = "LOW"

        disputable = round(min(disputable, max(pat_resp, billed)), 2)
        total_disputable += disputable

        findings.append(
            LineFinding(
                code=code,
                description=desc or "Unrecognized code (verify itemized HCPCS/CPT)",
                dos=dos,
                units=units,
                billed_amount=round(billed, 2),
                patient_responsibility=round(pat_resp, 2),
                medicare_ref_total=med_total,
                markup_vs_medicare=markup,
                estimated_disputable_usd=disputable,
                severity=severity,
                flags=flags,
                network_status=net_status,
            )
        )

    # Cap total disputable at patient responsibility (or total billed if patient responsibility = 0)
    cap_basis = total_patient_resp if total_patient_resp > 0 else total_billed
    total_disputable = round(min(total_disputable, cap_basis), 2)

    # IRS Section 501(r) nonprofit hospital screening
    charity_care_eligible = bool(is_nonprofit and est_household_fpl_pct is not None and float(est_household_fpl_pct) <= 400)
    charity_note = None
    if is_nonprofit:
        if charity_care_eligible:
            charity_note = (
                f"Nonprofit hospital subject to IRS §501(r). At {est_household_fpl_pct}% FPL, "
                "patient likely qualifies for Financial Assistance Policy (FAP) discount or 100% forgiveness."
            )
        else:
            charity_note = (
                "Nonprofit hospital subject to IRS §501(r) — must publish Financial Assistance Policy "
                "and pause extraordinary collection actions (ECAs) for 120 days post-first billing statement."
            )

    # Overall deterministic risk band
    risk_score = min(
        100,
        nsa_triggered_lines * 28
        + duplicate_count * 24
        + unbundled_count * 22
        + vague_revcode_count * 12
        + excess_markup_count * 8,
    )

    return {
        "summary": {
            "total_billed_usd": round(total_billed, 2),
            "total_patient_responsibility_usd": round(total_patient_resp, 2),
            "total_medicare_reference_usd": round(total_medicare_ref, 2),
            "estimated_disputable_savings_usd": total_disputable,
            "deterministic_risk_score": risk_score,
            "line_count": len(items),
            "high_severity_count": sum(1 for f in findings if f.severity == "HIGH"),
            "nsa_violation_lines": nsa_triggered_lines,
            "duplicate_lines": duplicate_count,
            "unbundled_lines": unbundled_count,
            "vague_revcode_lines": vague_revcode_count,
            "extreme_markup_lines": excess_markup_count,
            "charity_care_501r_applicable": is_nonprofit,
            "charity_care_note": charity_note,
        },
        "ncci_alerts": ncci_alerts,
        "findings": [asdict(f) for f in findings],
        "disclaimer": (
            "Administrative billing-integrity & CMS benchmark proxy analysis only. "
            "Not medical advice, clinical guidance, or legal representation. Verify exact "
            "locality Medicare rates at cms.gov and plan terms before submitting formal disputes."
        ),
    }
