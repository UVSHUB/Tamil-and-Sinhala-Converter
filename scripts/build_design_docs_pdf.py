"""Build SinTam Design Docs PDF from SYSTEM_DESIGN, ARCHITECTURE, FILE_STRUCTURE."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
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
OUT = ROOT / "docs" / "SinTam_Design_Docs.pdf"
INK = colors.HexColor("#0c1f2e")
MUTED = colors.HexColor("#5a6f7c")
TEAL = colors.HexColor("#0d8a74")
LINE = colors.HexColor("#c5d4db")
PANEL = colors.HexColor("#eef5f7")


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_brand": ParagraphStyle(
            "cover_brand", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=34, leading=40, textColor=INK, alignment=TA_CENTER, spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontName="Helvetica",
            fontSize=13, leading=18, textColor=MUTED, alignment=TA_CENTER, spaceAfter=6,
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta", parent=base["Normal"], fontName="Helvetica",
            fontSize=10, leading=14, textColor=MUTED, alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=16, leading=20, textColor=INK, spaceBefore=14, spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=12, leading=15, textColor=TEAL, spaceBefore=10, spaceAfter=5,
        ),
        "h3": ParagraphStyle(
            "h3", parent=base["Heading3"], fontName="Helvetica-Bold",
            fontSize=10.5, leading=13, textColor=INK, spaceBefore=8, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13, textColor=INK,
        ),
        "code": ParagraphStyle(
            "code", fontName="Courier", fontSize=7.5, leading=9.5,
            textColor=INK, backColor=PANEL, leftIndent=2, rightIndent=2,
            spaceBefore=3, spaceAfter=6,
        ),
        "toc": ParagraphStyle(
            "toc", parent=base["Normal"], fontName="Helvetica",
            fontSize=11, leading=17, textColor=INK, leftIndent=4,
        ),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white),
        "td": ParagraphStyle("td", fontName="Helvetica", fontSize=8.5, leading=11, textColor=INK),
        "caption": ParagraphStyle(
            "caption", parent=base["Normal"], fontName="Helvetica-Oblique",
            fontSize=8, leading=10, textColor=MUTED, spaceAfter=6,
        ),
    }


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, A4[1] - 12 * mm, A4[0] - 16 * mm, A4[1] - 12 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(16 * mm, A4[1] - 10 * mm, "SinTam — System Design, Architecture & File Call Graph")
    canvas.line(16 * mm, 11 * mm, A4[0] - 16 * mm, 11 * mm)
    canvas.drawCentredString(A4[0] / 2, 7 * mm, f"Page {doc.page}")
    canvas.restoreState()


def table(data, col_widths, sty):
    rows = [[Paragraph(str(c), sty["th"] if i == 0 else sty["td"]) for c in row] for i, row in enumerate(data)]
    t = Table(rows, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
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


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build():
    sty = styles()
    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=18 * mm, bottomMargin=16 * mm,
        title="SinTam Design Docs", author="SinTam Call Engine",
        subject="System design, architecture, and file call graph",
    )
    story = []
    W = A4[0] - 32 * mm

    # Cover
    story.append(Spacer(1, 48 * mm))
    story.append(Paragraph("SinTam", sty["cover_brand"]))
    story.append(Paragraph("Call Translation Engine", sty["cover_sub"]))
    story.append(Paragraph("System Design · Architecture · File Call Graph", sty["cover_sub"]))
    story.append(Spacer(1, 16 * mm))
    story.append(Paragraph(
        "From docs/SYSTEM_DESIGN.md, ARCHITECTURE.md, FILE_STRUCTURE.md",
        sty["cover_meta"],
    ))
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Version 1.0 · November 2026", sty["cover_meta"]))
    story.append(PageBreak())

    # TOC
    story.append(Paragraph("Contents", sty["h1"]))
    for item in [
        "Part A — System Design",
        "Part B — System Architecture",
        "Part C — File Structure &amp; How Files Call Each Other",
    ]:
        story.append(Paragraph(item, sty["toc"]))
    story.append(PageBreak())

    # ========== PART A ==========
    story.append(Paragraph("Part A — System Design", sty["h1"]))
    story.append(Paragraph(
        "Deliver <b>live call translation</b> between <b>Sinhala</b> and <b>Tamil</b> for a call center. "
        "The PBX (SIP/dialplan) is outside this system — SinTam supplies only the translation <b>engine</b>.",
        sty["body"],
    ))
    story.append(bullets([
        "Agent and customer can speak at the same time",
        "Translated audio starts while the person is still talking (simultaneous)",
        "Optional Sinhala/Tamil detect within ~3 seconds without delaying translation",
        "Optional client-side call recording (chosen before the call)",
    ], sty))

    story.append(Paragraph("Design metaphor (engine vs tires)", sty["h2"]))
    story.append(table([
        ["Part", "Meaning", "In this project"],
        ["Engine", "Reusable hard work", "call_engine/app.py + Gemini Live"],
        ["Tires", "Fit a specific vehicle", "PBX adapter, minimal_client, web UI, .exe"],
        ["Chassis / roads", "Call transport", "SIP / RTP owned by PBX team"],
    ], [28 * mm, 48 * mm, W - 76 * mm], sty))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "Hand-over options: running engine + short Python connector, and/or <font face='Courier'>SinTam.exe</font> for demos.",
        sty["body"],
    ))

    story.append(Paragraph("Goals", sty["h2"]))
    story.append(bullets([
        "One WebSocket per active call; two Gemini Live sessions (A→B and B→A)",
        "Bidirectional low-latency PCM streaming",
        "Auth via Bearer token; Gemini key stays on the engine host",
        "Simple client examples; optional recording; optional Windows .exe",
    ], sty))
    story.append(Paragraph("Non-goals", sty["h2"]))
    story.append(bullets([
        "SIP / Asterisk configuration",
        "Agent desktop UI, CRM, cloud recording storage",
        "Multi-tenant billing; server-side mandatory recording",
    ], sty))

    story.append(Paragraph("Components", sty["h2"]))
    story.append(code("""
