"""SinTam call translation engine — FastAPI WebSocket backend (importable library)."""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
from contextlib import AsyncExitStack

from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from google import genai
from google.genai import types

from call_engine.paths import env_file, static_dir

logger = logging.getLogger(__name__)
OTHER_LEG = {b"A": b"B", b"B": b"A"}
LANGUAGES = {"si", "ta"}
MAX_PCM_BYTES = 6400
DEFAULT_MODEL = "gemini-3.5-live-translate-preview"


class InvalidAudioFrame(Exception):
    """The client sent a frame outside the audio protocol."""


def create_app(
    *,
    gemini_api_key: str | None = None,
    call_engine_token: str | None = None,
    simultaneous_model: str | None = None,
    serve_ui: bool = True,
    load_env_file: bool = True,
) -> FastAPI:
    """
    Build a SinTam call-engine FastAPI app.

    Usage::

        from call_engine import create_app
        import uvicorn

        app = create_app(
            gemini_api_key="...",
            call_engine_token="shared-secret",
        )
        uvicorn.run(app, host="0.0.0.0", port=8000, ws_max_size=6401)

    Missing kwargs fall back to environment / ``.env``
    (``GEMINI_API_KEY``, ``CALL_ENGINE_TOKEN``, ``SIMULTANEOUS_MODEL``).
    """
    if load_env_file:
        load_dotenv(env_file())

    api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    token = call_engine_token or os.getenv("CALL_ENGINE_TOKEN", "")
    model = simultaneous_model or os.getenv("SIMULTANEOUS_MODEL", DEFAULT_MODEL)

    application = FastAPI(
        title="SinTam Call Engine",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    application.state.gemini_api_key = api_key
    application.state.call_engine_token = token
    application.state.simultaneous_model = model
    application.state.serve_ui = serve_ui
    application.state.static_dir = static_dir()

    @application.get("/health/live")
    async def liveness():
        return {"status": "alive"}

    @application.get("/health/ready")
    async def readiness():
        checks = {
            "call_engine_token": bool(application.state.call_engine_token.strip()),
            "gemini_api_key": bool(application.state.gemini_api_key.strip()),
        }
        ready = all(checks.values())
        return JSONResponse(
            {"status": "ready" if ready else "unready", "checks": checks},
            status_code=200 if ready else 503,
        )

    if serve_ui:

        @application.get("/")
        async def ui():
            return FileResponse(application.state.static_dir / "index.html")

        @application.get("/api/local-config")
        async def local_config(request: Request):
            """Browser demo helper: expose token only to localhost clients."""
            client = request.client.host if request.client else ""
            if client not in {"127.0.0.1", "::1", "localhost", "testclient"}:
                return {"token": None, "error": "local only"}
            return {"token": request.app.state.call_engine_token or ""}

    @application.websocket("/call")
    async def call(
        socket: WebSocket,
        a: str = "si",
        b: str = "ta",
        token: str | None = None,
    ):
        await _handle_call(socket, a=a, b=b, query_token=token)

    return application


async def forward_input(socket, sessions):
    while True:
        message = await socket.receive()
        if message["type"] == "websocket.disconnect":
            return
        frame = message.get("bytes")
        if (
            not frame
            or frame[:1] not in OTHER_LEG
            or not 3 <= len(frame) <= MAX_PCM_BYTES + 1
            or len(frame) % 2 != 1
        ):
            raise InvalidAudioFrame
        await sessions[frame[:1]].send_realtime_input(
            audio=types.Blob(data=frame[1:], mime_type="audio/pcm;rate=16000")
        )


async def _send_text(socket, send_lock, msg):
    async with send_lock:
        await socket.send_json(msg)


async def forward_output(socket, session, source_leg, destination, send_lock):
    while True:
        received = False
        async for response in session.receive():
            received = True
            content = response.server_content
            if not content:
                continue
            for attr, kind in (
                ("interim_input_transcription", "transcription"),
                ("input_transcription", "transcription"),
                ("output_transcription", "translation"),
            ):
                piece = getattr(content, attr, None)
                if piece and piece.text:
                    leg = source_leg if kind == "transcription" else destination
                    await _send_text(
                        socket,
                        send_lock,
                        {
                            "type": kind,
                            "leg": leg.decode(),
                            "text": piece.text,
                            "finished": bool(piece.finished),
                        },
                    )
            if content.model_turn:
                for part in content.model_turn.parts or []:
                    if part.inline_data and part.inline_data.data:
                        async with send_lock:
                            await socket.send_bytes(destination + part.inline_data.data)
                    elif part.text:
                        await _send_text(
                            socket,
                            send_lock,
                            {
                                "type": "translation",
                                "leg": destination.decode(),
                                "text": part.text,
                                "finished": True,
                            },
                        )
        if not received:
            raise ConnectionError("Gemini Live closed its audio stream")


async def relay_call(socket, sessions):
    send_lock = asyncio.Lock()
    tasks = [asyncio.create_task(forward_input(socket, sessions))]
    tasks.extend(
        asyncio.create_task(
            forward_output(socket, session, leg, OTHER_LEG[leg], send_lock)
        )
        for leg, session in sessions.items()
    )
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _authorized(socket: WebSocket, query_token: str | None) -> bool:
    token = socket.app.state.call_engine_token or ""
    if not token:
        return False
    header = socket.headers.get("authorization", "")
    if secrets.compare_digest(header.encode(), f"Bearer {token}".encode()):
        return True
    # Browsers cannot set Authorization on WebSocket — allow ?token= for the UI tire.
    return bool(query_token) and secrets.compare_digest(query_token.encode(), token.encode())


async def _handle_call(
    socket: WebSocket,
    *,
    a: str,
    b: str,
    query_token: str | None,
) -> None:
    if not _authorized(socket, query_token):
        await socket.close(code=1008)
        return
    await socket.accept()
    if {a, b} != LANGUAGES:
        await socket.close(code=1008, reason="Use si and ta on different legs")
        return

    key = socket.app.state.gemini_api_key or ""
    if not key:
        await socket.close(code=1011, reason="Translation engine is unconfigured")
        return
    model = socket.app.state.simultaneous_model or DEFAULT_MODEL
    try:
        async with genai.Client(api_key=key).aio as client, AsyncExitStack() as stack:
            sessions = {}
            async with asyncio.timeout(20):
                for leg, target in ((b"A", b), (b"B", a)):
                    config = types.LiveConnectConfig(
                        response_modalities=["AUDIO"],
                        input_audio_transcription=types.AudioTranscriptionConfig(),
                        output_audio_transcription=types.AudioTranscriptionConfig(),
                        translation_config=types.TranslationConfig(
                            target_language_code=target, echo_target_language=False
                        ),
                    )
                    sessions[leg] = await stack.enter_async_context(
                        client.live.connect(model=model, config=config)
                    )
            await socket.send_json({"type": "ready"})
            await relay_call(socket, sessions)
    except InvalidAudioFrame:
        await socket.close(code=1003, reason="Expected a leg byte and PCM16 audio")
    except WebSocketDisconnect:
        return
    except Exception:
        logger.exception("Call translation failed")
        try:
            await socket.close(code=1011, reason="Translation stream failed")
        except (WebSocketDisconnect, RuntimeError):
            pass


def serve(
    host: str = "127.0.0.1",
    port: int = 8000,
    **create_app_kwargs,
) -> None:
    """Create the app and run uvicorn (blocking)."""
    import uvicorn

    application = create_app(**create_app_kwargs)
    uvicorn.run(application, host=host, port=port, ws_max_size=6401, log_level="info")


# Default ASGI app for: uvicorn call_engine.app:app
app = create_app()
