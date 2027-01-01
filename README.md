# BillShield — US Medical Bill Forensic Studio & Appeal Engine

> **Built for:** *Build the future with the Gemini API: New Year Virtual Hackathon* (Google DeepMind & Cerebral Valley)
>
> **Scope Notice:** BillShield is strictly an **administrative billing-integrity & consumer-protection studio**—it does **not** give medical, clinical, or legal advice, and all built-in demo bills are 100% synthetic (zero real PHI).

---

## Why BillShield?

Medical billing errors affect millions of US households each year—duplicate lab tests, unbundled surgical codes, unitemized lump-sum revenue charges, and illegal out-of-network balance bills. Yet patients receive dense EOBs and itemized statements with almost no way to verify what federal law actually requires them to pay.

**BillShield** turns any anonymized US itemized bill or EOB into an end-to-end **4-stage forensic workflow**—combining **deterministic CMS coding arithmetic** (never hallucinated!) with **four live, free-tier-compatible Gemini API models**:

| Stage | Capability | Engine / Model |
|---|---|---|
| **1. Input** | Drop PDF/photo/text EOB, pick a synthetic demo bill, or upload an insurer call recording | **`gemini-helium`** (Interactions API, strict JSON Schema) + **`gemini-transcribe-1`** (`v1beta`, diarization + US billing vocab) |
| **2. Forensic Scan** | Exact duplicate charges, CMS NCCI PTP unbundling pairs, Medicare reference proxy markups, **No Surprises Act** balance-billing rules (including ground-ambulance `A0427` exclusion nuance!), and **IRS §501(r)** nonprofit hospital screening | **Deterministic Python CMS Engine** (`backend/cms_engine.py`) |
| **3. Calibrated Audit** | 7 independent parallel `noul` (yes/no), `score` (0–4 rubric), and `choice` (resolution pathway) judgments with calibrated probabilities & confidence in **0 output tokens** | **`gemini-decision-2`** (Decisions API `v1beta`) |
| **4. Dispute & Voice** | Ready-to-mail editable appeal letter citing every flagged CPT line, rule, and call reference number + calm 60–90s **spoken phone-rehearsal audio** | **`gemini-helium`** + **`gemini-3.8-flash-tts`** (`v1beta`, WAV audio) |

---

## How We Used the Gemini API & Google Tools (Submission Summary — ~220 words)

BillShield calls **four current Gemini API models at runtime** from a server-side FastAPI backend using the official `google-genai` SDK (`>= 3.8.0`)—no API keys ever touch the browser or repository:

1. **`gemini-helium` (Interactions API `v1`):** Performs multimodal structured JSON extraction (`response_format` with `mime_type="application/json"` and strict JSON Schema) on uploaded PDF/photo or pasted itemized US medical bills, normalizing CPT/HCPCS/revenue codes while preserving exact dollar figures. It also drafts the editable dispute letter, 60–90s spoken phone script, checklist, and federal deadline tracker grounded strictly in our deterministic CMS audit output.
2. **`gemini-decision-2` (Decisions API `v1beta`):** Evaluates seven independent billing-integrity checks in a single parallel forward pass with **zero output tokens**—five binary `noul` checks (No Surprises Act exposure, duplicate risk, NCCI unbundling, unitemized revenue codes, IRS §501(r) review), one `score` dispute-priority rubric (0–4), and one `choice` primary resolution pathway with calibrated probability distributions and confidence scores.
3. **`gemini-transcribe-1` (`v1beta`):** Transcribes recorded billing/insurer calls with speaker diarization, word timestamps, and a custom US billing vocabulary (`EOB`, `CPT`, `NCCI`, `No Surprises Act`, `QPA`, `IDR`, `501(r)`), then extracts reference numbers and verbal promises straight into the appeal letter.
4. **`gemini-3.8-flash-tts` (`v1beta`):** Synthesizes calm, reassuring spoken audio (WAV) from the patient's phone script so callers can rehearse before speaking with hospital billing.

*Disclosures:* Built newly for this hackathon with FastAPI, React, Vite, Tailwind CSS, `lucide-react`, and illustrative reference Medicare/NCCI/NSA rules (no external proprietary APIs, no Streamlit, no real PHI).

---

## Local Quickstart

```bash
# 1. Configure your server-side API key (free tier at https://aistudio.google.com/apikey)
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=... (never commit .env!)

# 2. Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt

# 3. Frontend build
cd frontend && npm install && npm run build && cd ..

# 4. Run unit tests (deterministic CMS rules + zero-secret scan)
python3 tests/test_cms_engine.py

# 5. Launch full stack on http://127.0.0.1:8000
uvicorn backend.main:app --reload --port 8000
```

## One-Command Cloud Run Deploy (Keep `GEMINI_API_KEY` Server-Side!)

```bash
gcloud run deploy billshield \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="GEMINI_REASONING_MODEL=gemini-helium,GEMINI_DECISION_MODEL=gemini-decision-2,GEMINI_TRANSCRIBE_MODEL=gemini-transcribe-1,GEMINI_TTS_MODEL=gemini-3.8-flash-tts" \
  --set-secrets="GEMINI_API_KEY=billshield-gemini-key:latest"
```

---

## 90-Second Demo Video Script
- **0:00–0:15 (Problem):** Open BillShield landing view — *"One in three US families faces surprise medical bills. Most never spot duplicate codes, unbundled edits, or illegal balance bills."*
- **0:15–0:35 (Forensic Scan):** Click **Audit Bill** on **Emergency Room Surprise Bill** → walk through flagged NSA lines (`99285`, `74177`, `93010`), the real-world **ground ambulance (`A0427`) NSA exclusion nuance**, NCCI unbundling (`82565` inside `80053`), duplicate `84484`, unitemized `0250`, and IRS §501(r) charity-care eligibility.
- **0:35–0:55 (Gemini Decision 2):** Switch to **3. Decision Checks** → highlight the 7 parallel calibrated probabilities & confidence scores computed in **0 output tokens** by `gemini-decision-2`.
- **0:55–1:20 (Action & Voice):** Click **Generate Appeal Letter & Phone Script** → show editable letter citing every CPT code, rule, and deadline → hit **Play Calm Rehearsal Audio** (`gemini-3.8-flash-tts`).
- **1:20–1:30 (Impact & Close):** Note **zero medical advice**, **zero API keys in browser**, all free-tier Gemini models, and live GitHub/Cloud Run URL.

## License
MIT (hackathon submission — retain 100% IP ownership).