┌─────────────────┐   WebSocket /call    ┌──────────────────┐   Gemini Live   ┌─────────────┐
│ PBX / demo / UI │ ───────────────────► │ call_engine.app  │ ──────────────► │ Gemini      │
│                 │ ◄─────────────────── │                  │ ◄────────────── │ translate   │
└─────────────────┘   tagged PCM A/B     └──────────────────┘                 └─────────────┘
""", sty))
    story.append(table([
        ["Component", "Responsibility"],
        ["PBX adapter / clients", "Open /call, tag A/B audio, play replies, close on hang-up"],
        ["call_engine.app", "Auth, two Live sessions, relay PCM, serve demo UI"],
        ["Gemini Live", "ASR + translate + TTS per direction"],
        ["run_all / SinTam.exe", "Launch engine + pick tire (terminal / frontend)"],
        ["recording.py / browser", "Optional local mic + translation save"],
    ], [45 * mm, W - 45 * mm], sty))

    story.append(Paragraph("Protocol", sty["h2"]))
    story.append(bullets([
        "URL: <font face='Courier'>ws(s)://host/call?a=si&amp;b=ta</font> + <font face='Courier'>Authorization: Bearer TOKEN</font>",
        "Browser may use <font face='Courier'>?token=</font> (cannot set Authorization on WebSocket)",
        "Wait for <font face='Courier'>{\"type\":\"ready\"}</font> before sending audio",
    ], sty))
    story.append(table([
        ["Direction", "Format"],
        ["Client → engine", "1 byte A|B + PCM16 LE mono @ 16 kHz, ≤ 200 ms"],
        ["Engine → client", "1 byte recipient A|B + PCM16 LE mono @ 24 kHz"],
    ], [38 * mm, W - 38 * mm], sty))
    story.append(Spacer(1, 2 * mm))
    story.append(table([
        ["Code", "Meaning"],
        ["1008", "Bad auth or invalid a/b languages"],
        ["1003", "Invalid audio frame"],
        ["1011", "Upstream / Gemini failure or missing key"],
    ], [22 * mm, W - 22 * mm], sty))

    story.append(Paragraph("Language detection &amp; recording", sty["h2"]))
    story.append(Paragraph(
        "Detection (optional): both sessions open immediately; detect ~3 s chooses which output to play — "
        "translation is <b>not</b> delayed. Recording (optional): chosen before the call on the client; "
        "terminal saves under <font face='Courier'>recordings/</font>; browser downloads WAV on Stop.",
        sty["body"],
    ))

    story.append(Paragraph("Security, capacity, quality", sty["h2"]))
    story.append(bullets([
        "Share only CALL_ENGINE_TOKEN with PBX; GEMINI_API_KEY stays on engine; prefer wss://",
        "Each call ≈ 2 Gemini Live sessions; sticky WebSocket load balancing for scale",
        "Latency via simultaneous model; reconnect = new call; short portable protocol",
    ], sty))
    story.append(PageBreak())

    # ========== PART B ==========
    story.append(Paragraph("Part B — System Architecture", sty["h1"]))
    story.append(Paragraph(
        "SinTam sits between the PBX (or demo client) and Google Gemini Live. It does not own SIP.",
        sty["body"],
    ))

    story.append(Paragraph("High-level view", sty["h2"]))
    story.append(code("""
  [ PBX adapter ]──┐
  [ minimal/live ]─┼── WS /call + auth + PCM ──► [ call_engine.app ] ──► [ Gemini A→B ]
  [ browser UI  ]──┘         ◄── recipient+PCM ──┘                    ──► [ Gemini B→A ]
  [ SinTam.exe  ]···· starts engine + opens a tire (terminal or browser)
