"""Smoke-test one or more calls using raw 16 kHz mono PCM16 LE recordings."""

import argparse
import asyncio
import json
import os
import time
import wave
from pathlib import Path

from dotenv import dotenv_values
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from call_engine.paths import env_file

FRAME_BYTES = 3200
FRAME_SECONDS = 0.1
OTHER_LEG = {b"A": b"B", b"B": b"A"}


async def test_call(url, headers, inputs, tail_seconds, timeout):
    outputs = {OTHER_LEG[leg]: bytearray() for leg in inputs}
    started = time.monotonic()
    async with asyncio.timeout(timeout), connect(url, additional_headers=headers) as call:
        message = await asyncio.wait_for(call.recv(), 25)
        if not isinstance(message, str) or json.loads(message) != {"type": "ready"}:
            raise RuntimeError("Engine did not signal readiness")
        ready_seconds = time.monotonic() - started

        async def send():
            audio_bytes = max(map(len, inputs.values()))
            tail_frames = round(tail_seconds / FRAME_SECONDS)
            for offset in range(0, audio_bytes + tail_frames * FRAME_BYTES, FRAME_BYTES):
                for leg, audio in inputs.items():
                    chunk = audio[offset:offset + FRAME_BYTES]
                    await call.send(leg + chunk.ljust(FRAME_BYTES, b"\0"))
                await asyncio.sleep(FRAME_SECONDS)

        async def receive():
            async for frame in call:
                if isinstance(frame, bytes) and frame[:1] in outputs:
                    if len(frame) < 3 or len(frame) % 2 != 1:
                        raise RuntimeError("Engine returned malformed PCM16 audio")
                    outputs[frame[:1]].extend(frame[1:])

        sender = asyncio.create_task(send())
        receiver = asyncio.create_task(receive())
        try:
            await asyncio.wait((sender, receiver), return_when=asyncio.FIRST_COMPLETED)
            if receiver.done():
                receiver.result()
                raise RuntimeError("Engine closed the call before streaming finished")
            await sender
            await call.close()
            await receiver
        finally:
            for task in (sender, receiver):
                task.cancel()
            await asyncio.gather(sender, receiver, return_exceptions=True)

    missing = [leg.decode() for leg, audio in outputs.items() if not audio]
    if missing:
        raise RuntimeError(f"No translated audio for leg(s) {', '.join(missing)}")
    return ready_seconds, outputs


async def main(sinhala, tamil=None, *, calls=1, concurrency=1, tail_seconds=5,
               timeout=None, output_dir=Path(".")):
    inputs = {}
    for leg, path in ((b"A", sinhala), (b"B", tamil)):
        if path is not None:
            audio = path.read_bytes()
            if not audio or len(audio) % 2:
                raise RuntimeError(f"{path} must contain nonempty, sample-aligned PCM16 audio")
            inputs[leg] = audio
    token = os.getenv("CALL_ENGINE_TOKEN") or dotenv_values(env_file()).get("CALL_ENGINE_TOKEN")
    if not token:
        raise RuntimeError("Set CALL_ENGINE_TOKEN in .env or the process environment")
    headers = {"Authorization": f"Bearer {token}"}
    url = os.getenv("CALL_ENGINE_URL", "ws://127.0.0.1:8000/call?a=si&b=ta")
    if timeout is None:
        timeout = 40 + max(map(len, inputs.values())) / 32000 + tail_seconds
    output_dir.mkdir(parents=True, exist_ok=True)
    call_numbers = iter(range(1, calls + 1))

    async def worker():
        passed = 0
        for number in call_numbers:
            try:
                ready_seconds, outputs = await test_call(url, headers, inputs, tail_seconds, timeout)
                saved = []
                for leg, audio in outputs.items():
                    prefix = f"call_{number:03d}_" if calls > 1 else ""
                    path = output_dir / f"{prefix}to_{leg.decode()}.wav"
                    with wave.open(str(path), "wb") as output:
                        output.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                        output.writeframes(audio)
                    saved.append(str(path))
                print(f"Call {number}/{calls} passed (ready in {ready_seconds:.2f}s). Saved {', '.join(saved)}")
                passed += 1
            except TimeoutError:
                print(f"Call {number}/{calls} failed: timed out")
            except (OSError, ValueError, RuntimeError, WebSocketException) as error:
                print(f"Call {number}/{calls} failed: {error}")
        return passed

    passed = sum(await asyncio.gather(*(worker() for _ in range(min(calls, concurrency)))))
    print(f"{passed}/{calls} calls passed, {calls - passed} failed")
    return 0 if passed == calls else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sinhala", type=Path)
    parser.add_argument("tamil", type=Path, nargs="?")
    parser.add_argument("--calls", type=int, default=1, help="Total calls to run")
    parser.add_argument("--concurrency", type=int, default=1, help="Maximum simultaneous calls")
    parser.add_argument("--tail-seconds", type=int, default=5, help="Seconds of silence after input")
    parser.add_argument("--timeout", type=int, help="Override the per-call timeout in seconds")
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    args = parser.parse_args()
    if args.calls < 1 or args.concurrency < 1:
        parser.error("--calls and --concurrency must be positive")
    if args.tail_seconds < 0 or (args.timeout is not None and args.timeout < 1):
        parser.error("--tail-seconds must be nonnegative and --timeout must be positive")
    try:
        raise SystemExit(asyncio.run(main(**vars(args))))
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
