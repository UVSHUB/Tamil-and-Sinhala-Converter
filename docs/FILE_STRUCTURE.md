# Standard File Structure & Call Graph

SinTam uses a **single-package product layout**. Only `call_engine/` is the shipping product. Legacy full-stack code lives in `_archive/` (gitignored) and is not part of the engine.

## 1. Canonical layout

```text
Tamil-and-Sinhala-Converter/
│
├── README.md
├── requirements.txt
├── .env.example                 # GEMINI_API_KEY, CALL_ENGINE_TOKEN, SIMULTANEOUS_MODEL
├── .env                         # local secrets (gitignored)
├── .gitignore
│
├── sintam.py                    # entry for Python / .exe
├── run.bat                      # Windows launcher → call_engine.run_all
│
├── call_engine/                 # PRODUCT
│   ├── __init__.py
│   ├── paths.py                 # .env / static / recordings (dev + .exe)
│   ├── app.py                   # ENGINE — FastAPI WebSocket /call
│   ├── run_all.py               # menus: mode → language → record
│   ├── recording.py             # optional WAV saver (demo)
│   ├── minimal_client.py        # ≤40-line PBX connector (hand to sir)
│   ├── live_client.py           # mic demo + auto detect + record
│   ├── example_client.py        # PCM smoke test
│   └── static/index.html        # browser UI
│
├── samples/sample_sinhala.pcm
├── recordings/.gitkeep          # runtime output (gitignored)
│
├── docs/
│   ├── SYSTEM_DESIGN.md
│   ├── ARCHITECTURE.md
│   ├── FILE_STRUCTURE.md
│   └── *.pdf                    # optional generated manuals
│
└── scripts/
    ├── build_exe.bat
    ├── SinTam.spec
    ├── build_design_docs_pdf.py
    └── build_sintam_manual.py
```

## 2. Ordering convention

| Order | Location | Contains |
|------:|----------|----------|
| 1 | repo root | entry + config only |
| 2 | `call_engine/` | all runtime code + UI |
| 3 | `samples/` | input fixtures |
| 4 | `docs/` | design docs |
| 5 | `scripts/` | build tooling (not imported by engine) |
| 6 | `recordings/` | runtime output |

## 3. How files call each other

```text
run.bat / sintam.py
  └─► call_engine.run_all
         ├─► uvicorn call_engine.app:app     (ENGINE)
         └─► live_client  OR  browser → index.html → WS /call

minimal_client.py  ──WebSocket──►  app.py  ──►  Gemini Live ×2
live_client.py     ──WebSocket──►  app.py
example_client.py  ──WebSocket──►  app.py
index.html         ──WebSocket──►  app.py

app.py / clients / recording  →  paths.py  (.env, static, recordings)
```

## 4. Library import

Installable package (`pyproject.toml` → `sintam-call-engine`):

```python
from call_engine import create_app, serve, app
```

| Export | Purpose |
|--------|---------|
| `create_app(...)` | Build FastAPI engine with keys in code or env |
| `serve(...)` | Run uvicorn with that app |
| `app` | Default ASGI instance (`uvicorn call_engine:app`) |

## 5. Hand-over

| Give sir | Path |
|----------|------|
| Engine lib | `pip install -e .` then `from call_engine import create_app` |
| Short client | `call_engine/minimal_client.py` |
| Secrets template | `.env.example` |

## 6. Not product

`_archive/` — old backend, frontend, mobile, docker, src, root scripts/docs. Safe to delete after you confirm you do not need them.
