import React, { useEffect, useState, useRef } from "react";
import {
  ShieldCheck,
  FileSearch,
  AlertTriangle,
  Scale,
  Mic,
  Volume2,
  Copy,
  Check,
  Download,
  Printer,
  Upload,
  Sparkles,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Loader2,
  Info,
} from "lucide-react";

const money = (v) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(
    Number(v || 0)
  );

const pct = (v) => `${Math.round(Number(v || 0) * 100)}%`;

const SEVERITY_STYLES = {
  HIGH: "bg-red-50 text-red-700 border-red-200",
  MEDIUM: "bg-amber-50 text-amber-800 border-amber-200",
  LOW: "bg-sky-50 text-sky-700 border-sky-200",
  OK: "bg-emerald-50 text-emerald-700 border-emerald-200",
};

const DECISION_LABELS = {
  nsa_protection_likely: "No Surprises Act Violation Likely",
  duplicate_charge_risk: "Duplicate Line-Item Risk",
  ncci_unbundling_risk: "CMS NCCI Unbundling Risk",
  itemization_demand_needed: "Unitemized Rev-Code Demand Needed",
  charity_care_501r_review: "IRS §501(r) Charity-Care Review",
};

const PATHWAY_LABELS = {
  nsa_dispute: "Federal No Surprises Act Dispute",
  coding_appeal: "Written Coding Rebill Appeal",
  itemized_audit: "Demand Itemized Statement + Hold",
  charity_care: "IRS §501(r) Financial Assistance",
  pay_as_billed: "Verify EOB & Pay as Billed",
};

