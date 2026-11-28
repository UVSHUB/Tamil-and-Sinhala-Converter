"""Speak into a microphone and hear the live translation in headphones."""

import argparse
import asyncio
import io
import json
import os
import wave
from urllib.parse import parse_qs, urlsplit

import sounddevice as sd
from dotenv import dotenv_values
from google import genai
from google.genai import types
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from call_engine.paths import env_file
from call_engine.recording import CallRecorder

DETECTION_TARGET = 3.0  # detect Sinhala/Tamil within ~3 s; both legs already translating
DETECTION_TIMEOUT = 8.0


async def detect_leg(client, pcm, model):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as recording:
        recording.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        recording.writeframes(pcm)
    result = await client.models.generate_content(
        model=model,
        contents=[
            "Identify the dominant spoken language in this audio. Return exactly "
            "si for Sinhala, ta for Tamil, or unknown for other languages or noise.",
            types.Part.from_bytes(data=buffer.getvalue(), mime_type="audio/wav"),
        ],
    )
    return {"si": b"A", "ta": b"B"}.get((result.text or "").strip().lower())


class AutoPlayback:
    def __init__(self, playback):
        self.playback = playback
        self.pending = None
        self.destination = None

    def begin(self):
        self.pending = {b"A": [], b"B": []}
        self.destination = None
        while not self.playback.empty():
            self.playback.get_nowait()

    def select(self, destination):
        self.destination = destination
        if self.pending is not None and destination:
            for audio in self.pending[destination]:
                self.playback.put_nowait(audio)
        self.pending = None

    def receive(self, frame):
        leg, audio = frame[:1], frame[1:]
        if leg == self.destination:
            self.playback.put_nowait(audio)
        elif self.pending is not None and leg in self.pending:
            self.pending[leg].append(audio)


async def send_auto(call, captured, playback, key, model, legs, recorder=None):
    phrase = bytearray()
    started = None
    quiet = voiced = 0
    next_detection = 10
    detection = None
    loop = asyncio.get_running_loop()
    recorder = recorder or CallRecorder(False)

    async def detect(client, pcm, onset):
        try:
            async with asyncio.timeout_at(onset + DETECTION_TIMEOUT):
                return await detect_leg(client, pcm, model)
        except TimeoutError:
            return None

    async with genai.Client(api_key=key).aio as client:
        try:
            while True:
                captured_at, audio = await captured.get()
                samples = memoryview(audio).cast("h")
                speaking = sum(sample * sample for sample in samples) > len(samples) * 250**2
                if detection is not None and detection.done():
                    source = detection.result()
                    detection = None
                    if source:
                        elapsed = loop.time() - started
                        language = "Sinhala" if source == b"A" else "Tamil"
                        target = "Tamil" if source == b"A" else "Sinhala"
                        timing = " (over the 4s target)" if elapsed > DETECTION_TARGET else ""
                        print(f"Detected {language} in {elapsed:.2f}s{timing}. Playing {target}.", flush=True)
                        playback.select(legs[b"B" if source == b"A" else b"A"])
                        phrase.clear()
                if speaking and (started is None or quiet >= 10):
                    if detection is not None:
                        detection.cancel()
                        await asyncio.gather(detection, return_exceptions=True)
                        detection = None
                    playback.begin()
                    started = captured_at
                    phrase.clear()
                    voiced = quiet = 0
                    next_detection = 10
                if started is None:
                    continue
                quiet = 0 if speaking else quiet + 1
                if quiet <= 10:
                    recorder.add_mic(audio)
                    for leg in legs.values():
                        await call.send(leg + audio)
                if playback.pending is None:
                    continue
                if loop.time() >= started + DETECTION_TIMEOUT:
                    playback.select(None)
                    phrase.clear()
                    if voiced >= 4:
                        print("Could not identify Sinhala or Tamil. Try another phrase.", flush=True)
                    continue
                if quiet <= 10:
                    phrase.extend(audio)
                    voiced += int(speaking)
                if detection is None and (
                    voiced >= next_detection or (quiet >= 4 and 4 <= voiced < next_detection
                                                 and next_detection == 10)
                ):
                    detection = asyncio.create_task(detect(client, bytes(phrase), started))
                    next_detection = max(11, voiced + 5)
        finally:
            if detection is not None:
                detection.cancel()
                await asyncio.gather(detection, return_exceptions=True)


