"""~40-line reference client — copy this pattern to plug any PBX into SinTam."""
import asyncio, json, os, sys
from dotenv import dotenv_values
from websockets.asyncio.client import connect
import sounddevice as sd
from call_engine.paths import env_file

async def main(language="sinhala"):
    env = dotenv_values(env_file())
    token = os.getenv("CALL_ENGINE_TOKEN") or env.get("CALL_ENGINE_TOKEN")
    url = os.getenv("CALL_ENGINE_URL", "ws://127.0.0.1:8000/call?a=si&b=ta")
    speaker, hear = (b"A", b"B") if language == "sinhala" else (b"B", b"A")
    play_q, loop = asyncio.Queue(), asyncio.get_running_loop()
    async with connect(url, additional_headers={"Authorization": f"Bearer {token}"}) as ws:
        if json.loads(await asyncio.wait_for(ws.recv(), 25)) != {"type": "ready"}:
            raise RuntimeError("engine not ready")
        def on_mic(data, *_):
            loop.call_soon_threadsafe(asyncio.create_task, ws.send(speaker + bytes(data)))
        with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600, callback=on_mic), \
             sd.RawOutputStream(samplerate=24000, channels=1, dtype="int16") as phones:
            print(f"Live ({language}). Ctrl+C to stop.\n", flush=True)
            async def recv():
                async for frame in ws:
                    if isinstance(frame, bytes) and frame[:1] == hear:
                        play_q.put_nowait(frame[1:])
            async def play():
                while True:
                    await asyncio.to_thread(phones.write, await play_q.get())
            await asyncio.gather(recv(), play())

if __name__ == "__main__":
    try:
        asyncio.run(main((sys.argv[1:] or ["sinhala"])[0].lower()))
    except KeyboardInterrupt:
        print("\nstopped.")
