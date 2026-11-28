# SinTam Backend Integration Guide

Think of SinTam as the engine and your application as the car. Your application handles the call, captures each person’s audio, and plays the translated audio to the right listener. SinTam takes the audio streams and uses Gemini Live to translate in both directions. The WebSocket is the connection between your application and the engine.

```mermaid
flowchart LR
    A["Caller A · Sinhala"] <-->|Audio| C["Your app or PBX adapter"]
    B["Caller B · Tamil"] <-->|Audio| C
    C <-->|WebSocket| E["SinTam call engine"]
    E <-->|Two live sessions per call| G["Gemini Live"]
```

| Your project | How to connect |
| --- | --- |
| Python app with FastAPI or Starlette | Install `sintam-call-engine` and mount the app returned by `create_app()`. |
| Node.js, .NET, mobile app, or PBX | Run SinTam as a separate service and connect over WebSocket. |
| Python app that only needs to consume translations | Connect to the service using a Python WebSocket client. The caller can run on a different machine. |

## 1. Install the engine

Use Python 3.11 or later. From the environment that will run SinTam, install from a local checkout. Replace the example path with the actual checkout path.

```powershell
python -m pip install "D:\projects\Tamil-and-Sinhala-Converter"
```

For development on both projects, add `-e` to that command so changes to the checkout are picked up without reinstalling. For a versioned handoff, build a wheel from the SinTam repo and give the receiving project the wheel from `dist`.

```powershell
python -m pip wheel --no-deps . --wheel-dir dist
# Run in the receiving project's Python environment after copying the wheel.
python -m pip install ".\sintam_call_engine-1.0.0-py3-none-any.whl"
```

The distribution is named `sintam-call-engine` and the Python import is `call_engine`. The core package has everything needed to host the engine. The optional `demo` extra adds microphone and speaker support for the bundled demo.

## 2. Configure the engine

| Setting | Where it goes | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Engine host | Authenticates the engine to Gemini Live. Keep this key on the server. |
| `CALL_ENGINE_TOKEN` | Engine host and trusted connector | Shared secret the connector sends when it opens a call. A blank token prevents connections. |
| `SIMULTANEOUS_MODEL` | Engine host, optional | Overrides the engine’s configured Gemini Live translation model. |

Set these in the server process environment using your deployment’s secret mechanism. For a standalone run from the checkout, you can copy [`.env.example`](../.env.example) to `.env` in the SinTam repo root. The engine resolves this location relative to the installed package or checkout. A separate host project’s `.env` can be loaded by that project, or supplied to Uvicorn with `--env-file .env`.

## 3. Mount SinTam in a Python application

In the receiving project, add the mount to the FastAPI application that already hosts your routes. For a small standalone example, save this as `main.py`.

```python
import os

from fastapi import FastAPI
from call_engine import create_app

app = FastAPI()
engine = create_app(
    gemini_api_key=os.environ["GEMINI_API_KEY"],
    call_engine_token=os.environ["CALL_ENGINE_TOKEN"],
    serve_ui=False,
    load_env_file=False,
)
app.mount("/sintam", engine)
```

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --ws-max-size 6401
```

Connect to `ws://127.0.0.1:8000/sintam/call?a=si&b=ta`. Your app and SinTam share the same server process. The imported library provides an ASGI application factory. Audio goes through its WebSocket route, so client code uses the same protocol whether the engine is mounted or deployed separately.

## 4. Run SinTam as a separate service

From the engine’s Python environment, with the server settings available, run the package’s blocking `serve()` entry point. It starts Uvicorn with the engine’s 6,401-byte incoming message limit.

```powershell
python -c "from call_engine import serve; serve(host='127.0.0.1', port=8000, serve_ui=False, load_env_file=False)"
```

Connect to `ws://127.0.0.1:8000/call?a=si&b=ta` from the same machine. For a remote connector, place the engine behind a TLS endpoint that forwards WebSocket upgrades and connect using `wss://` and the deployed host name. A server-side connector sends `Authorization: Bearer <CALL_ENGINE_TOKEN>` on the handshake. Browser WebSockets can use the engine’s `token` query parameter. For a browser-facing product, a gateway can authenticate the user and keep the shared engine token on the server.

## 5. Send audio and route the replies

Open one WebSocket per two-person call. With `a=si&b=ta`, caller A speaks Sinhala and caller B speaks Tamil. Swap the language codes if caller A speaks Tamil. Wait for the text message `{"type":"ready"}` before sending audio.

| Direction | Binary WebSocket message |
| --- | --- |
| App → engine | One ASCII byte, `A` or `B`, identifying the speaker, followed by raw signed PCM16 little-endian mono audio at 16 kHz. The audio payload must be an even number of bytes from 2 through 6,400. A 20 ms chunk is 640 audio bytes plus the prefix. |
| Engine → app | One ASCII byte identifying the **recipient**, followed by translated PCM audio. Strip the byte and play the payload as mono PCM16 at 24 kHz, as the bundled clients do. |

For example, send `b"A" + sinhala_pcm` and route the reply starting with `b"B"` to caller B. Audio from B follows the reverse path. A PBX adapter must decode its media codec, resample incoming audio to 16 kHz, and encode or resample the translated audio to the format used by its playback channel. Send chunks at the capture rate and read responses concurrently so both call legs can keep flowing.

Text messages may also carry `transcription` and `translation` events with `leg`, `text`, and `finished` fields. Transcriptions identify the source speaker and translations identify the recipient. Close the socket when either caller hangs up or when the call ends.

## 6. Verify the connection with the bundled sample

From the SinTam checkout, set the connector’s token to match the server and point the connector at the correct route. For a mounted engine, use `/sintam/call` in the URL.

```powershell
$env:CALL_ENGINE_URL = 'ws://127.0.0.1:8000/call?a=si&b=ta'
python -m call_engine.example_client .\samples\sample_sinhala.pcm
```

A successful run writes `to_B.wav` in the working directory. Play it to check that caller B receives the Tamil translation. To try both directions, pass a second raw 16 kHz PCM16 mono file containing Tamil speech and check both `to_A.wav` and `to_B.wav`.

| Symptom | Check |
| --- | --- |
| WebSocket handshake rejected | Check the route, its mount prefix, and the bearer token. A rejected token may appear as HTTP 403. |
| Socket closes with code `1008` after connecting | Use `si` and `ta`, one on each leg. |
| Socket closes with code `1003` | Check that you sent a binary message with an `A` or `B` prefix and correctly sized raw PCM. An oversized message may be rejected by the WebSocket server first. |
| Socket closes with code `1011` | Check the engine logs, Gemini key, model access, and network connectivity from the engine host. |
| Translated audio sounds too fast or too slow | Check the 24 kHz playback rate and any resampling in the connector. |

See the [engine implementation](../call_engine/app.py), [PCM file connector](../call_engine/example_client.py), and [microphone connector](../call_engine/minimal_client.py) for working reference code.
