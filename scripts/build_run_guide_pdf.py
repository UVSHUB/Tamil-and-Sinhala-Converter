"""Build SinTam Run Guide + Remaining Improvements PDF."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "SinTam_Run_and_Improvements.pdf"
INK = colors.HexColor("#0c1f2e")
MUTED = colors.HexColor("#5a6f7c")
TEAL = colors.HexColor("#0d8a74")
AMBER = colors.HexColor("#b45309")
LINE = colors.HexColor("#c5d4db")
PANEL = colors.HexColor("#eef5f7")
WARN = colors.HexColor("#fff7ed")


def styles():
    base = getSampleStyleSheet()
    return {
        "cover": ParagraphStyle(
            "cover", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=28, leading=34, textColor=INK, alignment=TA_CENTER, spaceAfter=10,
        ),
        "sub": ParagraphStyle(
            "sub", parent=base["Normal"], fontName="Helvetica",
            fontSize=12, leading=16, textColor=MUTED, alignment=TA_CENTER, spaceAfter=6,
        ),
        "meta": ParagraphStyle(
            "meta", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13, textColor=MUTED, alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=15, leading=19, textColor=INK, spaceBefore=12, spaceAfter=7,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=11.5, leading=14, textColor=TEAL, spaceBefore=9, spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=12.5, textColor=INK,
        ),
        "code": ParagraphStyle(
            "code", fontName="Courier", fontSize=7.8, leading=10,
            textColor=INK, backColor=PANEL, leftIndent=2, rightIndent=2,
            spaceBefore=3, spaceAfter=7,
        ),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white),
        "td": ParagraphStyle("td", fontName="Helvetica", fontSize=8.5, leading=11, textColor=INK),
        "note": ParagraphStyle(
            "note", parent=base["Normal"], fontName="Helvetica-Oblique",
            fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=6,
        ),
    }


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, A4[1] - 12 * mm, A4[0] - 16 * mm, A4[1] - 12 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(16 * mm, A4[1] - 10 * mm, "SinTam — How to Run & Remaining Improvements")
    canvas.line(16 * mm, 11 * mm, A4[0] - 16 * mm, 11 * mm)
    canvas.drawCentredString(A4[0] / 2, 7 * mm, f"Page {doc.page}")
    canvas.restoreState()


def table(data, widths, sty, header_color=TEAL):
    rows = [
        [Paragraph(str(c), sty["th"] if i == 0 else sty["td"]) for c in row]
        for i, row in enumerate(data)
    ]
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("BACKGROUND", (0, 1), (-1, -1), PANEL),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def bullets(items, sty):
    return ListFlowable(
        [ListItem(Paragraph(i, sty["bullet"]), leftIndent=10, bulletColor=TEAL) for i in items],
        bulletType="bullet", start="•", leftIndent=8, spaceBefore=1, spaceAfter=6,
    )


def code(text, sty):
    return Preformatted(text.strip("\n"), sty["code"])


def build():
    sty = styles()
    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=18 * mm, bottomMargin=16 * mm,
        title="SinTam — How to Run & Remaining Improvements",
        author="SinTam Call Engine",
    )
    story = []
    W = A4[0] - 32 * mm

    # Cover
    story.append(Spacer(1, 42 * mm))
    story.append(Paragraph("SinTam", sty["cover"]))
    story.append(Paragraph("How to Run This Project", sty["sub"]))
    story.append(Paragraph("&amp; Remaining Improvements", sty["sub"]))
    story.append(Spacer(1, 14 * mm))
    story.append(Paragraph(
        "Call translation engine · Sinhala ↔ Tamil · WebSocket + Gemini Live",
        sty["meta"],
    ))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph("Version 1.0 · November 2026", sty["meta"]))
    story.append(PageBreak())

    # Part 1
    story.append(Paragraph("1. What this project is", sty["h1"]))
    story.append(Paragraph(
        "SinTam is a <b>call translation engine</b>. It does not own SIP/PBX. "
        "A PBX adapter (or the short Python client) opens one WebSocket per call; "
        "the engine opens two Gemini Live sessions and streams bidirectional "
        "Sinhala ↔ Tamil speech translation.",
        sty["body"],
    ))
    story.append(table([
        ["Piece", "Path", "Role"],
        ["Engine (lib)", "call_engine/app.py", "Backend — importable FastAPI app"],
        ["Short client", "call_engine/minimal_client.py", "≤40-line connector for PBX / sir"],
        ["Demo client", "call_engine/live_client.py", "Mic + auto detect + record"],
        ["Browser UI", "call_engine/static/index.html", "Optional frontend tire"],
        ["Launcher", "run.bat / sintam.py", "Menus or .exe entry"],
    ], [32 * mm, 55 * mm, W - 87 * mm], sty))

    story.append(Paragraph("2. Prerequisites", sty["h1"]))
    story.append(bullets([
        "Windows / macOS / Linux with <b>Python 3.11+</b>",
        "Google Gemini API key with access to a Live translate model",
        "Headphones for demos (avoid mic echo)",
        "For PBX: ability to open WebSocket and stream PCM",
    ], sty))

    story.append(Paragraph("3. First-time setup", sty["h1"]))
    story.append(code("""
