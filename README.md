# SinTam — Sinhala ↔ Tamil call translation engine

Live speech translation for call centers. This repo is the **engine** only. A PBX (or the short Python client) plugs into it over WebSocket.

**Docs:** [File structure](docs/FILE_STRUCTURE.md) · [System design](docs/SYSTEM_DESIGN.md) · [Architecture](docs/ARCHITECTURE.md)

## Layout

```text
sintam.py / run.bat     entry points
call_engine/            engine + clients + browser UI
  app.py                <- backend (Gemini Live)
  minimal_client.py     <- <=40-line connector for sir / PBX
  live_client.py        demo (mic, auto detect, record)
  static/index.html     browser UI
samples/                test PCM
docs/                   design docs + PDFs
scripts/                build .exe / regenerate PDFs
```

## Setup

Python 3.11+. Copy `.env.example` → `.env` and set `GEMINI_API_KEY` and `CALL_ENGINE_TOKEN`.

```powershell
python -m pip install -e ".[demo]"
# or
python -m pip install -r requirements.txt
```

## Use as a Python library

Anyone can install this package and import the backend:

```python
from call_engine import create_app, serve

# Option A — build an app and mount / run it yourself
app = create_app(
    gemini_api_key="YOUR_GEMINI_KEY",
    call_engine_token="SHARED_SECRET",
)
# uvicorn.run(app, host="0.0.0.0", port=8000, ws_max_size=6401)

# Option B — one-liner server
serve(
    host="0.0.0.0",
    port=8000,
    gemini_api_key="YOUR_GEMINI_KEY",
    call_engine_token="SHARED_SECRET",
)
```

Or import the default ASGI app (reads `.env`):

```powershell
uvicorn call_engine:app --host 127.0.0.1 --port 8000 --ws-max-size 6401
```

PBX teams still use the short connector: `call_engine/minimal_client.py`.

## Run (recommended)

```powershell
.\run.bat
# or
python -m call_engine.run_all
```

Menus: Terminal / Frontend → language → record Yes/No.

```powershell
python -m call_engine.run_all sinhala
python -m call_engine.run_all sinhala --ui
python -m call_engine.run_all sinhala --record
```

## Engine only

```powershell
python -m uvicorn call_engine.app:app --host 127.0.0.1 --port 8000 --ws-max-size 6401
```

## Client for sir (<=40 lines)

```text
call_engine/minimal_client.py
```

```powershell
python -m call_engine.minimal_client sinhala
```

## Smoke test

```powershell
python -m call_engine.example_client samples\sample_sinhala.pcm
python -m call_engine.example_client samples\sample_sinhala.pcm --calls 4 --concurrency 2 --output-dir recordings\smoke
```

Pass a second PCM file after the Sinhala file to test translation in both directions.
Both files must be raw 16 kHz mono PCM16 LE. Each call must receive audio on every
expected leg to pass. The client reports readiness time per call and exits with
status 1 if any call fails. Multi-call runs save numbered WAV files.

## Health checks

```powershell
curl.exe -f http://127.0.0.1:8000/health/live
curl.exe -f http://127.0.0.1:8000/health/ready
```

Liveness confirms the HTTP service is responding. Readiness returns HTTP 503
when the Gemini API key or engine token is missing. Both endpoints work with
the UI disabled and require no credentials. Readiness checks local configuration.
Use the smoke client to verify Gemini session setup and translated audio.

## Windows .exe

```powershell
.\scripts\build_exe.bat
```

Handoff folder: `dist\handoff\` (`SinTam.exe` + `.env` beside it).

## PBX protocol (short)

1. `ws(s)://host/call?a=si&b=ta` + `Authorization: Bearer <CALL_ENGINE_TOKEN>`
2. Wait for `{"type":"ready"}`
3. Send `A|B` + PCM16 LE mono @ 16 kHz (<=200 ms)
4. Play replies: first byte = recipient, rest = PCM16 @ 24 kHz
5. Close socket on hang-up

Legacy full-stack code (old backend/frontend/mobile/...) is in `_archive/` if needed — not part of the product.