""", sty))
    story.append(Paragraph(
        "Car analogy: PBX/demos = tires; <font face='Courier'>app.py</font> = engine block; Gemini = fuel.",
        sty["caption"],
    ))

    story.append(Paragraph("Deployment", sty["h2"]))
    story.append(table([
        ["Environment", "Layout"],
        ["Development", "run.bat / run_all → uvicorn :8000 + terminal or browser"],
        ["Windows handoff", "SinTam.exe + .env beside it; --serve-engine / --client"],
        ["Production", "PBX → WebSocket adapter → N× engine behind WSS proxy → Gemini"],
    ], [38 * mm, W - 38 * mm], sty))

    story.append(Paragraph("Internal engine (one call = one WS = two Live sessions)", sty["h2"]))
    story.append(code("""
  WebSocket /call
       → Bearer/token check
       → Open Gemini: leg A→lang b, leg B→lang a
       → send {"type":"ready"}
       → forward_input  (A/B + 16 kHz PCM → session)
       → forward_output (24 kHz PCM + transcription/translation JSON)
       → send_lock → back on same WebSocket
""", sty))

    story.append(Paragraph("Module map", sty["h2"]))
    story.append(table([
        ["Module", "File", "Role"],
        ["Paths", "paths.py", ".env, static, recordings (Python + .exe)"],
        ["Server", "app.py", "Auth, session pair, relay, serve UI"],
        ["Launcher", "run_all.py", "Menus; spawns engine + client"],
        ["Entry", "sintam.py", ".exe / --serve-engine / --client"],
        ["Minimal", "minimal_client.py", "Reference tire for PBX team"],
        ["Live/auto", "live_client.py", "Mic + ~3 s language detect"],
        ["Example", "example_client.py", "PCM smoke test → WAV"],
        ["Recording", "recording.py", "Optional local WAV + transcript"],
        ["UI", "static/index.html", "Browser tire"],
    ], [28 * mm, 42 * mm, W - 70 * mm], sty))

    story.append(Paragraph("Call sequence (launcher → engine → client)", sty["h2"]))
    story.append(code("""
  User → run_all / SinTam.exe : pick mode, language, record?
       → start uvicorn (app.py); load .env; open 2 Gemini sessions
       → start client OR open browser
  Client → WS /call + auth
  Engine → {"type":"ready"}
  loop:  Client → A|B + PCM16@16kHz → Engine → Gemini
         Gemini → PCM@24kHz + text → Engine → Client (recipient tag)
  hang-up → close socket → release both Gemini sessions
""", sty))

    story.append(Paragraph("Audio pipeline", sty["h2"]))
    story.append(code("""
  Mic → resample 16 kHz PCM16 → prefix A|B → call_engine
      → Gemini Live → call_engine → prefix recipient A|B
      → resample 24 kHz → other caller speaker
""", sty))
    story.append(bullets([
        "Max ~200 ms per frame (6400 PCM bytes + 1 tag); odd total length",
        "Pace in real time; send silence on pauses",
        "uvicorn <font face='Courier'>--ws-max-size 6401</font>",
    ], sty))

    story.append(Paragraph("Trust boundaries", sty["h2"]))
    story.append(code("""
  PBX/client host          Engine host / .exe folder
  ─────────────────        ─────────────────────────
  CALL_ENGINE_TOKEN   ──►  CALL_ENGINE_TOKEN
  (shared secret only)     GEMINI_API_KEY  ──► Gemini API
                           SIMULTANEOUS_MODEL
""", sty))

    story.append(Paragraph("Logical vs physical", sty["h2"]))
    story.append(table([
        ["Layer", "What"],
        ["Logical", "Call = one WS + two translate directions"],
        ["Physical (dev)", "Process tree via run_all"],
        ["Physical (exe)", "SinTam.exe spawns --serve-engine / --client"],
        ["Physical (prod)", "N engine replicas + WSS proxy + PBX farm"],
    ], [40 * mm, W - 40 * mm], sty))
    story.append(PageBreak())

    # ========== PART C ==========
    story.append(Paragraph("Part C — File Structure &amp; How Files Call Each Other", sty["h1"]))
    story.append(Paragraph(
        "<font face='Courier'>call_engine/</font> is the engine; PBX adapters, mic demos, web UI, and the "
        "<font face='Courier'>.exe</font> launcher are tires.",
        sty["body"],
    ))

    story.append(Paragraph("Folder layout", sty["h2"]))
    story.append(code("""