function renderInline(text) {
  const parts = String(text || "").split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={i} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={i}
          className="font-mono text-[11px] bg-slate-100 text-slate-800 px-1 py-0.5 rounded border border-slate-200"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

function FormattedLetter({ markdown }) {
  // Normalize standalone separators/headings WITHOUT breaking GFM table rows (`| --- |`)
  const normalized = String(markdown || "")
    .replace(/([^\|\n])[ \t]+---[ \t]+([^\|\n])/g, "$1\n\n---\n\n$2")
    .replace(/([^\|\n])[ \t]+(#{1,4}[ \t]+)/g, "$1\n\n$2");
  const lines = normalized.split(/\r?\n/);
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const raw = lines[i].trim();
    if (!raw) {
      i++;
      continue;
    }
    if (/^---+$/.test(raw)) {
      blocks.push(<hr key={`hr-${i}`} className="border-slate-200 my-4" />);
      i++;
      continue;
    }
    const hm = raw.match(/^(#{1,4})\s+(.*)$/);
    if (hm) {
      blocks.push(
        <h4
          key={`h-${i}`}
          className="font-serif text-base font-semibold text-slate-900 mt-4 mb-1.5"
        >
          {renderInline(hm[2])}
        </h4>
      );
      i++;
      continue;
    }
    if (raw.startsWith("|") && raw.includes("|", 1)) {
      const tableLines = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        tableLines.push(lines[i].trim());
        i++;
      }
      const rows = tableLines
        .filter((l) => !/^\|[\s:|-]+\|$/.test(l))
        .map((l) =>
          l
            .replace(/^\|/, "")
            .replace(/\|$/, "")
            .split("|")
            .map((c) => c.trim())
        );
      if (rows.length > 0) {
        const [head, ...body] = rows;
        blocks.push(
          <div key={`tbl-${i}`} className="overflow-x-auto my-3 rounded-lg border border-slate-200">
            <table className="w-full text-[11px] border-collapse">
              <thead className="bg-slate-100 text-slate-700">
                <tr>
                  {head.map((c, ci) => (
                    <th key={ci} className="px-2.5 py-1.5 text-left font-semibold border-b border-slate-200">
                      {renderInline(c)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {body.map((r, ri) => (
                  <tr key={ri} className="bg-white">
                    {r.map((c, ci) => (
                      <td key={ci} className="px-2.5 py-1.5 text-slate-700 align-top tabular-nums">
                        {renderInline(c)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      }
      continue;
    }
    if (/^[-*]\s+/.test(raw) || /^\d+\.\s+/.test(raw)) {
      const items = [];
      const ordered = /^\d+\.\s+/.test(raw);
      while (
        i < lines.length &&
        (ordered ? /^\d+\.\s+/.test(lines[i].trim()) : /^[-*]\s+/.test(lines[i].trim()))
      ) {
        items.push(lines[i].trim().replace(/^([-*]|\d+\.)\s+/, ""));
        i++;
      }
      const Tag = ordered ? "ol" : "ul";
      blocks.push(
        <Tag
          key={`list-${i}`}
          className={`my-2 space-y-1 pl-5 text-[13px] leading-relaxed text-slate-700 ${
            ordered ? "list-decimal" : "list-disc"
          }`}
        >
          {items.map((it, ii) => (
            <li key={ii}>{renderInline(it)}</li>
          ))}
        </Tag>
      );
      continue;
    }
    blocks.push(
      <p key={`p-${i}`} className="text-[13px] leading-relaxed text-slate-700 my-2 whitespace-pre-wrap">
        {renderInline(raw)}
      </p>
    );
    i++;
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-[#FFFEFC] px-7 py-6 shadow-inner max-h-[600px] overflow-y-auto print:max-h-none print:border-0 print:shadow-none print:px-0">
      {blocks}
    </div>
  );
}

function ProbBar({ label, probability, confidence }) {
  const barColor =
    probability >= 0.7
      ? "bg-red-600"
      : probability >= 0.4
      ? "bg-amber-500"
      : "bg-emerald-600";
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium text-slate-800">{label}</span>
        <span className="tabular-nums text-xs text-slate-500">
          <strong className="text-slate-900 font-semibold">{pct(probability)}</strong>{" "}
          · conf {pct(confidence)}
        </span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.max(2, Math.round(probability * 100))}%` }}
        />
      </div>
    </div>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [demos, setDemos] = useState([]);
  const [activeStep, setActiveStep] = useState(1);

  // Inputs
  const [selectedDemoId, setSelectedDemoId] = useState("er-surprise-nsa");
  const [rawText, setRawText] = useState("");
  const [billFile, setBillFile] = useState(null);
  const [fplPct, setFplPct] = useState(285);
  const [callAudioFile, setCallAudioFile] = useState(null);
  const [callNotes, setCallNotes] = useState("");
  const [transcriptResult, setTranscriptResult] = useState(null);

  // Outputs
  const [auditResult, setAuditResult] = useState(null);
  const [expandedRow, setExpandedRow] = useState(null);
  const [packetResult, setPacketResult] = useState(null);
  const [editableLetter, setEditableLetter] = useState("");
  const [letterTab, setLetterTab] = useState("preview");
  const [ttsAudioUrl, setTtsAudioUrl] = useState(null);
  const [copied, setCopied] = useState(false);

  // Loading & errors
  const [loadingAudit, setLoadingAudit] = useState(false);
  const [loadingCall, setLoadingCall] = useState(false);
  const [loadingLetter, setLoadingLetter] = useState(false);
  const [loadingTts, setLoadingTts] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const audioUrlRef = useRef(null);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => {});
    fetch("/api/demos")
      .then((r) => r.json())
      .then((d) => setDemos(d.demos || []))
      .catch(() => {});
    return () => {
      if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
    };
  }, []);

  async function runAudit(mode, overrideDemoId = null) {
    setErrorMsg("");
    setLoadingAudit(true);
    setPacketResult(null);
    setEditableLetter("");
    setTtsAudioUrl(null);
    try {
      const fd = new FormData();
      if (mode === "demo") {
        fd.append("demo_id", overrideDemoId || selectedDemoId);
        fd.append("household_fpl_pct", String(fplPct));
      } else if (billFile) {
        fd.append("file", billFile);
        if (rawText.trim()) fd.append("raw_text", rawText.trim());
        fd.append("household_fpl_pct", String(fplPct));
      } else if (rawText.trim()) {
        fd.append("raw_text", rawText.trim());
        fd.append("household_fpl_pct", String(fplPct));
      } else {
        throw new Error("Pick a demo bill, paste itemized text, or upload a PDF/image first.");
      }

      const resp = await fetch("/api/audit", { method: "POST", body: fd });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `Audit failed (HTTP ${resp.status})`);
      setAuditResult(data);
      const firstHigh = (data.cms_audit?.findings || []).findIndex((f) => f.severity === "HIGH");
      setExpandedRow(firstHigh >= 0 ? firstHigh : 0);
      setActiveStep(2);
    } catch (e) {
      setErrorMsg(e.message || "Unexpected error while auditing bill.");
    } finally {
      setLoadingAudit(false);
    }
  }

  async function handleTranscribeCall() {
    if (!callAudioFile) return;
    setErrorMsg("");
    setLoadingCall(true);
    try {
      const fd = new FormData();
      fd.append("file", callAudioFile);
      const resp = await fetch("/api/transcribe", { method: "POST", body: fd });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `Transcription failed (HTTP ${resp.status})`);
      setTranscriptResult(data);
      setCallNotes((prev) =>
        [prev.trim(), data.extracted_notes?.trim()].filter(Boolean).join("\n\n")
      );
    } catch (e) {
      setErrorMsg(e.message || "Could not transcribe audio.");
    } finally {
      setLoadingCall(false);
    }
  }

  async function handleDraftPacket() {
    if (!auditResult) return;
    setErrorMsg("");
    setLoadingLetter(true);
    setTtsAudioUrl(null);
    try {
      const resp = await fetch("/api/letter", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          bill_data: auditResult.bill_data,
          cms_audit: auditResult.cms_audit,
          decisions: auditResult.decisions,
          call_notes: callNotes,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `Draft failed (HTTP ${resp.status})`);
      setPacketResult(data.packet);
      setEditableLetter(data.packet?.letter_markdown || "");
      setLetterTab("preview");
      setActiveStep(4);
    } catch (e) {
      setErrorMsg(e.message || "Could not generate dispute packet.");
    } finally {
      setLoadingLetter(false);
    }
  }

  async function handleSynthesizeTts() {
    const script = packetResult?.phone_script;
    if (!script) return;
    setErrorMsg("");
    setLoadingTts(true);
    try {
      const resp = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ script_text: script, voice: "Kore" }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || `TTS failed (HTTP ${resp.status})`);
      const bin = atob(data.audio_base64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const blob = new Blob([bytes], { type: data.mime_type || "audio/wav" });
      if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
      const url = URL.createObjectURL(blob);
      audioUrlRef.current = url;
      setTtsAudioUrl(url);
    } catch (e) {
      setErrorMsg(e.message || "Could not synthesize voice script.");
    } finally {
      setLoadingTts(false);
    }
  }

  function handleCopyLetter() {
    navigator.clipboard.writeText(editableLetter);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  function handleDownloadMd() {
    const blob = new Blob([editableLetter], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "billshield-dispute-letter.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  const summary = auditResult?.cms_audit?.summary;
  const findings = auditResult?.cms_audit?.findings || [];
  const decisions = auditResult?.decisions?.answers || null;

  const steps = [
    { id: 1, label: "1. Bill & Call Input", ready: true },
    { id: 2, label: "2. Forensic Scan", ready: Boolean(auditResult) },
    { id: 3, label: "3. Decision Checks", ready: Boolean(auditResult) },
    { id: 4, label: "4. Dispute & Voice", ready: Boolean(auditResult) },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Bar */}
      <header className="no-print border-b border-slate-200 bg-white/95 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-5 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-slate-900 text-emerald-400 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-serif text-xl font-semibold tracking-tight text-slate-900">
                  BillShield
                </h1>
                <span className="text-[11px] font-medium uppercase tracking-wider px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
                  US Healthcare Billing Forensics
                </span>
              </div>
              <p className="text-xs text-slate-500">
                CMS NCCI · No Surprises Act · IRS §501(r) · Powered by Gemini API
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            {health?.gemini_configured ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                Gemini Live
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-200 font-medium">
                <span className="w-2 h-2 rounded-full bg-amber-500" />
                CMS Rules Mode (Add GEMINI_API_KEY)
              </span>
            )}
          </div>
        </div>

        {/* Workflow Stepper */}
        <div className="max-w-6xl mx-auto px-5 border-t border-slate-100 flex items-center gap-1 overflow-x-auto">
          {steps.map((s) => (
            <button
              key={s.id}
              disabled={!s.ready}
              onClick={() => setActiveStep(s.id)}
              className={`px-4 py-2.5 text-xs font-medium border-b-2 transition-colors whitespace-nowrap ${
                activeStep === s.id
                  ? "border-slate-900 text-slate-900"
                  : s.ready
                  ? "border-transparent text-slate-500 hover:text-slate-800"
                  : "border-transparent text-slate-300 cursor-not-allowed"
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-5 py-8 space-y-6">
        {/* Global Error Banner */}
        {errorMsg && (
          <div className="no-print rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Scope Notice */}
        <div className="no-print flex items-start gap-2 text-xs text-slate-500 bg-white border border-slate-200 rounded-lg px-3.5 py-2">
          <Info className="w-3.5 h-3.5 mt-0.5 shrink-0 text-slate-400" />
          <span>
            <strong>Administrative Billing Scope Only:</strong> BillShield audits CPT/HCPCS coding edits, duplicate charges, federal No Surprises Act protections, and IRS §501(r) hospital policies. It does <strong>not</strong> provide medical, clinical, or legal advice. All built-in demo bills are 100% synthetic (zero real PHI).
          </span>
        </div>

        {/* STEP 1: INPUT */}
        {activeStep === 1 && (
          <div className="space-y-6">
            <div className="max-w-2xl">
              <h2 className="font-serif text-3xl font-medium tracking-tight text-slate-900">
                Inspect any US medical bill before you pay it.
              </h2>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                Drop in an anonymized itemized bill or EOB—or run one of three realistic synthetic hospital scenarios below. BillShield runs deterministic CMS coding arithmetic alongside calibrated{" "}
                <code className="font-mono text-xs bg-slate-200/70 px-1 py-0.5 rounded">
                  gemini-decision-2
                </code>{" "}
                audit checks, drafts your appeal letter, and synthesizes a calm phone script to rehearse before calling billing.
              </p>
            </div>

            {/* Demo Cards */}
            <div className="grid md:grid-cols-3 gap-4">
              {demos.map((d) => (
                <div
                  key={d.id}
                  onClick={() => {
                    setSelectedDemoId(d.id);
                    setFplPct(d.household_fpl_pct || 285);
                  }}
                  className={`cursor-pointer rounded-xl border bg-white p-5 transition-all flex flex-col justify-between ${
                    selectedDemoId === d.id
                      ? "border-slate-900 ring-1 ring-slate-900 shadow-sm"
                      : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-3">
                      <span className="text-[11px] font-semibold uppercase tracking-wide px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                        {d.badge}
                      </span>
                      <span className="text-xs font-mono text-slate-400">
                        {d.line_count} lines
                      </span>
                    </div>
                    <h3 className="font-semibold text-slate-900">{d.title}</h3>
                    <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                      {d.subtitle}
                    </p>
                  </div>
                  <div className="mt-4 pt-3 border-t border-slate-100 flex items-end justify-between">
                    <div>
                      <div className="text-[11px] text-slate-400">Patient Due</div>
                      <div className="tabular-nums font-semibold text-slate-900">
                        {money(d.preview_patient_due_usd)}
                      </div>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedDemoId(d.id);
                        setFplPct(d.household_fpl_pct || 285);
                        runAudit("demo", d.id);
                      }}
                      disabled={loadingAudit}
                      className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      {loadingAudit && selectedDemoId === d.id ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <FileSearch className="w-3.5 h-3.5" />
                      )}
                      Audit Bill
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Custom Upload + Optional Audio */}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-slate-900 text-sm">
                    Or audit your own anonymized bill / EOB
                  </h3>
                  <span className="text-[11px] text-slate-400 font-mono">
                    gemini-helium
                  </span>
                </div>
                <textarea
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  rows={5}
                  placeholder="Paste itemized billing lines (date, CPT/HCPCS code, description, billed amount, patient due, in/out-of-network)..."
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-900/10"
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 cursor-pointer">
                    <Upload className="w-3.5 h-3.5" />
                    {billFile ? billFile.name : "Upload PDF / Photo"}
                    <input
                      type="file"
                      accept=".pdf,image/*"
                      className="hidden"
                      onChange={(e) => setBillFile(e.target.files?.[0] || null)}
                    />
                  </label>
                  <button
                    onClick={() => runAudit("custom")}
                    disabled={loadingAudit || (!rawText.trim() && !billFile)}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-2 rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-40"
                  >
                    {loadingAudit ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Sparkles className="w-3.5 h-3.5" />
                    )}
                    Extract &amp; Audit
                  </button>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-slate-900 text-sm">
                    Optional context: Household FPL &amp; Insurer Call
                  </h3>
                  <span className="text-[11px] text-slate-400 font-mono">
                    gemini-transcribe-1
                  </span>
                </div>
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-600">
                      Household % Federal Poverty Level (for IRS §501(r) check)
                    </span>
                    <span className="tabular-nums font-semibold text-slate-900">
                      {fplPct}% FPL
                    </span>
                  </div>
                  <input
                    type="range"
                    min="100"
                    max="600"
                    step="5"
                    value={fplPct}
                    onChange={(e) => setFplPct(Number(e.target.value))}
                    className="w-full accent-slate-900"
                  />
                </div>
                <div className="flex items-center gap-3 pt-1">
                  <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 cursor-pointer">
                    <Mic className="w-3.5 h-3.5" />
                    {callAudioFile ? callAudioFile.name : "Upload Billing Call Audio"}
                    <input
                      type="file"
                      accept="audio/*"
                      className="hidden"
                      onChange={(e) => setCallAudioFile(e.target.files?.[0] || null)}
                    />
                  </label>
                  <button
                    onClick={handleTranscribeCall}
                    disabled={loadingCall || !callAudioFile}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-40"
                  >
                    {loadingCall && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                    Transcribe Call
                  </button>
                </div>
                <textarea
                  value={callNotes}
                  onChange={(e) => setCallNotes(e.target.value)}
                  rows={2}
                  placeholder="Optional reference numbers, verbal promises, or denial notes to cite in your appeal letter..."
                  className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800 focus:outline-none"
                />
                {transcriptResult && (
                  <div className="text-[11px] text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
                    Transcribed via <code>{transcriptResult.model}</code> &amp; extracted notes appended above.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* STEP 2: FORENSIC LINE-ITEM SCAN */}
        {activeStep === 2 && auditResult && (
          <div className="space-y-6">
            {/* Hero Savings Strip */}
            <div className="rounded-2xl bg-slate-900 text-white p-6 grid md:grid-cols-4 gap-6 items-center">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-emerald-300 font-semibold">
                  Est. Disputable Savings
                </div>
                <div className="mt-1 tabular-nums text-3xl font-semibold text-white">
                  {money(summary.estimated_disputable_savings_usd)}
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  of {money(summary.total_patient_responsibility_usd)} patient due
                </div>
              </div>
              <div>
                <div className="text-[11px] uppercase tracking-wider text-slate-400">
                  Total Billed vs. Medicare Ref
                </div>
                <div className="mt-1 tabular-nums text-xl font-medium">
                  {money(summary.total_billed_usd)}
                </div>
                <div className="text-xs text-slate-400 mt-1 tabular-nums">
                  CMS proxy baseline: {money(summary.total_medicare_reference_usd)}
                </div>
              </div>
              <div>
                <div className="text-[11px] uppercase tracking-wider text-slate-400">
                  Violations Flagged
                </div>
                <div className="mt-1 flex flex-wrap gap-1.5 text-xs">
                  {summary.nsa_violation_lines > 0 && (
                    <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-200">
                      {summary.nsa_violation_lines} NSA
                    </span>
                  )}
                  {summary.unbundled_lines > 0 && (
                    <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-200">
                      {summary.unbundled_lines} NCCI
                    </span>
                  )}
                  {summary.duplicate_lines > 0 && (
                    <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-200">
                      {summary.duplicate_lines} Dup
                    </span>
                  )}
                  {summary.vague_revcode_lines > 0 && (
                    <span className="px-2 py-0.5 rounded bg-sky-500/20 text-sky-200">
                      {summary.vague_revcode_lines} Unitemized
                    </span>
                  )}
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  Risk index: {summary.deterministic_risk_score}/100
                </div>
              </div>
              <div className="flex md:justify-end gap-2">
                <button
                  onClick={() => setActiveStep(3)}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold text-xs hover:bg-emerald-400"
                >
                  View Decision Checks
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {summary.charity_care_note && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
                <strong className="font-semibold">IRS §501(r) Nonprofit Hospital Notice: </strong>
                {summary.charity_care_note}
              </div>
            )}

            {/* Line-by-Line Forensic Table */}
            <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
              <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-slate-900 text-sm">
                    Line-by-Line Forensic Audit — {auditResult.bill_data?.provider_name}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Click any row to inspect exact CMS NCCI, No Surprises Act, or markup evidence.
                  </p>
                </div>
                <span className="text-[11px] font-mono text-slate-400">
                  {auditResult.runtime?.extraction_mode}
                </span>
              </div>
              <div className="divide-y divide-slate-100">
                {findings.map((f, idx) => {
                  const isOpen = expandedRow === idx;
                  return (
                    <div key={`${f.code}-${idx}`}>
                      <button
                        onClick={() => setExpandedRow(isOpen ? null : idx)}
                        className="w-full px-5 py-3.5 text-left hover:bg-slate-50/80 grid grid-cols-12 items-center gap-3 text-sm transition-colors"
                      >
                        <div className="col-span-2 font-mono text-xs text-slate-700">
                          <span className="font-semibold text-slate-900">{f.code}</span>
                          <div className="text-[10px] text-slate-400">{f.network_status.replaceAll("_", " ")}</div>
                        </div>
                        <div className="col-span-4 text-slate-800 text-xs font-medium truncate">
                          {f.description}
                        </div>
                        <div className="col-span-2 text-right tabular-nums text-xs">
                          <div className="text-slate-900 font-medium">{money(f.billed_amount)}</div>
                          <div className="text-[10px] text-slate-400">
                            {f.markup_vs_medicare ? `${f.markup_vs_medicare.toFixed(1)}× CMS ref` : "—"}
                          </div>
                        </div>
                        <div className="col-span-2 text-right tabular-nums text-xs">
                          <div className="font-semibold text-emerald-700">
                            {f.estimated_disputable_usd > 0 ? `-${money(f.estimated_disputable_usd)}` : "$0.00"}
                          </div>
                          <div className="text-[10px] text-slate-400">disputable</div>
                        </div>
                        <div className="col-span-2 flex items-center justify-end gap-2">
                          <span
                            className={`text-[10px] font-semibold uppercase px-2 py-0.5 rounded border ${
                              SEVERITY_STYLES[f.severity] || SEVERITY_STYLES.OK
                            }`}
                          >
                            {f.severity}
                          </span>
                          {isOpen ? (
                            <ChevronUp className="w-4 h-4 text-slate-400" />
                          ) : (
                            <ChevronDown className="w-4 h-4 text-slate-400" />
                          )}
                        </div>
                      </button>
                      {isOpen && (
                        <div className="px-5 pb-4 pt-1 bg-slate-50/70 text-xs text-slate-700 space-y-2 border-t border-slate-100">
                          <div className="flex flex-wrap gap-6 text-[11px] text-slate-500">
                            <span>Date of Service: <strong className="text-slate-800">{f.dos}</strong></span>
                            <span>Units: <strong className="text-slate-800">{f.units}</strong></span>
                            <span>Patient Due: <strong className="text-slate-800 tabular-nums">{money(f.patient_responsibility)}</strong></span>
                            <span>Medicare Ref Proxy: <strong className="text-slate-800 tabular-nums">{f.medicare_ref_total ? money(f.medicare_ref_total) : "N/A"}</strong></span>
                          </div>
                          {f.flags?.length > 0 ? (
                            <ul className="space-y-1.5 pt-1">
                              {f.flags.map((fl, i) => (
                                <li
                                  key={i}
                                  className="rounded-md bg-white border border-slate-200 px-3 py-2 text-xs text-slate-800"
                                >
                                  {fl}
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p className="text-emerald-700">No rule violations triggered on this line.</p>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* STEP 3: CALIBRATED GEMINI DECISION 2 CHECKS */}
        {activeStep === 3 && auditResult && (
          <div className="space-y-6">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="font-serif text-2xl font-medium text-slate-900">
                  Calibrated Audit Checks (<code className="font-mono text-lg">gemini-decision-2</code>)
                </h2>
                <p className="text-sm text-slate-600">
                  Seven independent yes/no, rubric score, and routing decisions evaluated in one parallel pass with <strong>0 output tokens</strong>.
                </p>
              </div>
              <button
                onClick={handleDraftPacket}
                disabled={loadingLetter}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 disabled:opacity-50"
              >
                {loadingLetter ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Scale className="w-3.5 h-3.5" />
                )}
                Generate Appeal Letter &amp; Phone Script
              </button>
            </div>

            {decisions ? (
              <div className="grid md:grid-cols-2 gap-5">
                <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Binary Compliance &amp; Error Checks (noul)
                  </h3>
                  {Object.entries(DECISION_LABELS).map(([key, label]) =>
                    decisions[key] ? (
                      <ProbBar
                        key={key}
                        label={label}
                        probability={decisions[key].probability}
                        confidence={decisions[key].confidence}
                      />
                    ) : null
                  )}
                </div>

                <div className="space-y-5">
                  {decisions.audit_priority && (
                    <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-2">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-slate-900">
                          Dispute Priority Rubric (score 0–4)
                        </h3>
                        <span className="text-xs text-slate-500 tabular-nums">
                          confidence {pct(decisions.audit_priority.confidence)}
                        </span>
                      </div>
                      <div className="text-3xl font-semibold tabular-nums text-slate-900">
                        {decisions.audit_priority.score}
                        <span className="text-base text-slate-400 font-normal"> / 4.0</span>
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed">
                        {decisions.audit_priority.top_level_label}
                      </p>
                    </div>
                  )}

                  {decisions.recommended_pathway && (
                    <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-3">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-slate-900">
                          Primary Resolution Pathway (choice)
                        </h3>
                        <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded">
                          {PATHWAY_LABELS[decisions.recommended_pathway.choice] || decisions.recommended_pathway.choice}
                        </span>
                      </div>
                      <div className="space-y-2">
                        {Object.entries(decisions.recommended_pathway.probabilities || {})
                          .sort((a, b) => b[1] - a[1])
                          .map(([k, v]) => (
                            <div key={k} className="space-y-1">
                              <div className="flex justify-between text-xs">
                                <span className="text-slate-700">{PATHWAY_LABELS[k] || k}</span>
                                <span className="tabular-nums font-medium text-slate-900">{pct(v)}</span>
                              </div>
                              <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                                <div
                                  className="h-full bg-slate-800 rounded-full"
                                  style={{ width: `${Math.max(1, Math.round(v * 100))}%` }}
                                />
                              </div>
                            </div>
                          ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900 space-y-2">
                <h3 className="font-semibold">
                  Live Gemini Decision 2 checks are paused ({auditResult.runtime?.decisions_status})
                </h3>
                <p className="text-xs leading-relaxed">
                  Set <code className="font-mono bg-amber-100 px-1 rounded">GEMINI_API_KEY</code> in the server environment (free tier at Google AI Studio) to execute live calibrated probabilities, multimodal PDF/photo extraction, dispute-letter drafting, call transcription, and voice rehearsal audio. Deterministic CMS rules are already active on Step 2!
                </p>
              </div>
            )}
          </div>
        )}

        {/* STEP 4: EDITABLE APPEAL LETTER + VOICE REHEARSAL */}
        {activeStep === 4 && auditResult && (
          <div className="space-y-6">
            {!packetResult ? (
              <div className="rounded-xl border border-slate-200 bg-white p-10 text-center space-y-4">
                <Scale className="w-8 h-8 text-slate-400 mx-auto" />
                <div>
                  <h3 className="font-serif text-xl text-slate-900">
                    Ready to build your dispute packet
                  </h3>
                  <p className="text-sm text-slate-500 mt-1 max-w-lg mx-auto">
                    Synthesize all flagged CPT codes, NCCI edits, No Surprises Act citations, call notes, and deadlines into a ready-to-mail letter plus a calm 60–90s phone script.
                  </p>
                </div>
                <button
                  onClick={handleDraftPacket}
                  disabled={loadingLetter}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-slate-900 text-white text-sm font-semibold hover:bg-slate-800 disabled:opacity-50"
                >
                  {loadingLetter ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Sparkles className="w-4 h-4" />
                  )}
                  Generate with Gemini
                </button>
              </div>
            ) : (
              <div className="grid lg:grid-cols-3 gap-6">
                {/* Editable Letter */}
                <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                    <div>
                      <div className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                        Editable Dispute Letter
                      </div>
                      <h3 className="font-semibold text-slate-900 text-sm">
                        {packetResult.subject_line}
                      </h3>
                    </div>
                    <div className="no-print flex items-center gap-2">
                      <div className="inline-flex rounded-md border border-slate-200 p-0.5 bg-slate-50 text-xs">
                        <button
                          onClick={() => setLetterTab("preview")}
                          className={`px-2.5 py-1 rounded font-medium ${
                            letterTab === "preview"
                              ? "bg-white text-slate-900 shadow-sm"
                              : "text-slate-500 hover:text-slate-800"
                          }`}
                        >
                          Preview
                        </button>
                        <button
                          onClick={() => setLetterTab("edit")}
                          className={`px-2.5 py-1 rounded font-medium ${
                            letterTab === "edit"
                              ? "bg-white text-slate-900 shadow-sm"
                              : "text-slate-500 hover:text-slate-800"
                          }`}
                        >
                          Edit
                        </button>
                      </div>
                      <button
                        onClick={handleCopyLetter}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                        {copied ? "Copied" : "Copy"}
                      </button>
                      <button
                        onClick={handleDownloadMd}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Download className="w-3.5 h-3.5" />
                        .md
                      </button>
                      <button
                        onClick={() => window.print()}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Printer className="w-3.5 h-3.5" />
                        Print
                      </button>
                    </div>
                  </div>
                  {letterTab === "preview" ? (
                    <FormattedLetter markdown={editableLetter} />
                  ) : (
                    <textarea
                      value={editableLetter}
                      onChange={(e) => setEditableLetter(e.target.value)}
                      rows={22}
                      className="w-full rounded-lg border border-slate-200 bg-slate-50/50 p-4 text-xs leading-relaxed font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-900/10"
                    />
                  )}
                </div>

                {/* Right Column: Spoken Rehearsal + Checklist */}
                <div className="space-y-5 no-print">
                  <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <h4 className="font-semibold text-sm text-slate-900">
                        Phone Rehearsal Script
                      </h4>
                      <span className="text-[10px] font-mono text-slate-400">
                        gemini-3.8-flash-tts
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 leading-relaxed bg-slate-50 border border-slate-100 rounded-lg p-3">
                      {packetResult.phone_script}
                    </p>
                    <button
                      onClick={handleSynthesizeTts}
                      disabled={loadingTts}
                      className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 disabled:opacity-50"
                    >
                      {loadingTts ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Volume2 className="w-3.5 h-3.5" />
                      )}
                      {loadingTts ? "Generating Voice..." : "Play Calm Rehearsal Audio"}
                    </button>
                    {ttsAudioUrl && (
                      <audio controls src={ttsAudioUrl} className="w-full h-9 mt-2" />
                    )}
                  </div>

                  {packetResult.checklist_next_steps?.length > 0 && (
                    <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2.5">
                      <h4 className="font-semibold text-sm text-slate-900">
                        Next Steps Checklist
                      </h4>
                      <ul className="space-y-2 text-xs text-slate-700">
                        {packetResult.checklist_next_steps.map((step, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="mt-0.5 w-4 h-4 rounded-full bg-slate-900 text-white text-[10px] flex items-center justify-center shrink-0">
                              {i + 1}
                            </span>
                            <span>{step}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {packetResult.deadlines_to_track?.length > 0 && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 space-y-2">
                      <h4 className="font-semibold text-sm text-amber-900">
                        Key Deadlines
                      </h4>
                      <ul className="space-y-1.5 text-xs text-amber-800 list-disc list-inside">
                        {packetResult.deadlines_to_track.map((dl, i) => (
                          <li key={i}>{dl}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      <footer className="no-print border-t border-slate-200 bg-white py-4 mt-8">
        <div className="max-w-6xl mx-auto px-5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
          <span>BillShield · Build the future with the Gemini API (New Year Virtual Hackathon)</span>
          <span>Administrative billing analysis only · Not medical or legal advice</span>
        </div>
      </footer>
    </div>
  );
}
