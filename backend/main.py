"""FastAPI server for BillShield — US Medical Bill Forensic Studio & Appeal Engine.

Serves both the JSON API (/api/*) and the built React + Vite frontend (frontend/dist/)
from a single container for frictionless Cloud Run / Render / Railway deployment.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .cms_engine import run_cms_audit
from .demo_bills import DEMO_BILLS
from . import gemini_service

load_dotenv()

app = FastAPI(
    title="BillShield API",
    description="Administrative US medical bill forensic scanner & appeal packet generator powered by Gemini API.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuditJsonRequest(BaseModel):
    demo_id: str | None = None
    raw_text: str | None = None
    household_fpl_pct: float | None = None
    call_notes: str | None = None


class LetterRequest(BaseModel):
    bill_data: dict[str, Any]
    cms_audit: dict[str, Any]
    decisions: dict[str, Any] | None = None
    call_notes: str | None = None


class TtsRequest(BaseModel):
    script_text: str
    voice: str = "Kore"


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "gemini_configured": gemini_service.has_api_key(),
        "models": {
            "reasoning": gemini_service.REASONING_MODEL,
            "decisions": gemini_service.DECISION_MODEL,
            "transcribe": gemini_service.TRANSCRIBE_MODEL,
            "tts": gemini_service.TTS_MODEL,
        },
        "scope_notice": "Administrative billing integrity only — zero clinical or medical advice.",
    }


@app.get("/api/demos")
def list_demos() -> dict[str, Any]:
    return {
        "demos": [
            {
                "id": d["id"],
                "title": d["title"],
                "subtitle": d["subtitle"],
                "badge": d["badge"],
                "provider_name": d["provider_name"],
                "insurer_name": d["insurer_name"],
                "is_emergency": d["is_emergency"],
                "facility_in_network": d["facility_in_network"],
                "is_nonprofit_hospital": d["is_nonprofit_hospital"],
                "household_fpl_pct": d["household_fpl_pct"],
                "raw_text": d["raw_text"],
                "line_count": len(d["line_items"]),
                "preview_billed_usd": round(sum(x["billed_amount"] for x in d["line_items"]), 2),
                "preview_patient_due_usd": round(sum(x["patient_responsibility"] for x in d["line_items"]), 2),
            }
            for d in DEMO_BILLS
        ]
    }


@app.post("/api/audit")
async def audit_bill(
    demo_id: str | None = Form(default=None),
    raw_text: str | None = Form(default=None),
    household_fpl_pct: float | None = Form(default=None),
    file: UploadFile | None = File(default=None),
) -> JSONResponse:
    """Runs Stage 1 (Extraction) -> Stage 2 (Deterministic CMS Rules) -> Stage 3 (Gemini Decision 2)."""
    bill_data: dict[str, Any] | None = None
    extraction_mode = "deterministic_demo_fixture"

    if demo_id:
        match = next((d for d in DEMO_BILLS if d["id"] == demo_id), None)
        if not match:
            raise HTTPException(status_code=404, detail=f"Unknown demo_id: {demo_id}")
        bill_data = dict(match)
        if household_fpl_pct is not None:
            bill_data["household_fpl_pct"] = household_fpl_pct
    elif file is not None:
        if not gemini_service.has_api_key():
            raise HTTPException(
                status_code=503,
                detail="GEMINI_API_KEY is required on the server to parse uploaded PDF/image bills.",
            )
        content = await file.read()
        if len(content) > 15 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 15 MB limit.")
        bill_data = gemini_service.extract_bill_structured(
            raw_text=raw_text,
            file_bytes=content,
            mime_type=file.content_type or "application/pdf",
            household_fpl_pct=household_fpl_pct,
        )
        extraction_mode = f"live_gemini:{gemini_service.REASONING_MODEL}"
    elif raw_text and raw_text.strip():
        if not gemini_service.has_api_key():
            raise HTTPException(
                status_code=503,
                detail="GEMINI_API_KEY is required on the server to parse custom bill text.",
            )
        bill_data = gemini_service.extract_bill_structured(
            raw_text=raw_text.strip(),
            household_fpl_pct=household_fpl_pct,
        )
        extraction_mode = f"live_gemini:{gemini_service.REASONING_MODEL}"
    else:
        raise HTTPException(status_code=400, detail="Provide demo_id, raw_text, or a bill file.")

    # Stage 2: Deterministic CMS NCCI / Duplicate / NSA / 501(r) engine (always exact arithmetic!)
    cms_audit = run_cms_audit(bill_data)

    # Stage 3: Live calibrated Gemini Decision 2 audit checks (requires GEMINI_API_KEY)
    decisions: dict[str, Any] | None = None
    decisions_status = "skipped_no_api_key"
    if gemini_service.has_api_key():
        try:
            decisions = gemini_service.run_calibrated_decisions(bill_data, cms_audit)
            decisions_status = "live_gemini"
        except Exception as exc:
            decisions_status = f"error: {type(exc).__name__}"

    return JSONResponse(
        {
            "bill_data": {
                k: v for k, v in bill_data.items() if k != "raw_text"
            },
            "cms_audit": cms_audit,
            "decisions": decisions,
            "runtime": {
                "extraction_mode": extraction_mode,
                "decisions_status": decisions_status,
                "gemini_configured": gemini_service.has_api_key(),
            },
        }
    )


@app.post("/api/transcribe")
async def transcribe_call(file: UploadFile = File(...)) -> JSONResponse:
    if not gemini_service.has_api_key():
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is required on the server for Gemini Transcribe 1.",
        )
    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio file exceeds 25 MB limit.")
    mime = file.content_type or "audio/mp3"
    result = gemini_service.transcribe_billing_call(content, mime)
    return JSONResponse(result)


@app.post("/api/letter")
def draft_letter(req: LetterRequest) -> JSONResponse:
    if not gemini_service.has_api_key():
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is required on the server to generate dispute packets.",
        )
    packet = gemini_service.generate_appeal_packet(
        bill_data=req.bill_data,
        cms_audit=req.cms_audit,
        decisions=req.decisions,
        call_notes=req.call_notes,
    )
    return JSONResponse({"model": gemini_service.REASONING_MODEL, "packet": packet})


@app.post("/api/tts")
def tts_script(req: TtsRequest) -> JSONResponse:
    if not gemini_service.has_api_key():
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is required on the server for Gemini 3.8 Flash TTS.",
        )
    if not req.script_text.strip():
        raise HTTPException(status_code=400, detail="script_text cannot be empty.")
    audio = gemini_service.synthesize_phone_script_tts(req.script_text, voice=req.voice)
    return JSONResponse(audio)


# Serve built React frontend in production / single-container deployments
DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST_DIR.is_dir():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        candidate = DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(DIST_DIR / "index.html"))
