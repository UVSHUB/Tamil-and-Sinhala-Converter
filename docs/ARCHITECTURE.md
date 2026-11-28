# System Architecture

## 1. High-level view

SinTam **call_engine** sits between the call-center PBX (or a demo client) and Google Gemini Live. It does not own SIP; it only translates speech.

```mermaid
flowchart LR
  subgraph Tires["Tires (connectors)"]
    PBX["PBX adapter"]
    Term["minimal / live client"]
    UI["Browser index.html"]
    EXE["SinTam.exe launcher"]
  end

  subgraph Engine["SinTam ENGINE"]
    CE["call_engine.app\nFastAPI /call"]
  end

  subgraph Cloud["Google"]
    G1["Gemini Live\nA → target B"]
    G2["Gemini Live\nB → target A"]
  end

  PBX -->|"WSS /call + Bearer + PCM"| CE
  Term -->|"WS /call + Bearer + PCM"| CE
  UI -->|"WS /call + token query + PCM"| CE
  EXE -.->|"starts engine + opens tire"| Term
  EXE -.->|"starts engine + opens browser"| UI
  CE --> G1
  CE --> G2
  G1 -->|"translated PCM"| CE
  G2 -->|"translated PCM"| CE
  CE -->|"recipient tag + PCM"| PBX
  CE -->|"recipient tag + PCM"| Term
  CE -->|"recipient tag + PCM"| UI
```

**Car analogy:** PBX / demos = tires; `call_engine.app` = engine block; Gemini = fuel/power.

## 2. Deployment architecture

```mermaid
flowchart TB
  subgraph Dev["Development"]
    R["run.bat / python -m call_engine.run_all"]
    U["uvicorn :8000"]
    C["terminal client or browser"]
    R --> U
    R --> C
    C --> U
  end

  subgraph Exe["Windows handoff"]
    X["SinTam.exe"]
    ENV[".env beside exe"]
    X --> ENV
    X -->|"--serve-engine"| U2["embedded uvicorn"]
    X -->|"browser or --client"| C2["UI / mic client"]
  end

  subgraph Prod["Production call center"]
    PBX2["Asterisk / FreeSWITCH"]
    AD["PBX WebSocket adapter"]
    ENG["N × call_engine behind WSS proxy"]
    PBX2 --> AD --> ENG
    ENG -->|"HTTPS/WSS"| GEM["Gemini Live API"]
  end
```

## 3. Internal engine architecture

One WebSocket connection = one call = two Live sessions.

```mermaid
flowchart TB
  WS["WebSocket /call"]
  AUTH["Bearer / token check"]
  OPEN["Open Gemini sessions\nleg A→lang b, leg B→lang a"]
  READY["send ready"]
  IN["forward_input\nA/B + 16 kHz PCM → session"]
  OUTA["forward_output A→B\n24 kHz PCM + text JSON"]
  OUTB["forward_output B→A\n24 kHz PCM + text JSON"]
  LOCK["send_lock"]

  WS --> AUTH --> OPEN --> READY
  READY --> IN
  READY --> OUTA
  READY --> OUTB
  OUTA --> LOCK
  OUTB --> LOCK
  LOCK --> WS
```

| Module | File | Role |
|--------|------|------|
| Paths | `call_engine/paths.py` | `.env`, static, recordings for Python + `.exe` |
| Server | `call_engine/app.py` | Auth, session pair, relay, serve UI |
| Launcher | `call_engine/run_all.py` | Menus; spawns engine + client |
| Entry | `sintam.py` | `.exe` / `--serve-engine` / `--client` |
| Minimal client | `call_engine/minimal_client.py` | Reference tire (~40 lines) |
| File test | `call_engine/example_client.py` | Offline PCM smoke test |
| Live / auto | `call_engine/live_client.py` | Mic + ~3 s language detect |
| Recording | `call_engine/recording.py` | Optional local WAV + transcript |
| UI | `call_engine/static/index.html` | Browser tire |
| Samples | `samples/` | Demo PCM fixtures |
| Tooling | `scripts/` | `.exe` + PDF builders (not runtime) |

## 4. How files call each other (sequence)

### 4.1 Launcher → engine → client

```mermaid
sequenceDiagram
  participant User
  participant Run as run_all / SinTam.exe
  participant Eng as app.py (uvicorn)
  participant Cli as minimal_client / browser
  participant Gem as Gemini Live

  User->>Run: pick Terminal/Frontend, language, record?
  Run->>Eng: start subprocess (uvicorn or --serve-engine)
  Eng->>Eng: load .env via paths.py
  Eng->>Gem: open 2 Live sessions
  Run->>Cli: start client OR open browser
  Cli->>Eng: WS /call + auth
  Eng-->>Cli: {"type":"ready"}
  loop Streaming
    Cli->>Eng: A|B + PCM16@16kHz
    Eng->>Gem: send_realtime_input
    Gem-->>Eng: translated PCM@24kHz + text
    Eng-->>Cli: recipient + PCM / JSON text
  end
  Cli->>Eng: close socket
  Eng->>Gem: release sessions
```

