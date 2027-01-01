"""Three realistic, completely synthetic US hospital bill demo scenarios.

ZERO real patient data / ZERO real PHI. Built strictly to demonstrate every
major US billing protection pathway in < 5 seconds during judging!
"""

from __future__ import annotations

DEMO_BILLS: list[dict] = [
    {
        "id": "er-surprise-nsa",
        "title": "Emergency Room Surprise Bill",
        "subtitle": "Out-of-network ER physician + CT + ground ambulance at an in-network nonprofit hospital",
        "badge": "No Surprises Act",
        "provider_name": "Oakridge Regional Medical Center (Synthetic Demo)",
        "insurer_name": "Beacon Health PPO (Synthetic Demo)",
        "is_emergency": True,
        "facility_in_network": True,
        "is_nonprofit_hospital": True,
        "household_fpl_pct": 285,
        "raw_text": (
            "SYNTHETIC DEMO BILL (ZERO REAL PHI)\n"
            "Provider: Oakridge Regional Medical Center (Nonprofit 501c3) — IN-NETWORK FACILITY\n"
            "Encounter: Emergency Department Visit (Chest Pain & Syncope), Date: 2026-11-14\n"
            "Insurance: Beacon Health PPO\n"
            "1. 2026-11-14 | A0427 | Ambulance ALS emergency transport | Units: 1 | Billed: $2,850.00 | Patient Due: $2,850.00 | OUT_OF_NETWORK\n"
            "2. 2026-11-14 | 99285 | ED visit, high complexity (Level 5) | Units: 1 | Billed: $3,420.00 | Patient Due: $2,100.00 | OUT_OF_NETWORK\n"
            "3. 2026-11-14 | 74177 | CT abdomen & pelvis w/ contrast | Units: 1 | Billed: $4,200.00 | Patient Due: $1,950.00 | OUT_OF_NETWORK\n"
            "4. 2026-11-14 | 80053 | Comprehensive metabolic panel (CMP) | Units: 1 | Billed: $460.00 | Patient Due: $180.00 | IN_NETWORK\n"
            "5. 2026-11-14 | 82565 | Creatinine, blood | Units: 1 | Billed: $165.00 | Patient Due: $165.00 | IN_NETWORK\n"
            "6. 2026-11-14 | 93000 | ECG complete (tracing + interp) | Units: 1 | Billed: $540.00 | Patient Due: $220.00 | IN_NETWORK\n"
            "7. 2026-11-14 | 93010 | ECG interpretation only | Units: 1 | Billed: $380.00 | Patient Due: $380.00 | OUT_OF_NETWORK\n"
            "8. 2026-11-14 | 0250  | Pharmacy general charge (unitemized) | Units: 1 | Billed: $1,120.00 | Patient Due: $1,120.00 | IN_NETWORK\n"
            "9. 2026-11-14 | J7030 | Normal saline 1000 mL IV bag | Units: 2 | Billed: $485.00 | Patient Due: $485.00 | IN_NETWORK\n"
            "10. 2026-11-14 | 84484 | Troponin, quantitative | Units: 1 | Billed: $395.00 | Patient Due: $195.00 | IN_NETWORK\n"
            "11. 2026-11-14 | 84484 | Troponin, quantitative | Units: 1 | Billed: $395.00 | Patient Due: $395.00 | IN_NETWORK\n"
        ),
        "line_items": [
            {"code": "A0427", "description": "Ambulance ALS emergency transport", "dos": "2026-11-14", "units": 1, "billed_amount": 2850.0, "patient_responsibility": 2850.0, "network_status": "OUT_OF_NETWORK"},
            {"code": "99285", "description": "ED visit, high complexity (Level 5)", "dos": "2026-11-14", "units": 1, "billed_amount": 3420.0, "patient_responsibility": 2100.0, "network_status": "OUT_OF_NETWORK"},
            {"code": "74177", "description": "CT abdomen & pelvis with contrast", "dos": "2026-11-14", "units": 1, "billed_amount": 4200.0, "patient_responsibility": 1950.0, "network_status": "OUT_OF_NETWORK"},
            {"code": "80053", "description": "Comprehensive metabolic panel (CMP)", "dos": "2026-11-14", "units": 1, "billed_amount": 460.0, "patient_responsibility": 180.0, "network_status": "IN_NETWORK"},
            {"code": "82565", "description": "Creatinine, blood", "dos": "2026-11-14", "units": 1, "billed_amount": 165.0, "patient_responsibility": 165.0, "network_status": "IN_NETWORK"},
            {"code": "93000", "description": "Electrocardiogram (ECG), complete", "dos": "2026-11-14", "units": 1, "billed_amount": 540.0, "patient_responsibility": 220.0, "network_status": "IN_NETWORK"},
            {"code": "93010", "description": "Electrocardiogram (ECG), interp only", "dos": "2026-11-14", "units": 1, "billed_amount": 380.0, "patient_responsibility": 380.0, "network_status": "OUT_OF_NETWORK"},
            {"code": "0250", "description": "Pharmacy, general (unitemized)", "dos": "2026-11-14", "units": 1, "billed_amount": 1120.0, "patient_responsibility": 1120.0, "network_status": "IN_NETWORK"},
            {"code": "J7030", "description": "Normal saline 1000 ml infusion", "dos": "2026-11-14", "units": 2, "billed_amount": 485.0, "patient_responsibility": 485.0, "network_status": "IN_NETWORK"},
            {"code": "84484", "description": "Troponin, quantitative", "dos": "2026-11-14", "units": 1, "billed_amount": 395.0, "patient_responsibility": 195.0, "network_status": "IN_NETWORK"},
            {"code": "84484", "description": "Troponin, quantitative", "dos": "2026-11-14", "units": 1, "billed_amount": 395.0, "patient_responsibility": 395.0, "network_status": "IN_NETWORK"},
        ],
    },
    {
        "id": "surgical-unbundling",
        "title": "Outpatient Surgery Unbundling",
        "subtitle": "Colonoscopy w/ biopsy plus bundled diagnostic scope, OON anesthesiologist & duplicate labs",
        "badge": "NCCI Unbundling",
        "provider_name": "Harborview Ambulatory Surgery Center (Synthetic Demo)",
        "insurer_name": "Meridian Employer Plan (Synthetic Demo)",
        "is_emergency": False,
        "facility_in_network": True,
        "is_nonprofit_hospital": False,
        "household_fpl_pct": 420,
        "raw_text": (
            "SYNTHETIC DEMO BILL (ZERO REAL PHI)\n"
            "Provider: Harborview Ambulatory Surgery Center — IN-NETWORK FACILITY\n"
            "Date: 2026-10-22\n"
            "1. 2026-10-22 | 45380 | Colonoscopy with biopsy | Units: 1 | Billed: $3,800.00 | Patient Due: $760.00 | IN_NETWORK\n"
            "2. 2026-10-22 | 45378 | Colonoscopy, diagnostic | Units: 1 | Billed: $2,150.00 | Patient Due: $2,150.00 | IN_NETWORK\n"
            "3. 2026-10-22 | 00840 | Anesthesia lower abdomen (OON group) | Units: 1 | Billed: $3,100.00 | Patient Due: $2,480.00 | OUT_OF_NETWORK\n"
            "4. 2026-10-22 | 85025 | CBC with auto diff | Units: 1 | Billed: $210.00 | Patient Due: $60.00 | IN_NETWORK\n"
            "5. 2026-10-22 | 85027 | CBC without diff | Units: 1 | Billed: $135.00 | Patient Due: $135.00 | IN_NETWORK\n"
            "6. 2026-10-22 | 96365 | IV infusion initial hour | Units: 1 | Billed: $780.00 | Patient Due: $310.00 | IN_NETWORK\n"
            "7. 2026-10-22 | J2405 | Ondansetron 4 mg injection | Units: 4 | Billed: $240.00 | Patient Due: $240.00 | IN_NETWORK\n"
        ),
        "line_items": [
            {"code": "45380", "description": "Colonoscopy with biopsy", "dos": "2026-10-22", "units": 1, "billed_amount": 3800.0, "patient_responsibility": 760.0, "network_status": "IN_NETWORK"},
            {"code": "45378", "description": "Colonoscopy, diagnostic", "dos": "2026-10-22", "units": 1, "billed_amount": 2150.0, "patient_responsibility": 2150.0, "network_status": "IN_NETWORK"},
            {"code": "00840", "description": "Anesthesia lower abdomen (ancillary OON)", "dos": "2026-10-22", "units": 1, "billed_amount": 3100.0, "patient_responsibility": 2480.0, "network_status": "OUT_OF_NETWORK"},
            {"code": "85025", "description": "CBC with auto diff", "dos": "2026-10-22", "units": 1, "billed_amount": 210.0, "patient_responsibility": 60.0, "network_status": "IN_NETWORK"},
            {"code": "85027", "description": "CBC without diff", "dos": "2026-10-22", "units": 1, "billed_amount": 135.0, "patient_responsibility": 135.0, "network_status": "IN_NETWORK"},
            {"code": "96365", "description": "IV infusion, initial up to 1 hour", "dos": "2026-10-22", "units": 1, "billed_amount": 780.0, "patient_responsibility": 310.0, "network_status": "IN_NETWORK"},
            {"code": "J2405", "description": "Ondansetron HCl injection, per 1 mg", "dos": "2026-10-22", "units": 4, "billed_amount": 240.0, "patient_responsibility": 240.0, "network_status": "IN_NETWORK"},
        ],
    },
    {
        "id": "duplicate-outpatient",
        "title": "Duplicate Lab & Markup Audit",
        "subtitle": "Nonprofit clinic follow-up with duplicate metabolic panel, chest X-ray & 501(r) eligibility",
        "badge": "IRS §501(r) + Dup",
        "provider_name": "St. Jude Valley Community Hospital (Synthetic Demo)",
        "insurer_name": "Cascade Silver HMO (Synthetic Demo)",
        "is_emergency": False,
        "facility_in_network": True,
        "is_nonprofit_hospital": True,
        "household_fpl_pct": 190,
        "raw_text": (
            "SYNTHETIC DEMO BILL (ZERO REAL PHI)\n"
            "Provider: St. Jude Valley Community Hospital (Nonprofit 501c3) — IN-NETWORK\n"
            "Date: 2026-12-03\n"
            "1. 2026-12-03 | 99214 | Outpatient established visit, moderate | Units: 1 | Billed: $590.00 | Patient Due: $140.00 | IN_NETWORK\n"
            "2. 2026-12-03 | 80053 | Comprehensive metabolic panel (CMP) | Units: 1 | Billed: $420.00 | Patient Due: $180.00 | IN_NETWORK\n"
            "3. 2026-12-03 | 80048 | Basic metabolic panel (BMP) | Units: 1 | Billed: $310.00 | Patient Due: $310.00 | IN_NETWORK\n"
            "4. 2026-12-03 | 71046 | Chest X-ray, 2 views | Units: 1 | Billed: $480.00 | Patient Due: $195.00 | IN_NETWORK\n"
            "5. 2026-12-03 | 71046 | Chest X-ray, 2 views | Units: 1 | Billed: $480.00 | Patient Due: $480.00 | IN_NETWORK\n"
            "6. 2026-12-03 | 36415 | Venipuncture blood draw | Units: 1 | Billed: $140.00 | Patient Due: $95.00 | IN_NETWORK\n"
        ),
        "line_items": [
            {"code": "99214", "description": "Office/outpatient visit, moderate", "dos": "2026-12-03", "units": 1, "billed_amount": 590.0, "patient_responsibility": 140.0, "network_status": "IN_NETWORK"},
            {"code": "80053", "description": "Comprehensive metabolic panel (CMP)", "dos": "2026-12-03", "units": 1, "billed_amount": 420.0, "patient_responsibility": 180.0, "network_status": "IN_NETWORK"},
            {"code": "80048", "description": "Basic metabolic panel (BMP)", "dos": "2026-12-03", "units": 1, "billed_amount": 310.0, "patient_responsibility": 310.0, "network_status": "IN_NETWORK"},
            {"code": "71046", "description": "Chest X-ray, 2 views", "dos": "2026-12-03", "units": 1, "billed_amount": 480.0, "patient_responsibility": 195.0, "network_status": "IN_NETWORK"},
            {"code": "71046", "description": "Chest X-ray, 2 views", "dos": "2026-12-03", "units": 1, "billed_amount": 480.0, "patient_responsibility": 480.0, "network_status": "IN_NETWORK"},
            {"code": "36415", "description": "Collection of venous blood", "dos": "2026-12-03", "units": 1, "billed_amount": 140.0, "patient_responsibility": 95.0, "network_status": "IN_NETWORK"},
        ],
    },
]