cd Tamil-and-Sinhala-Converter
python -m venv .venv
.\\.venv\\Scripts\\activate          # Windows
python -m pip install -e ".[demo]"
# or:  python -m pip install -r requirements.txt

copy .env.example .env
# Edit .env:
#   GEMINI_API_KEY=...
#   CALL_ENGINE_TOKEN=choose-a-long-shared-secret
#   SIMULTANEOUS_MODEL=gemini-3.5-live-translate-preview
""", sty))
    story.append(Paragraph(
        "Never commit <font face='Courier'>.env</font>. The Gemini key stays on the engine host only; "
        "the PBX receives only <font face='Courier'>CALL_ENGINE_TOKEN</font>.",
        sty["note"],
    ))

    story.append(Paragraph("4. How to run (recommended)", sty["h1"]))
    story.append(Paragraph(
        "One command starts the engine and asks: Terminal or Frontend → language → record Yes/No.",
        sty["body"],
    ))
    story.append(code("""
.\\run.bat
# or
python -m call_engine.run_all

# Skip menus:
python -m call_engine.run_all sinhala
python -m call_engine.run_all sinhala --ui
python -m call_engine.run_all sinhala --record
python -m call_engine.run_all auto
""", sty))
    story.append(bullets([
        "<b>Terminal</b> — mic in, translation in headphones + text in console",
        "<b>Frontend</b> — browser UI at http://127.0.0.1:8000/",
        "<b>Record Yes</b> — terminal saves under recordings/; browser downloads WAV on Stop",
        "Manual Sinhala/Tamil is more accurate than Auto detect",
    ], sty))

    story.append(Paragraph("5. Other ways to run", sty["h1"]))
    story.append(Paragraph("Engine only", sty["h2"]))
    story.append(code("""
python -m uvicorn call_engine:app --host 127.0.0.1 --port 8000 --ws-max-size 6401
# always use --ws-max-size 6401 so ~200 ms frames are accepted
""", sty))
    story.append(Paragraph("As a Python library", sty["h2"]))
    story.append(code("""
from call_engine import create_app, serve

app = create_app(
    gemini_api_key="YOUR_KEY",
    call_engine_token="SHARED_SECRET",
)
# uvicorn.run(app, host="0.0.0.0", port=8000, ws_max_size=6401)

serve(host="0.0.0.0", port=8000,
      gemini_api_key="YOUR_KEY", call_engine_token="SHARED_SECRET")
""", sty))
    story.append(Paragraph("Short client for sir / PBX (≤40 lines)", sty["h2"]))
    story.append(code("""
# Engine must already be running
python -m call_engine.minimal_client sinhala
python -m call_engine.minimal_client tamil
""", sty))
    story.append(Paragraph("Smoke test with sample audio", sty["h2"]))
    story.append(code("""
python -m call_engine.example_client samples\\sample_sinhala.pcm
# writes to_B.wav (Tamil from Sinhala)
""", sty))
    story.append(Paragraph("Windows .exe handoff", sty["h2"]))
    story.append(code("""