async def interpret(language, record=False):
    config = dotenv_values(env_file())
    token = os.getenv("CALL_ENGINE_TOKEN") or config.get("CALL_ENGINE_TOKEN")
    if not token:
        raise RuntimeError("Set CALL_ENGINE_TOKEN in .env")
    url = os.getenv("CALL_ENGINE_URL", "ws://127.0.0.1:8000/call")
    key = os.getenv("GEMINI_API_KEY") or config.get("GEMINI_API_KEY")
    model = os.getenv("LANGUAGE_DETECTION_MODEL", "gemini-3.5-flash-lite")
    if language == "auto" and not key:
        raise RuntimeError("Set GEMINI_API_KEY in .env for the local auto demo")
    query = parse_qs(urlsplit(url).query)
    leg_a = query.get("a", ["si"])[0]
    leg_b = query.get("b", ["ta"])[0]
    if {leg_a, leg_b} != {"si", "ta"}:
        raise RuntimeError("CALL_ENGINE_URL must assign Sinhala and Tamil to different legs")
    legs = {b"A": b"A", b"B": b"B"} if leg_a == "si" else {b"A": b"B", b"B": b"A"}
    source = b"A" if language == "sinhala" else b"B"
    destination = legs[b"B" if source == b"A" else b"A"]
    captured = asyncio.Queue(maxsize=10)
    playback = asyncio.Queue()
    auto = AutoPlayback(playback)
    recorder = CallRecorder(enabled=record)
    loop = asyncio.get_running_loop()

    def enqueue(audio):
        if captured.full():
            captured.get_nowait()
        captured.put_nowait((loop.time(), audio))

    def capture(audio, frames, time_info, status):
        loop.call_soon_threadsafe(enqueue, bytes(audio))

    if recorder.enabled:
        print(f"Recording ON — saving to {recorder.dir}", flush=True)

    try:
        async with connect(url, additional_headers={"Authorization": f"Bearer {token}"}) as call:
            if json.loads(await asyncio.wait_for(call.recv(), 25)) != {"type": "ready"}:
                raise RuntimeError("Engine did not signal readiness")
            with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600,
                                   callback=capture), sd.RawOutputStream(
                samplerate=24000, channels=1, dtype="int16"
            ) as headphones:
                spoken = "Sinhala or Tamil" if language == "auto" else language.title()
                print(f"Live. Speak {spoken} now. Press Ctrl+C to stop.", flush=True)

                async def send():
                    if language == "auto":
                        await send_auto(call, captured, auto, key, model, legs, recorder)
                        return
                    while True:
                        _, audio = await captured.get()
                        recorder.add_mic(audio)
                        await call.send(legs[source] + audio)

                async def receive():
                    async for frame in call:
                        if isinstance(frame, str):
                            msg = json.loads(frame)
                            if msg.get("type") in ("transcription", "translation"):
                                tag = "YOU" if msg["type"] == "transcription" else "TRANSLATION"
                                end = "" if msg.get("finished") else " …"
                                print(f"[{tag} leg {msg.get('leg')}] {msg.get('text', '')}{end}", flush=True)
                                recorder.add_text(
                                    tag, msg.get("leg", "?"), msg.get("text", ""), bool(msg.get("finished"))
                                )
                            continue
                        if not isinstance(frame, bytes):
                            continue
                        if language == "auto":
                            auto.receive(frame)
                        elif frame[:1] == destination:
                            playback.put_nowait(frame[1:])

                async def play():
                    while True:
                        audio = await playback.get()
                        recorder.add_translation(audio)
                        await asyncio.to_thread(headphones.write, audio)

                tasks = [asyncio.create_task(task()) for task in (send, receive, play)]
                try:
                    done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for task in done:
                        task.result()
                finally:
                    for task in tasks:
                        task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        saved = recorder.save()
        if saved:
            print(f"\nRecording saved: {saved}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=("sinhala", "tamil", "auto"))
    parser.add_argument(
        "--record",
        action="store_true",
        help="Save mic + translation WAV and transcript under recordings/",
    )
    args = parser.parse_args()
    try:
        asyncio.run(interpret(args.language, record=args.record))
    except KeyboardInterrupt:
        print("Live demo stopped.")
    except (OSError, RuntimeError, WebSocketException, sd.PortAudioError) as error:
        parser.exit(1, f"{error}\n")