Tamil-and-Sinhala-Converter/
├── sintam.py                 # Entry for .exe / python sintam.py
├── SinTam.spec / build_exe.bat
├── run.bat                   # → python -m call_engine.run_all
├── call_engine/
│   ├── paths.py              # .env / static / recordings paths
│   ├── app.py                # THE ENGINE (FastAPI /call)
│   ├── run_all.py            # Menus: mode → language → record
│   ├── recording.py          # Optional WAV saver
│   ├── minimal_client.py     # Reference tire (~40 lines)
│   ├── example_client.py     # PCM smoke test
│   ├── live_client.py        # Mic + auto detect
│   └── static/index.html     # Browser UI
├── docs/                     # SYSTEM_DESIGN, ARCHITECTURE, FILE_STRUCTURE
├── .env.example / .env
└── requirements.txt
""", sty))

    story.append(Paragraph("Ownership", sty["h2"]))
    story.append(table([
        ["Path", "Role", "Owner"],
        ["call_engine/app.py", "Translation engine", "This project"],
        ["*_client.py / index.html", "Example tires", "This project (reference)"],
        ["sintam.py + build_exe.bat", "Windows .exe package", "This project"],
        ["PBX / SIP / Asterisk", "Call routing", "External (sir / ops)"],
    ], [48 * mm, 52 * mm, W - 100 * mm], sty))

    story.append(Paragraph("Startup call graph (who starts whom)", sty["h2"]))
    story.append(code("""
run.bat
  └─► python -m call_engine.run_all
         ├─► start_engine()
         │      ├─ (dev)  python -m uvicorn call_engine.app:app
         │      └─ (exe)  SinTam.exe --serve-engine
         │                   └─► sintam → uvicorn → call_engine.app
         ├─► Terminal: start_client()
         │      ├─ (dev)  python -m call_engine.minimal_client | live_client
         │      └─ (exe)  SinTam.exe --client minimal|live …
         └─► Frontend: webbrowser → app GET / → static/index.html
                              └─► JS opens WebSocket /call

SinTam.exe (no args) → sintam.main() → run_all.main()
""", sty))

    story.append(Paragraph("Import / helper call graph", sty["h2"]))
    story.append(code("""
app.py
  ├─ paths.env_file, paths.static_dir
  ├─ load_dotenv(.env); serves index.html
  └─ /call: 2× Gemini Live; relay PCM

minimal_client.py / live_client.py
  ├─ paths.env_file; recording.CallRecorder
  └─ WebSocket → app.py /call

example_client.py → paths + WebSocket → app.py /call
recording.py → paths.recordings_dir → recordings/call_*/
run_all.py → paths; spawns engine+client (does not import app)
sintam.py → run_all | uvicorn app | minimal/live client
""", sty))

    story.append(Paragraph("Runtime data path (one live call)", sty["h2"]))
    story.append(code("""
[Mic / PBX]
    │  binary: leg A|B + PCM16 @ 16 kHz
    ▼
WebSocket /call  →  app.forward_input()
                        → Gemini Live session (per leg)
                        → app.forward_output()
    │  binary: recipient A|B + PCM16 @ 24 kHz
    │  JSON: ready | transcription | translation
    ▼
[Headphones / PBX / Browser]

Optional recording (client-side):
  buffer mic + translation + text → save WAV / download on stop
""", sty))

    story.append(Paragraph("File-to-file dependency map", sty["h2"]))
    story.append(code("""
sintam.py
  ├── call_engine.run_all            (default)
  ├── uvicorn → call_engine.app      (--serve-engine)
  ├── call_engine.minimal_client     (--client minimal)
  └── call_engine.live_client        (--client live)

call_engine.run_all
  ├── paths.is_frozen / project_root
  ├── subprocess → uvicorn app  OR  sintam --serve-engine
  └── subprocess → minimal/live OR sintam --client
                 OR webbrowser → index.html

call_engine.app → paths + google.genai + static/index.html
clients         → paths + recording + websockets → /call
recording.py    → paths.recordings_dir
index.html      → browser WebSocket → /call (+ optional WAV download)
""", sty))

    story.append(Paragraph("Hand-over packages", sty["h2"]))
    story.append(table([
        ["Package", "Contents", "Use when"],
        ["Python engine", "call_engine/ + .env + requirements.txt", "Server deploy"],
        ["Connector script", "minimal_client.py pattern", "PBX plugs in anywhere"],
        ["Windows exe", "dist/handoff/SinTam.exe + .env beside it", "Demo without Python"],
    ], [38 * mm, 62 * mm, W - 100 * mm], sty))

    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        "Source markdown: docs/SYSTEM_DESIGN.md · docs/ARCHITECTURE.md · docs/FILE_STRUCTURE.md",
        sty["caption"],
    ))

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