.\\scripts\\build_exe.bat
# Give sir: dist\\handoff\\SinTam.exe + .env beside it
""", sty))
    story.append(PageBreak())

    story.append(Paragraph("6. PBX integration checklist", sty["h1"]))
    story.append(bullets([
        "Open <font face='Courier'>wss://host/call?a=si&amp;b=ta</font> with "
        "<font face='Courier'>Authorization: Bearer &lt;CALL_ENGINE_TOKEN&gt;</font>",
        "Wait for <font face='Courier'>{\"type\":\"ready\"}</font>",
        "Send binary: 1 byte <font face='Courier'>A|B</font> + PCM16 LE mono @ <b>16 kHz</b> (≤200 ms)",
        "Play replies only for the recipient tag; audio is PCM16 @ <b>24 kHz</b>",
        "Close socket on hang-up; reconnect = new call",
        "Copy pattern from <font face='Courier'>call_engine/minimal_client.py</font>",
    ], sty))
    story.append(table([
        ["Code", "Meaning"],
        ["1008", "Bad auth or invalid a/b languages"],
        ["1003", "Invalid audio frame"],
        ["1011", "Gemini / config failure"],
    ], [22 * mm, W - 22 * mm], sty))

    story.append(Paragraph("7. Quick troubleshooting", sty["h1"]))
    story.append(table([
        ["Symptom", "Check"],
        ["Engine not ready", "GEMINI_API_KEY; model name; wait up to ~20–25 s"],
        ["Auth close 1008", "CALL_ENGINE_TOKEN matches on client and engine"],
        ["No audio / echo", "Use headphones; keep sending silence on pauses"],
        ["Frame errors 1003", "Odd length; A/B tag; ≤6400 PCM bytes; --ws-max-size 6401"],
        ["Remote PBX fails", "Use wss://; token only on PBX — never Gemini key"],
    ], [40 * mm, W - 40 * mm], sty))

    story.append(PageBreak())

    # Part 2 — Improvements
    story.append(Paragraph("8. Remaining improvements (roadmap)", sty["h1"]))
    story.append(Paragraph(
        "The engine is usable for demos and PBX integration prototyping. "
        "The items below are still needed for a hardened call-center production rollout.",
        sty["body"],
    ))

    story.append(Paragraph("Priority A — Production readiness", sty["h2"]))
    story.append(table([
        ["Improvement", "Why it matters", "Suggested work"],
        [
            "TLS / WSS deploy guide",
            "Public networks need encrypted sockets",
            "Document nginx/Caddy reverse proxy + certs; default examples",
        ],
        [
            "Real PBX adapter",
            "minimal_client is a pattern, not Asterisk/FreeSWITCH glue",
            "Ship AudioSocket/SIP-adapter tire or partner with PBX team",
        ],
        [
            "Health & readiness endpoints",
            "Load balancers need liveness checks",
            "Add /health (process up) and /ready (Gemini config present)",
        ],
        [
            "Connection limits & backpressure",
            "Quota / memory risk under load",
            "Max concurrent calls; reject with clear close code",
        ],
        [
            "Structured logging / metrics",
            "Hard to debug live calls in ops",
            "Call-id logs, latency histograms, Gemini error counters",
        ],
    ], [38 * mm, 55 * mm, W - 93 * mm], sty, header_color=AMBER))

    story.append(Paragraph("Priority B — Quality & reliability", sty["h2"]))
    story.append(table([
        ["Improvement", "Why it matters", "Suggested work"],
        [
            "Automated protocol tests",
            "Regressions in auth/frames break PBX",
            "pytest for ready/auth/1003/1008; mock Gemini where possible",
        ],
        [
            "Load / latency baseline",
            "Each call ≈ 2 Live sessions",
            "Measure p50/p95 delay; document Gemini quota sizing",
        ],
        [
            "Reconnect policy",
            "One Gemini failure closes the call (1011)",
            "Optional soft retry or PBX-side reconnect playbook",
        ],
        [
            "Auto-detect accuracy",
            "Manual language is still better",
            "Tune detector model; keep Auto demo-only for production",
        ],
    ], [38 * mm, 55 * mm, W - 93 * mm], sty, header_color=AMBER))

    story.append(Paragraph("Priority C — Product & compliance", sty["h2"]))
    story.append(table([
        ["Improvement", "Why it matters", "Suggested work"],
        [
            "Central call recording",
            "Client-side recording is demo-only",
            "Optional server-side retention with consent & retention policy",
        ],
        [
            "Token rotation tooling",
            "Shared secret needs ops process",
            "Document rotate CALL_ENGINE_TOKEN without downtime",
        ],
        [
            "Package publish",
            "Library is local pip install -e",
            "Publish to private PyPI / Git tag releases",
        ],
        [
            "Signed Windows .exe",
            "SmartScreen blocks unsigned binaries",
            "Code-sign SinTam.exe for handoff",
        ],
    ], [38 * mm, 55 * mm, W - 93 * mm], sty, header_color=AMBER))

    story.append(Paragraph("Priority D — Housekeeping", sty["h2"]))
    story.append(bullets([
        "Delete or permanently separate <font face='Courier'>_archive/</font> once confirmed unused",
        "Keep design PDFs in <font face='Courier'>docs/</font> in sync after protocol changes",
        "Add a short Integrator one-pager (protocol only) for PBX vendors",
    ], sty))

    story.append(Paragraph("9. What is already done (do not rework)", sty["h1"]))
    story.append(bullets([
        "WebSocket protocol with dual Gemini Live sessions (simultaneous speech)",
        "Importable library: <font face='Courier'>create_app</font> / <font face='Courier'>serve</font> / <font face='Courier'>app</font>",
        "≤40-line reference client for handoff",
        "Terminal + browser demos with optional recording",
        "Windows .exe packaging path",
        "Clean product tree (engine-focused) vs archived legacy stack",
    ], sty))

    story.append(Paragraph("10. Suggested next sprint (practical)", sty["h1"]))
    story.append(code("""
1. Add /health and /ready
2. Document WSS reverse-proxy deploy (one page)
3. Write pytest for auth + invalid frame close codes
4. Sit with PBX team and adapt minimal_client.py to their AudioSocket/SIP bridge
5. Run a 5–10 concurrent-call soak and record Gemini quota usage
""", sty))
    story.append(Paragraph(
        "Until those land, treat the engine as <b>integration-ready</b>, not fully production-hardened.",
        sty["note"],
    ))

    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(
        "Related: docs/SYSTEM_DESIGN.md · docs/ARCHITECTURE.md · docs/FILE_STRUCTURE.md · README.md",
        sty["note"],
    ))

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
