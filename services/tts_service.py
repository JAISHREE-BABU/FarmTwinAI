"""Text-to-speech service ("Listen to Advice").

              TTS SERVICE
                   |
          +--------+--------+
          v                 v
      gTTS (free,       pyttsx3 (free,
      needs internet,   fully offline,
      Google TTS,       local system
      no API key)       voices)
          |                 |
          +--------+--------+
                   v
          MP3/WAV audio bytes
                   |
          (both fail) -> return None,
          UI falls back to text-only.

Neither library requires a paid account or API key.
"""
from __future__ import annotations

import io
import os
import tempfile

LANG_CODE = {"en": "en", "ta": "ta", "hi": "hi"}


def synthesize_speech(text: str, lang: str = "en") -> tuple[bytes | None, str]:
    """Returns (audio_bytes, audio_format) or (None, '') if TTS is
    unavailable, in which case the caller should show text only."""
    if not text.strip():
        return None, ""

    audio = _try_gtts(text, lang)
    if audio:
        return audio, "mp3"

    audio = _try_pyttsx3(text)
    if audio:
        return audio, "wav"

    return None, ""


def _try_gtts(text: str, lang: str) -> bytes | None:
    try:
        from gtts import gTTS
        buf = io.BytesIO()
        gTTS(text=text, lang=LANG_CODE.get(lang, "en")).write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None


def _try_pyttsx3(text: str) -> bytes | None:
    try:
        import pyttsx3
        engine = pyttsx3.init()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "speech.wav")
            engine.save_to_file(text, path)
            engine.runAndWait()
            if os.path.exists(path):
                with open(path, "rb") as f:
                    return f.read()
    except Exception:
        return None
    return None