### 4.2 Inside `app.py` per call

```mermaid
sequenceDiagram
  participant PBX as Client / PBX
  participant E as call_engine.app
  participant GA as Gemini session A
  participant GB as Gemini session B

  PBX->>E: Connect /call?a=si&b=ta + Bearer
  E->>GA: live.connect target=ta
  E->>GB: live.connect target=si
  E-->>PBX: {"type":"ready"}

  loop Real-time audio
    PBX->>E: binary A + PCM16@16kHz
    E->>GA: send_realtime_input
    GA-->>E: translated PCM@24kHz
    E-->>PBX: binary B + PCM
    PBX->>E: binary B + PCM16@16kHz
    E->>GB: send_realtime_input
    GB-->>E: translated PCM@24kHz
    E-->>PBX: binary A + PCM
  end

  PBX->>E: close socket
  E->>GA: release
  E->>GB: release
```

## 5. Audio pipeline

```mermaid
flowchart LR
  MIC["Caller mic\nany rate"] --> RS1["Resample\n→ 16 kHz mono PCM16"]
  RS1 --> TAG["Prefix leg byte\nA or B"]
  TAG --> CE["call_engine.app"]
  CE --> GEM["Gemini Live translate"]
  GEM --> CE2["call_engine.app"]
  CE2 --> TAG2["Prefix recipient\nA or B"]
  TAG2 --> RS2["Resample\n24 kHz → playback"]
  RS2 --> SPK["Other caller speaker"]
```

Constraints (engine):

- Max payload ≈ 200 ms (`6400` PCM bytes + 1 leg byte).
- Odd length required (1 tag + even PCM).
- Pace packets in real time; keep sending silence on pauses.
- Start uvicorn with `--ws-max-size 6401`.

## 6. File-to-file dependency map

```text
sintam.py
  ├── call_engine.run_all          (default)
  ├── uvicorn → call_engine.app    (--serve-engine)
  ├── call_engine.minimal_client   (--client minimal)
  └── call_engine.live_client      (--client live)

call_engine.run_all
  ├── paths.is_frozen / project_root
  ├── subprocess → uvicorn app  OR  sintam --serve-engine
  └── subprocess → minimal/live  OR  sintam --client
                 OR webbrowser → http://…/ (index.html)

call_engine.app
  ├── paths.env_file / static_dir
  ├── google.genai (2× Live)
  └── FileResponse → static/index.html

call_engine.minimal_client
  ├── paths.env_file
  ├── recording.CallRecorder
  └── websockets → app /call

call_engine.live_client
  ├── paths.env_file
  ├── recording.CallRecorder
  ├── websockets → app /call
  └── google.genai (detect only, auto mode)

call_engine.example_client
  ├── paths.env_file
  └── websockets → app /call

call_engine.recording
  └── paths.recordings_dir

call_engine.static.index.html
  └── browser WebSocket → app /call
      (+ optional in-browser WAV download)
```

## 7. Language detection architecture (optional)

```mermaid
flowchart TB
  START["Engine ready — both sessions open"]
  STREAM["Stream mic to A and B immediately"]
  DETECT["Detect si/ta within ~3 s"]
  PLAY["Play only opposite-language audio"]

  START --> STREAM --> DETECT --> PLAY
  STREAM -.->|"no delay — translation already running"| PLAY
```

## 8. Trust & config boundaries

```mermaid
flowchart LR
  subgraph PBX_Side["PBX / client host"]
    T1["CALL_ENGINE_TOKEN\n(shared secret only)"]
  end
  subgraph Engine_Side["Engine host / .exe folder"]
    T2["CALL_ENGINE_TOKEN"]
    K["GEMINI_API_KEY"]
    M["SIMULTANEOUS_MODEL"]
  end
  PBX_Side -->|"Authorization Bearer"| Engine_Side
  Engine_Side -->|"API key"| Gemini["Gemini API"]
```

## 9. Logical vs physical

| Layer | What |
|-------|------|
| **Logical** | Call = one WS + two translate directions |
| **Physical (dev)** | One Python process tree via `run_all` |
| **Physical (exe)** | `SinTam.exe` spawns child `--serve-engine` / `--client` |
| **Physical (prod)** | N engine replicas + WSS proxy + PBX farm |

## 10. See also

- [SYSTEM_DESIGN.md](./SYSTEM_DESIGN.md) — goals, protocol, security  
- [FILE_STRUCTURE.md](./FILE_STRUCTURE.md) — folders + call graph  
- [../README.md](../README.md) — run, verify, `.exe` handoff  
