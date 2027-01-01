"""Server-side Google Gemini API integration for BillShield.

Uses ONLY current official `google-genai` (>= 3.8.0) APIs & free-tier compatible models:
  - gemini-helium         (Interactions API, structured JSON bill extraction, appeal letter, negotiation script)
  - gemini-decision-2     (Decisions API v1beta, 0 output tokens, calibrated parallel noul/choice/score audit)
  - gemini-transcribe-1   (Interactions API v1beta, speaker diarization + custom US billing vocabulary)
  - gemini-3.8-flash-tts  (Interactions API v1beta, calm spoken phone-rehearsal audio)

API key is read strictly from server environment variable GEMINI_API_KEY (never exposed to clients).
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any

from google import genai

REASONING_MODEL = os.environ.get("GEMINI_REASONING_MODEL", "gemini-helium")
DECISION_MODEL = os.environ.get("GEMINI_DECISION_MODEL", "gemini-decision-2")
TRANSCRIBE_MODEL = os.environ.get("GEMINI_TRANSCRIBE_MODEL", "gemini-transcribe-1")
TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")

BILLING_VOCAB = [
    "EOB", "CPT", "HCPCS", "ICD-10", "NCCI", "No Surprises Act", "NSA",
    "QPA", "IDR", "501(r)", "FAP", "chargemaster", "coinsurance", "deductible",
    "out-of-network", "balance billing", "modifier 59", "revenue code 0250",
    "explanation of benefits", "itemized statement", "reference number",
]

EXTRACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "provider_name": {"type": "string"},
        "insurer_name": {"type": "string"},
        "is_emergency": {"type": "boolean"},
        "facility_in_network": {"type": "boolean"},
        "is_nonprofit_hospital": {"type": "boolean"},
        "line_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "CPT, HCPCS, or revenue code"},
                    "description": {"type": "string"},
                    "dos": {"type": "string", "description": "Date of service YYYY-MM-DD if present"},
                    "units": {"type": "number"},
                    "billed_amount": {"type": "number"},
                    "patient_responsibility": {"type": "number"},
                    "network_status": {"type": "string", "enum": ["IN_NETWORK", "OUT_OF_NETWORK", "UNKNOWN"]},
                    "modifier": {"type": "string"},
                },
                "required": ["code", "description", "billed_amount", "patient_responsibility", "network_status"],
            },
        },
        "extraction_notes": {"type": "string"},
    },
    "required": ["provider_name", "insurer_name", "is_emergency", "facility_in_network", "line_items"],
}

LETTER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "subject_line": {"type": "string"},
        "letter_markdown": {"type": "string"},
        "phone_script": {"type": "string", "description": "Concise 60-90 second spoken script a patient can read word-for-word when calling billing"},
        "checklist_next_steps": {
            "type": "array",
            "items": {"type": "string"},
        },
        "deadlines_to_track": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": ["subject_line", "letter_markdown", "phone_script", "checklist_next_steps"],
}


def has_api_key() -> bool:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return False
    placeholders = {"your_gemini_api_key_here", "replace_me", "changeme"}
    return key.lower() not in placeholders and not key.lower().startswith("your_")


def _client_v1() -> genai.Client:
    if not has_api_key():
        raise RuntimeError("GEMINI_API_KEY is not configured on the server.")
    return genai.Client()


def _client_beta() -> genai.Client:
    if not has_api_key():
        raise RuntimeError("GEMINI_API_KEY is not configured on the server.")
    return genai.Client(http_options={"api_version": "v1beta"})


def extract_bill_structured(
    raw_text: str | None = None,
    file_bytes: bytes | None = None,
    mime_type: str | None = None,
    household_fpl_pct: float | None = None,
) -> dict[str, Any]:
    """Extracts structured billing lines from raw text, image, or PDF using gemini-helium."""
    client = _client_v1()
    prompt = (
        "You are an expert US medical billing auditor (administrative coding only — NEVER give medical advice). "
        "Extract every itemized billing line from the provided US medical bill or Explanation of Benefits (EOB) "
        "into the required JSON schema. Normalize CPT/HCPCS/revenue codes cleanly (e.g., 99285, J7030, 0250). "
        "Preserve exact billed_amount and patient_responsibility values. Infer is_emergency, facility_in_network, "
        "and is_nonprofit_hospital only from explicit clues in the document (default safely if absent). "
        "Note any illegible lines or missing modifiers in extraction_notes."
    )
    content: list[dict[str, Any]] = []
    if file_bytes and mime_type:
        b64 = base64.b64encode(file_bytes).decode("utf-8")
        if mime_type.startswith("image/"):
            content.append({"type": "image", "mime_type": mime_type, "data": b64})
        else:
            content.append({"type": "document", "mime_type": mime_type, "data": b64})
    if raw_text:
        content.append({"type": "text", "text": f"Bill / EOB text:\n{raw_text}"})
    content.append({"type": "text", "text": prompt})

    interaction = client.interactions.create(
        model=REASONING_MODEL,
        input=[{"type": "user_input", "content": content}],
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": EXTRACTION_SCHEMA,
        },
        store=False,
    )
    parsed = json.loads(interaction.output_text or "{}")
    if household_fpl_pct is not None:
        parsed["household_fpl_pct"] = household_fpl_pct
    return parsed


def run_calibrated_decisions(bill_data: dict[str, Any], cms_audit: dict[str, Any]) -> dict[str, Any]:
    """Runs 7 parallel calibrated billing-integrity checks via Gemini Decision 2 (0 output tokens!)."""
    client = _client_beta()
    shared_input = json.dumps(
        {
            "provider_name": bill_data.get("provider_name"),
            "insurer_name": bill_data.get("insurer_name"),
            "is_emergency": bill_data.get("is_emergency"),
            "facility_in_network": bill_data.get("facility_in_network"),
            "is_nonprofit_hospital": bill_data.get("is_nonprofit_hospital"),
            "household_fpl_pct": bill_data.get("household_fpl_pct"),
            "cms_summary": cms_audit.get("summary"),
            "ncci_alerts": cms_audit.get("ncci_alerts"),
            "line_items": bill_data.get("line_items"),
        },
        indent=2,
    )

    questions: dict[str, Any] = {
        "nsa_protection_likely": {
            "type": "noul",
            "instructions": (
                "Does this bill likely contain charges protected from balance billing under the federal "
                "No Surprises Act (emergency care or out-of-network ancillary provider at an in-network facility, "
                "excluding ground ambulance A0427)?"
            ),
        },
        "duplicate_charge_risk": {
            "type": "noul",
            "instructions": "Are there likely duplicate billed line items (same code, date of service, and amount without distinct repeat modifiers)?",
        },
        "ncci_unbundling_risk": {
            "type": "noul",
            "instructions": "Does this bill likely exhibit CMS NCCI unbundling where a component code is billed separately alongside a comprehensive code?",
        },
        "itemization_demand_needed": {
            "type": "noul",
            "instructions": "Does this bill include vague/unitemized lump-sum revenue codes or extreme markups requiring a formal itemized HCPCS/NDC statement before payment?",
        },
        "charity_care_501r_review": {
            "type": "noul",
            "instructions": "Should the patient screen for nonprofit hospital IRS Section 501(r) Financial Assistance Policy (FAP) relief?",
        },
        "audit_priority": {
            "type": "score",
            "instructions": "How urgent and high-value is it for the patient to dispute this bill before paying?",
            "criteria": [
                "Routine: minimal billing issues; likely accurate as billed.",
                "Minor review: small discrepancies or elevated markup worth calling about.",
                "Moderate dispute: unitemized codes or modest coding flags justifying an itemized audit request.",
                "High priority: clear duplicate charges, NCCI unbundling, or substantial overcharge risk.",
                "Critical federal violation: clear No Surprises Act balance-billing exposure or multi-error overcharge exceeding $1,000.",
            ],
        },
        "recommended_pathway": {
            "type": "choice",
            "instructions": "Which single primary administrative resolution pathway should this patient initiate first?",
            "criteria": {
                "nsa_dispute": "Federal No Surprises Act complaint / out-of-network in-network cost-sharing rebill.",
                "coding_appeal": "Written coding rebill appeal citing NCCI unbundling edits and duplicate charges.",
                "itemized_audit": "Formal demand for complete HCPCS/NDC itemized bill and hold on billing/collections.",
                "charity_care": "IRS Section 501(r) Financial Assistance Policy (FAP) application at a nonprofit hospital.",
                "pay_as_billed": "Pay negotiated in-network balance after verifying deductible/EOB match.",
            },
        },
    }

    res = client.decisions.create(
        model=DECISION_MODEL,
        input=shared_input,
        questions=questions,
    )

    out: dict[str, Any] = {"model": DECISION_MODEL, "answers": {}}
    for qname, ans in (res.answers or {}).items():
        if ans.type == "noul":
            out["answers"][qname] = {
                "type": "noul",
                "probability": round(float(ans.noul), 4),
                "confidence": round(float(ans.confidence), 4),
            }
        elif ans.type == "score":
            level = max(ans.probabilities, key=ans.probabilities.get) if ans.probabilities else "0"
            out["answers"][qname] = {
                "type": "score",
                "score": round(float(ans.score), 2),
                "max_score": 4,
                "top_level_label": (ans.legend or {}).get(level, ""),
                "confidence": round(float(ans.confidence), 4),
                "probabilities": {str(k): round(float(v), 4) for k, v in (ans.probabilities or {}).items()},
            }
        elif ans.type == "choice":
            out["answers"][qname] = {
                "type": "choice",
                "choice": ans.choice,
                "confidence": round(float(ans.confidence), 4),
                "probabilities": {str(k): round(float(v), 4) for k, v in (ans.probabilities or {}).items()},
            }
    return out


def generate_appeal_packet(
    bill_data: dict[str, Any],
    cms_audit: dict[str, Any],
    decisions: dict[str, Any] | None = None,
    call_notes: str | None = None,
) -> dict[str, Any]:
    """Generates a ready-to-send dispute letter, spoken phone script, and action checklist via gemini-helium."""
    client = _client_v1()
    payload = {
        "bill_metadata": {
            "provider_name": bill_data.get("provider_name"),
            "insurer_name": bill_data.get("insurer_name"),
            "is_emergency": bill_data.get("is_emergency"),
            "facility_in_network": bill_data.get("facility_in_network"),
            "is_nonprofit_hospital": bill_data.get("is_nonprofit_hospital"),
        },
        "cms_audit": cms_audit,
        "decision_model_findings": decisions,
        "insurer_call_notes": call_notes or "",
    }
    prompt = (
        "Draft a clear, polite, firm US medical billing dispute packet grounded strictly in the provided CMS "
        "audit findings (administrative billing advocacy ONLY — do not give medical or legal advice; add a brief "
        "reminder to verify locality rates and plan terms). Include:\n"
        "1. `subject_line`: crisp dispute subject line.\n"
        "2. `letter_markdown`: professional ready-to-mail letter using clean Markdown with blank lines between "
        "every heading, paragraph, bullet list, and table (no wall-of-text single-line tables!), citing EVERY "
        "high/medium flagged CPT line, exact billed amounts, NCCI PTP edits, No Surprises Act (45 CFR Part 149) "
        "protections if applicable (explicitly noting ground ambulance A0427 exclusion if present), IRS 501(r) FAP "
        "hold request if nonprofit, any call reference numbers from insurer_call_notes, and bracketed placeholders "
        "like [PATIENT NAME], [ACCOUNT #], [DATE].\n"
        "3. `phone_script`: a calm, natural 60–90 second word-for-word spoken script (plain sentences, no markdown) "
        "a patient can read aloud when calling the hospital billing department.\n"
        "4. `checklist_next_steps`: 4–6 concrete action items.\n"
        "5. `deadlines_to_track`: key federal/billing deadlines (e.g., 30-day review request, 120-day ECA pause for 501(r), 4-month NSA complaint window).\n\n"
        f"Audit JSON:\n{json.dumps(payload, indent=2)}"
    )
    interaction = client.interactions.create(
        model=REASONING_MODEL,
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": LETTER_SCHEMA,
        },
        store=False,
    )
    return json.loads(interaction.output_text or "{}")


def transcribe_billing_call(audio_bytes: bytes, mime_type: str) -> dict[str, Any]:
    """Transcribes a recorded insurer/billing call using gemini-transcribe-1 + diarization + custom vocab."""
    client = _client_beta()
    b64 = base64.b64encode(audio_bytes).decode("utf-8")
    interaction = client.interactions.create(
        model=TRANSCRIBE_MODEL,
        input=[{"type": "audio", "mime_type": mime_type, "data": b64}],
        generation_config={
            "transcription_config": {
                "mode": {
                    "type": "verbatim",
                    "timestamp_granularities": ["word"],
                    "diarization_mode": "speaker",
                },
                "custom_vocabulary": BILLING_VOCAB,
                "language_codes": ["en-US"],
            }
        },
        store=False,
    )
    transcript_text = interaction.output_text or ""

    # Pull out key reference numbers / promises / deadlines via gemini-helium
    summary_interaction = _client_v1().interactions.create(
        model=REASONING_MODEL,
        input=(
            "Extract all billing reference numbers, promised adjustments, callbacks, denial codes, "
            "and deadlines from this transcribed US medical billing call as concise bullet points. "
            "If none appear, state that clearly. Never fabricate numbers.\n\n"
            f"Transcript:\n{transcript_text}"
        ),
        store=False,
    )
    return {
        "model": TRANSCRIBE_MODEL,
        "transcript": transcript_text,
        "extracted_notes": summary_interaction.output_text or "",
    }


def synthesize_phone_script_tts(script_text: str, voice: str = "Kore") -> dict[str, str]:
    """Generates calm, clear spoken audio for the patient phone script using gemini-3.8-flash-tts."""
    client = _client_beta()
    clipped = script_text.strip()[:2800]
    interaction = client.interactions.create(
        model=TTS_MODEL,
        input=[{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": clipped,
                "annotations": [{
                    "type": "speech_metadata",
                    "style": "calm, reassuring, steady, and articulate",
                }],
            }],
        }],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": voice}]},
        store=False,
    )
    audio = interaction.output_audio
    if not audio or not audio.data:
        raise RuntimeError("TTS model did not return audio data.")
    return {
        "model": TTS_MODEL,
        "mime_type": audio.mime_type or "audio/wav",
        "audio_base64": audio.data,
    }
