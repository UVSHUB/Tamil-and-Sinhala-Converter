"""Generate SinTam User Manual PDF from project documentation and source."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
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
OUT = ROOT / "docs" / "SinTam_User_Manual.pdf"
INK = colors.HexColor("#14201a")
MUTED = colors.HexColor("#4a5c52")
ACCENT = colors.HexColor("#0f7a4a")
LINE = colors.HexColor("#d5ddd7")
PANEL = colors.HexColor("#f4f7f5")


def styles():
    base = getSampleStyleSheet()
    s = {
        "cover_brand": ParagraphStyle(
            "cover_brand",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=36,
            leading=42,
            textColor=INK,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=14,
            leading=20,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=INK,
            spaceBefore=16,
            spaceAfter=8,
            borderPadding=3,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=ACCENT,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=INK,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=INK,
            leftIndent=8,
        ),
        "code": ParagraphStyle(
            "code",
            fontName="Courier",
            fontSize=8.5,
            leading=11,
            textColor=INK,
            backColor=PANEL,
            leftIndent=4,
            rightIndent=4,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "caption": ParagraphStyle(
            "caption",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11,
            textColor=MUTED,
            spaceAfter=8,
        ),
        "toc": ParagraphStyle(
            "toc",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=18,
            textColor=INK,
            leftIndent=6,
        ),
        "footer": ParagraphStyle(
            "footer",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
        "th": ParagraphStyle(
            "th",
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.white,
        ),
        "td": ParagraphStyle(
            "td",
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=INK,
        ),
    }
    return s


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, A4[1] - 14 * mm, A4[0] - 18 * mm, A4[1] - 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, A4[1] - 12 * mm, "SinTam Call Translation Engine — User Manual")
    canvas.line(18 * mm, 12 * mm, A4[0] - 18 * mm, 12 * mm)
    canvas.drawCentredString(A4[0] / 2, 8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def table(data, col_widths, sty):
    rows = []
    for i, row in enumerate(data):
        style = sty["th"] if i == 0 else sty["td"]
        rows.append([Paragraph(str(c), style) for c in row])
    t = Table(rows, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("BACKGROUND", (0, 1), (-1, -1), PANEL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def bullets(items, sty):
    return ListFlowable(
        [ListItem(Paragraph(i, sty["bullet"]), leftIndent=12, bulletColor=ACCENT) for i in items],
        bulletType="bullet",
        start="•",
        leftIndent=10,
        spaceBefore=2,
        spaceAfter=8,
    )


def code_block(text, sty):
    return Preformatted(text.strip("\n"), sty["code"])


def build():
    sty = styles()
    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title="SinTam User Manual",
        author="SinTam Call Engine",
        subject="Operator and integrator manual for Sinhala ↔ Tamil live call translation",
    )
    story = []
    W = A4[0] - 36 * mm

    # Cover
    story.append(Spacer(1, 55 * mm))
    story.append(Paragraph("SinTam", sty["cover_brand"]))
    story.append(Paragraph("Call Translation Engine", sty["cover_sub"]))
    story.append(Paragraph("Sinhala ↔ Tamil Live Speech Translation", sty["cover_sub"]))
    story.append(Spacer(1, 18 * mm))
    story.append(
        Paragraph(
            "User &amp; Integrator Manual<br/>Based on project source, README, and design docs",
            sty["cover_meta"],
        )
    )
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph("Version 1.0 · November 2026", sty["cover_meta"]))
    story.append(PageBreak())

    # TOC
    story.append(Paragraph("Contents", sty["h1"]))
    toc_items = [
        "1. Overview",
        "2. What SinTam Does (and Does Not Do)",
        "3. Requirements",
        "4. Installation",
        "5. Configuration (.env)",
        "6. Quick Start — Launcher Menus",
        "7. Terminal Mode",
        "8. Browser Frontend Mode",
        "9. Two-Terminal Manual Mode",
        "10. Smoke Tests with PCM Files",
        "11. PBX Integration Protocol",
        "12. Audio Format Specification",
        "13. Language Detection (Auto)",
        "14. WebSocket Message Types",
        "15. Error Codes &amp; Troubleshooting",
        "16. Security",
        "17. Capacity &amp; Scaling",
        "18. Project File Map",
        "19. Quick Command Reference",
    ]
    for item in toc_items:
        story.append(Paragraph(item, sty["toc"]))
    story.append(PageBreak())

    # 1
    story.append(Paragraph("1. Overview", sty["h1"]))
    story.append(
        Paragraph(
            "SinTam is a <b>live call translation engine</b> for Sinhala and Tamil. "
            "It sits between a call-center PBX (or a demo client) and Google Gemini Live. "
            "Think of SinTam as the <b>engine</b>; the PBX adapter, microphone demo, and web UI are "
            "<b>tires</b> that plug into it. For a call-center deploy you only need the engine — "
            "it works with any PBX that can open a WebSocket and stream PCM audio.",
            sty["body"],
        )
    )
    story.append(
        Paragraph(
            "Each active call uses <b>one WebSocket</b> and <b>two Gemini Live sessions</b>, "
            "so both sides can speak at the same time. Translation starts as soon as the socket "
            "reports <font face='Courier'>ready</font> — there is no wait for chunked TTS queues.",
            sty["body"],
        )
    )

    # 2
    story.append(Paragraph("2. What SinTam Does (and Does Not Do)", sty["h1"]))
    story.append(Paragraph("Goals", sty["h2"]))
    story.append(
        bullets(
            [
                "Live bidirectional Sinhala ↔ Tamil speech translation",
                "One WebSocket per call; two independent translate sessions (A→B and B→A)",
                "Low-latency PCM streaming with simultaneous speech support",
                "Bearer-token authentication; Gemini API key stays on the engine host",
                "Simple reference clients so any integrator can copy the protocol",
            ],
            sty,
        )
    )
    story.append(Paragraph("Out of scope", sty["h2"]))
    story.append(
        bullets(
            [
                "SIP / Asterisk / FreeSWITCH dialplan and call routing (PBX team)",
                "Agent desktop UI, CRM, or call recording storage",
                "Multi-tenant billing UI",
            ],
            sty,
        )
    )

    # 3
    story.append(Paragraph("3. Requirements", sty["h1"]))
    story.append(
        table(
            [
                ["Item", "Requirement"],
                ["Python", "3.11 or later"],
                ["OS", "Windows, macOS, or Linux (examples use PowerShell)"],
                ["API key", "Google Gemini API key with Live translate access"],
                ["Audio (demos)", "Microphone + headphones (to avoid echo)"],
                ["Network (prod)", "Outbound HTTPS/WSS to Gemini; TLS terminator for public WSS"],
            ],
            [40 * mm, W - 40 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Python packages (from <font face='Courier'>requirements.txt</font>):", sty["body"]))
    story.append(
        code_block(
            "fastapi>=0.110\nuvicorn>=0.28\nwebsockets>=14\ngoogle-genai>=2.17\npython-dotenv>=1\nsounddevice>=0.5",
            sty,
        )
    )

    # 4
    story.append(Paragraph("4. Installation", sty["h1"]))
    story.append(
        Paragraph(
            "From the project root <font face='Courier'>Tamil-and-Sinhala-Converter</font>:",
            sty["body"],
        )
    )
    story.append(
        code_block(
            "python -m pip install -r requirements.txt\n"
            "copy .env.example .env   # then edit .env with your secrets",
            sty,
        )
    )
    story.append(
        Paragraph(
            "On Windows with a virtual environment already created, use "
            "<font face='Courier'>.\\.venv\\Scripts\\python.exe</font> for all commands, "
            "or activate the venv first. You can also double-click <font face='Courier'>run.bat</font> "
            "to start the interactive launcher.",
            sty["body"],
        )
    )

    # 5
    story.append(Paragraph("5. Configuration (.env)", sty["h1"]))
    story.append(
        Paragraph(
            "The engine loads the project <font face='Courier'>.env</font> on startup. "
            "Process environment variables take precedence over the file. Never commit "
            "<font face='Courier'>.env</font> — only <font face='Courier'>.env.example</font> belongs in git.",
            sty["body"],
        )
    )
    story.append(
        table(
            [
                ["Variable", "Purpose"],
                ["GEMINI_API_KEY", "Google Gemini key — stays on the engine host only"],
                ["CALL_ENGINE_TOKEN", "Shared secret; PBX/clients send Authorization: Bearer …"],
                [
                    "SIMULTANEOUS_MODEL",
                    "Optional Live translate model (default: gemini-3.5-live-translate-preview)",
                ],
                [
                    "CALL_ENGINE_URL",
                    "Optional client override, e.g. ws://127.0.0.1:8000/call?a=si&amp;b=ta",
                ],
                [
                    "LANGUAGE_DETECTION_MODEL",
                    "Optional detector for auto mode (default: gemini-3.5-flash-lite)",
                ],
            ],
            [48 * mm, W - 48 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(
        Paragraph(
            "Language codes: <font face='Courier'>si</font> = Sinhala, "
            "<font face='Courier'>ta</font> = Tamil. Legs A and B must be different languages.",
            sty["body"],
        )
    )

    # 6
    story.append(Paragraph("6. Quick Start — Launcher Menus", sty["h1"]))
    story.append(
        Paragraph(
            "Recommended for demos. One command starts the engine and either a terminal client "
            "or the browser UI.",
            sty["body"],
        )
    )
    story.append(
        code_block(
            "cd Tamil-and-Sinhala-Converter\n"
            ".\\.venv\\Scripts\\python.exe -m call_engine.run_all\n"
            "# or double-click run.bat",
            sty,
        )
    )
    story.append(
        Paragraph(
            "Menus ask: (1) Terminal or Frontend, then (2) Sinhala → Tamil, Tamil → Sinhala, "
            "or Auto detect (~3 s). Manual language select is more accurate than Auto.",
            sty["body"],
        )
    )
    story.append(Paragraph("Skip menus:", sty["h2"]))
    story.append(
        code_block(
            "python -m call_engine.run_all sinhala\n"
            "python -m call_engine.run_all tamil\n"
            "python -m call_engine.run_all auto\n"
            "python -m call_engine.run_all sinhala --ui    # browser UI",
            sty,
        )
    )
    story.append(PageBreak())

    # 7
    story.append(Paragraph("7. Terminal Mode", sty["h1"]))
    story.append(
        Paragraph(
            "Uses your microphone and prints live transcription / translation text in the console. "
            "Wear headphones so translated audio does not loop back into the mic.",
            sty["body"],
        )
    )
    story.append(
        code_block(
            "# Via launcher (starts engine + client)\n"
            "python -m call_engine.run_all sinhala\n\n"
            "# Or client only (engine already running)\n"
            "python -m call_engine.minimal_client sinhala\n"
            "python -m call_engine.minimal_client tamil",
            sty,
        )
    )
    story.append(
        Paragraph(
            "When live, you see lines like <font face='Courier'>[YOU leg A]</font> and "
            "<font face='Courier'>[TRANSLATION leg B]</font>. Press Ctrl+C to stop.",
            sty["body"],
        )
    )

    # 8
    story.append(Paragraph("8. Browser Frontend Mode", sty["h1"]))
    story.append(
        Paragraph(
            "The engine serves a simple UI at <font face='Courier'>http://127.0.0.1:8000/</font>. "
            "Select Sinhala → Tamil or Tamil → Sinhala, then press Start. Use headphones.",
            sty["body"],
        )
    )
    story.append(
        code_block(
            "python -m call_engine.run_all sinhala --ui\n"
            "# Opens http://127.0.0.1:8000/?lang=sinhala",
            sty,
        )
    )
    story.append(
        Paragraph(
            "The page fetches <font face='Courier'>/api/local-config</font>, which returns the "
            "Bearer token <b>only</b> to localhost clients. Browsers cannot set Authorization on "
            "WebSockets, so the UI connects with <font face='Courier'>?token=</font> on the URL. "
            "PBX adapters should use the Authorization header instead.",
            sty["body"],
        )
    )

    # 9
    story.append(Paragraph("9. Two-Terminal Manual Mode", sty["h1"]))
    story.append(
        code_block(
            "# Terminal 1 — engine\n"
            "python -m uvicorn call_engine.app:app --host 127.0.0.1 --port 8000 --ws-max-size 6401\n\n"
            "# Terminal 2 — mic + headphones\n"
            "python -m call_engine.minimal_client sinhala",
            sty,
        )
    )
    story.append(
        Paragraph(
            "If the engine listens on another port (e.g. 8002), set "
            "<font face='Courier'>$env:CALL_ENGINE_URL = \"ws://127.0.0.1:8002/call?a=si&amp;b=ta\"</font> "
            "before starting the client. Always include <font face='Courier'>--ws-max-size 6401</font> "
            "so ~200 ms PCM frames are accepted.",
            sty["body"],
        )
    )

    # 10
    story.append(Paragraph("10. Smoke Tests with PCM Files", sty["h1"]))
    story.append(
        Paragraph(
            "Verify translation without a microphone using bundled or your own 16 kHz mono PCM16 files.",
            sty["body"],
        )
    )
    story.append(
        code_block(
            "# Engine must be running first\n"
            "python -m call_engine.example_client sample_sinhala.pcm\n"
            "# Writes to_B.wav (Tamil from Sinhala)\n\n"
            "python -m call_engine.example_client sample_sinhala.pcm path\\to\\tamil.pcm\n"
            "# Writes to_A.wav (Sinhala from Tamil) and to_B.wav (Tamil from Sinhala)",
            sty,
        )
    )
    story.append(
        Paragraph(
            "The example client sends audio in real-time-paced chunks plus trailing silence, "
            "then saves received 24 kHz PCM as WAV files in the project root.",
            sty["body"],
        )
    )
    story.append(PageBreak())

    # 11
    story.append(Paragraph("11. PBX Integration Protocol", sty["h1"]))
    story.append(
        Paragraph(
            "This is the contract between your PBX adapter and the SinTam engine. "
            "Copy the ~40-line <font face='Courier'>minimal_client.py</font> pattern if you need a starting point.",
            sty["body"],
        )
    )
    story.append(Paragraph("Step-by-step", sty["h2"]))
    story.append(
        bullets(
            [
                "<b>Connect:</b> Open <font face='Courier'>/call?a=si&amp;b=ta</font> with header "
                "<font face='Courier'>Authorization: Bearer &lt;CALL_ENGINE_TOKEN&gt;</font>. "
                "Swap <font face='Courier'>a</font>/<font face='Courier'>b</font> if caller languages are reversed.",
                "<b>Wait:</b> Receive text message <font face='Courier'>{\"type\":\"ready\"}</font> before sending audio. "
                "Both Gemini sessions are open.",
                "<b>Send mic audio:</b> Each binary message = 1 ASCII byte (<font face='Courier'>A</font> or "
                "<font face='Courier'>B</font>) identifying the <b>speaker</b>, then signed 16-bit LE mono PCM at "
                "<b>16 kHz</b>. Pace in real time; ≤ 200 ms per message; keep sending silence during pauses.",
                "<b>Play replies:</b> First byte of each binary reply is the <b>recipient</b>. Play the remaining "
                "bytes only to that caller. Output is PCM16 LE mono at <b>24 kHz</b> — resample for your PBX.",
                "<b>Hang up:</b> Close the socket. The engine releases both Gemini sessions. Reconnecting starts a fresh call.",
            ],
            sty,
        )
    )
    story.append(
        Paragraph(
            "Example: when A speaks Sinhala, the engine sends Tamil audio tagged <font face='Courier'>B</font>. "
            "When B speaks Tamil, it sends Sinhala audio tagged <font face='Courier'>A</font>.",
            sty["body"],
        )
    )
    story.append(Paragraph("Call flow (logical)", sty["h2"]))
    story.append(
        code_block(
            "PBX  --WSS /call + Bearer-->  call_engine.app  --Live-->  Gemini (A→target B)\n"
            "                              call_engine.app  --Live-->  Gemini (B→target A)\n"
            "PBX  <-- recipient tag + PCM --  call_engine.app",
            sty,
        )
    )

    # 12
    story.append(Paragraph("12. Audio Format Specification", sty["h1"]))
    story.append(
        table(
            [
                ["Direction", "Format"],
                [
                    "Client → engine",
                    "1 byte leg (A/B) + PCM16 little-endian mono @ 16 kHz; max 6400 PCM bytes (~200 ms) + 1 tag",
                ],
                [
                    "Engine → client",
                    "1 byte recipient (A/B) + PCM16 little-endian mono @ 24 kHz",
                ],
                [
                    "Frame rules",
                    "Odd total length (1 tag + even PCM); invalid frames close socket with code 1003",
                ],
                [
                    "uvicorn note",
                    "Start with --ws-max-size 6401 so max frames are accepted",
                ],
            ],
            [38 * mm, W - 38 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(
        Paragraph(
            "The PBX must resample caller audio to 16 kHz before sending, and resample 24 kHz "
            "engine output to the PBX playback rate.",
            sty["body"],
        )
    )

    # 13
    story.append(Paragraph("13. Language Detection (Auto)", sty["h1"]))
    story.append(
        Paragraph(
            "When the PBX already knows agent/customer languages, set "
            "<font face='Courier'>a</font>/<font face='Courier'>b</font> and skip detection. "
            "Use Auto only when the spoken language is unknown (e.g. single-mic demo).",
            sty["body"],
        )
    )
    story.append(
        bullets(
            [
                "Both translate sessions open immediately — translation does <b>not</b> wait for detection",
                "Mic audio is streamed to both legs in parallel",
                "A short Gemini detect (~3 s target) chooses which output to play",
                "Command: <font face='Courier'>python -m call_engine.live_client auto</font> "
                "(or launcher option 3)",
                "Manual Sinhala/Tamil select is more accurate than Auto",
            ],
            sty,
        )
    )
    story.append(PageBreak())

    # 14
    story.append(Paragraph("14. WebSocket Message Types", sty["h1"]))
    story.append(
        table(
            [
                ["Type", "Direction", "Meaning"],
                ["ready", "Engine → client", "Both Live sessions open; safe to send audio"],
                [
                    "transcription",
                    "Engine → client",
                    "ASR text for a leg (interim or final via finished flag)",
                ],
                [
                    "translation",
                    "Engine → client",
                    "Translated text for the destination leg",
                ],
                [
                    "binary A/B+PCM",
                    "Both ways",
                    "Tagged audio frames as specified in §12",
                ],
            ],
            [32 * mm, 32 * mm, W - 64 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(
        Paragraph(
            "Text messages are JSON. Example: "
            "<font face='Courier'>{type: translation, leg: B, text: …, finished: true}</font>",
            sty["body"],
        )
    )

    # 15
    story.append(Paragraph("15. Error Codes &amp; Troubleshooting", sty["h1"]))
    story.append(
        table(
            [
                ["Code", "Meaning", "What to check"],
                ["1008", "Bad auth or invalid a/b languages", "CALL_ENGINE_TOKEN; use si and ta on different legs"],
                ["1003", "Invalid audio frame", "Leg byte A/B; PCM16; length 3…6401; odd total length"],
                ["1011", "Upstream / Gemini failure or missing key", "GEMINI_API_KEY; model name; network to Gemini"],
            ],
            [22 * mm, 45 * mm, W - 67 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Common issues", sty["h2"]))
    story.append(
        bullets(
            [
                "<b>No audio / echo:</b> Use headphones; keep sending silence during pauses.",
                "<b>Engine not ready:</b> Wait for ready (up to ~20–25 s while Gemini connects).",
                "<b>Remote PBX:</b> Use wss:// behind TLS; put only the shared token on the PBX, never the Gemini key.",
                "<b>Wrong language direction:</b> Swap query params a/b or pass tamil vs sinhala to the client.",
                "<b>Quota:</b> Each call ≈ 2 Gemini Live sessions — measure capacity before rollout.",
            ],
            sty,
        )
    )

    # 16
    story.append(Paragraph("16. Security", sty["h1"]))
    story.append(
        bullets(
            [
                "Share only <font face='Courier'>CALL_ENGINE_TOKEN</font> with the PBX; rotate via env.",
                "Keep <font face='Courier'>GEMINI_API_KEY</font> exclusively on the engine host.",
                "Prefer <font face='Courier'>wss://</font> on public networks.",
                "OpenAPI / Swagger is disabled on the call engine (<font face='Courier'>docs_url=None</font>).",
                "Local browser helper <font face='Courier'>/api/local-config</font> exposes the token only to localhost.",
            ],
            sty,
        )
    )

    # 17
    story.append(Paragraph("17. Capacity &amp; Scaling", sty["h1"]))
    story.append(
        Paragraph(
            "Each concurrent call consumes approximately <b>two</b> Gemini Live sessions. "
            "Scale horizontally with multiple engine instances behind a load balancer that "
            "supports WebSocket sticky routing (one socket must stay on one instance). "
            "Size against your Gemini project quota before production.",
            sty["body"],
        )
    )
    story.append(
        table(
            [
                ["Environment", "Typical layout"],
                ["Development", "One uvicorn process on 127.0.0.1:8000; ws:// clients"],
                [
                    "Production",
                    "N engine replicas + TLS reverse proxy (wss://) + PBX farm adapters",
                ],
            ],
            [35 * mm, W - 35 * mm],
            sty,
        )
    )

    # 18
    story.append(Paragraph("18. Project File Map", sty["h1"]))
    story.append(
        table(
            [
                ["Path", "Role"],
                ["call_engine/app.py", "FastAPI WebSocket server (/call) — the engine"],
                ["call_engine/run_all.py", "One-command launcher (menus / --ui)"],
                ["call_engine/minimal_client.py", "~40-line reference mic client"],
                ["call_engine/live_client.py", "Mic demo + auto language detect"],
                ["call_engine/example_client.py", "PCM file smoke test → WAV"],
                ["call_engine/static/index.html", "Optional browser demo UI"],
                ["docs/*.md", "System design, architecture, file structure"],
                [".env / .env.example", "Secrets and model overrides"],
                ["run.bat", "Windows shortcut to the launcher"],
                ["requirements.txt", "Python dependencies"],
            ],
            [55 * mm, W - 55 * mm],
            sty,
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(
        Paragraph(
            "Legacy folders such as <font face='Courier'>backend/</font>, "
            "<font face='Courier'>frontend/</font>, or Docker stacks are older “tires” and are "
            "<b>not</b> required to run or deploy the call-center engine. Treat "
            "<font face='Courier'>call_engine/</font> + <font face='Courier'>docs/</font> + config as the product.",
            sty["body"],
        )
    )
    story.append(PageBreak())

    # 19
    story.append(Paragraph("19. Quick Command Reference", sty["h1"]))
    story.append(
        code_block(
            "# Install\n"
            "python -m pip install -r requirements.txt\n\n"
            "# Configure\n"
            "copy .env.example .env   # set GEMINI_API_KEY and CALL_ENGINE_TOKEN\n\n"
            "# Recommended launcher\n"
            "python -m call_engine.run_all\n"
            "python -m call_engine.run_all sinhala --ui\n\n"
            "# Engine only\n"
            "python -m uvicorn call_engine.app:app --host 127.0.0.1 --port 8000 --ws-max-size 6401\n\n"
            "# Clients\n"
            "python -m call_engine.minimal_client sinhala\n"
            "python -m call_engine.live_client auto\n"
            "python -m call_engine.example_client sample_sinhala.pcm\n\n"
            "# Remote engine URL (PowerShell)\n"
            '$env:CALL_ENGINE_URL = "wss://engine.example.com/call?a=si&b=ta"',
            sty,
        )
    )
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Related design documents", sty["h2"]))
    story.append(
        bullets(
            [
                "docs/SYSTEM_DESIGN.md — goals, protocol, security decisions",
                "docs/ARCHITECTURE.md — diagrams and end-to-end sequences",
                "docs/FILE_STRUCTURE.md — folder ownership",
                "README.md — concise run &amp; verify instructions",
            ],
            sty,
        )
    )
    story.append(Spacer(1, 10 * mm))
    story.append(
        Paragraph(
            "End of manual. For production rollout, validate Gemini quota, TLS termination, "
            "and PBX resampling before connecting live agent traffic.",
            sty["caption"],
        )
    )

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
