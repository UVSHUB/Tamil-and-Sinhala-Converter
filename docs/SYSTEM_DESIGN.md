# System Design

## 1. Purpose

Deliver **live call translation** between **Sinhala** and **Tamil** for a call center.

- Agent and customer can speak at the same time.
- First translated audio starts while the person is still talking (simultaneous).
- Optional: detect Sinhala vs Tamil within **~3 seconds** without delaying the translation stream.
- Optional: record mic + translation on the **client** (terminal or browser) before/after a call.
- PBX (SIP, dialplan, call legs) is **outside** this system; this project supplies only the translation **engine**.

## 2. Design metaphor (engine vs tires)

| Part | Meaning | In this project |
|------|---------|-----------------|
| **Engine** | Does the hard work; reusable everywhere | `call_engine/app.py` + Gemini Live |
| **Tires** | Fit a specific vehicle | PBX adapter, `minimal_client`, web UI, `.exe` launcher |
| **Chassis / roads** | Call transport | SIP / RTP owned by the PBX team |

Sir’s requirement: ship the **engine** that fits every PBX — not a full web “car.”  
Hand-over options: running engine + short Python connector, and/or `SinTam.exe` for demos.

## 3. Goals & non-goals

### Goals

1. One WebSocket per active call.
2. Two independent Gemini Live translate sessions (leg A → B language, leg B → A language).
3. Bidirectional, low-latency PCM streaming.
4. Auth via shared Bearer token (`CALL_ENGINE_TOKEN`).
5. Gemini API key stays on the engine (never in the PBX).
6. Simple Python client examples so any integrator can copy the protocol.
7. Optional local call recording (chosen before start).
8. Optional single-file Windows `.exe` for demos.

### Non-goals

- SIP / Asterisk configuration (PBX team).
- Agent desktop UI, CRM, recording storage in the cloud.
- Multi-tenant billing UI.
- Server-side mandatory recording (recording is a client tire feature).

## 4. Components

```text
┌─────────────────┐     WebSocket /call      ┌──────────────────┐     Gemini Live     ┌─────────────┐
│  PBX adapter    │ ───────────────────────► │  call_engine     │ ─────────────────► │  Gemini     │
│  OR demo client │ ◄─────────────────────── │  app.py          │ ◄───────────────── │  translate  │
│  OR browser UI  │   tagged PCM (A/B)       │                  │   audio both ways  │  model      │
└─────────────────┘                          └──────────────────┘                    └─────────────┘
```

| Component | Responsibility |
|-----------|----------------|
| **PBX adapter / clients** | Open `/call`, tag each caller’s mic as `A` or `B`, play returned audio, hang up → close socket |
| **call_engine.app** | Auth, open two Live sessions, relay PCM, serve demo UI |
| **Gemini Live** | ASR + translate + TTS in one streaming session per direction |
| **run_all / sintam.exe** | Launch engine + pick tire (terminal / frontend) |
| **recording.py / browser** | Optional local save of mic + translation |

## 5. Protocol design

### Connection

- URL: `ws(s)://<host>/call?a=si&b=ta` (swap if languages reversed)
- Header: `Authorization: Bearer <CALL_ENGINE_TOKEN>`
- Browser tire may use `?token=` (WebSocket cannot set Authorization)
- Wait for `{"type":"ready"}` before sending audio

### Audio frames

| Direction | Format |
|-----------|--------|
| Client → engine | 1 byte leg (`A` or `B`) + PCM16 LE mono **16 kHz**, ≤ 200 ms per message |
| Engine → client | 1 byte **recipient** (`A` or `B`) + PCM16 LE mono **24 kHz** |

### Text messages (engine → client)

| `type` | Meaning |
|--------|---------|
| `ready` | Both Gemini sessions open |
| `transcription` | ASR text for a leg |
| `translation` | Translated text for destination leg |

### Call lifecycle

1. Client/PBX opens WebSocket → receives `ready`.
2. Stream both legs in real time (including silence during pauses).
3. Play only frames tagged for that caller.
4. Hang-up → close socket → engine drops both Gemini sessions.

### Error codes

| Code | Meaning |
|------|---------|
| 1008 | Bad auth or invalid `a`/`b` languages |
| 1003 | Invalid audio frame |
| 1011 | Upstream / Gemini failure or missing key |

## 6. Language detection (optional tire)

When the PBX already knows “agent = Sinhala, customer = Tamil,” set `a`/`b` and skip detection.

When the speaker language is unknown (e.g. `live_client auto`):

1. Open the engine with both sessions immediately (`ready` → translate with **no delay**).
2. Stream audio into both legs in parallel.
3. Run a short Gemini detect (~**3 s** target) on early speech.
4. Play only the output for the opposite language.

Detection chooses **which audio to play**; it does not wait to start the engine.

## 7. Call recording (optional tire)

- Asked **before** the call (launcher menu, CLI `--record`, or frontend Yes/No).
- Implemented on the **client**, not inside Gemini.
- Terminal: `recordings/call_YYYYMMDD_HHMMSS/` → `mic.wav`, `translation.wav`, `transcript.txt`
- Browser: downloads the same kinds of files on Stop.

## 8. Security design

- Shared secret token between PBX and engine (rotate via env).
- Gemini key only on the engine host.
- Prefer `wss://` on the public network.
- No OpenAPI surface on the call engine (`docs_url=None`).
- `/api/local-config` returns the token only to localhost (browser demo).

## 9. Capacity & scaling

- Each call ≈ **2** Gemini Live sessions.
- Scale horizontally: multiple engine instances behind a load balancer that supports WebSocket sticky routes.
- Size quota against Gemini project limits before production rollout.

## 10. Quality attributes

| Attribute | Approach |
|-----------|----------|
| Latency | Simultaneous translate model; real-time pacing; no chunked TTS queue |
| Reliability | One failed Gemini stream closes the call (1011); PBX reconnects = new call |
| Simplicity | Single Python service; protocol small enough for a short client |
| Portability | Any language with WebSockets can be a tire; optional `.exe` for Windows demos |

## 11. Repository layout (summary)

Standard layout: `call_engine/` (product) · `docs/` · `samples/` · `scripts/` · root entry (`sintam.py`, `run.bat`).  
Legacy full-stack trees are under `_archive/` (not product). See [FILE_STRUCTURE.md](./FILE_STRUCTURE.md).

## 12. Related docs

- [FILE_STRUCTURE.md](./FILE_STRUCTURE.md) — folders and **how files call each other**
- [ARCHITECTURE.md](./ARCHITECTURE.md) — diagrams and end-to-end flows
