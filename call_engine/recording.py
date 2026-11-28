"""Optional local call recording (mic + translation WAV + transcript)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import wave

from call_engine.paths import recordings_dir

RECORDINGS_DIR = recordings_dir()


class CallRecorder:
    """Buffers PCM and text for one call; writes files when save() is called."""

    def __init__(self, enabled: bool = False, base_dir: Path | None = None):
        self.enabled = enabled
        self.mic = bytearray()
        self.translation = bytearray()
        self.lines: list[str] = []
        self.dir: Path | None = None
        if enabled:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.dir = (base_dir or RECORDINGS_DIR) / f"call_{stamp}"
            self.dir.mkdir(parents=True, exist_ok=True)

    def add_mic(self, pcm: bytes) -> None:
        if self.enabled and pcm:
            self.mic.extend(pcm)

    def add_translation(self, pcm: bytes) -> None:
        if self.enabled and pcm:
            self.translation.extend(pcm)

    def add_text(self, kind: str, leg: str, text: str, finished: bool = True) -> None:
        if not self.enabled or not text:
            return
        end = "" if finished else " …"
        self.lines.append(f"[{kind} leg {leg}] {text}{end}")

    def save(self) -> Path | None:
        if not self.enabled or self.dir is None:
            return None
        if self.mic:
            _write_wav(self.dir / "mic.wav", bytes(self.mic), 16000)
        if self.translation:
            _write_wav(self.dir / "translation.wav", bytes(self.translation), 24000)
        if self.lines:
            (self.dir / "transcript.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        note = self.dir / "README.txt"
        note.write_text(
            "SinTam call recording\n"
            f"Folder: {self.dir.name}\n"
            "- mic.wav — your microphone (16 kHz mono PCM)\n"
            "- translation.wav — translated playback (24 kHz mono PCM)\n"
            "- transcript.txt — transcription / translation text (if any)\n",
            encoding="utf-8",
        )
        return self.dir


def _write_wav(path: Path, pcm: bytes, rate: int) -> None:
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(pcm)
