"""
Optional speech-to-text for vishing keyword scanning.

Uses the `SpeechRecognition` library with the free Google Web Speech API
when network is available. Falls back gracefully with a clear message
so the acoustic deepfake pipeline still works offline.
"""

from __future__ import annotations

import io
import tempfile
import wave
from typing import Optional

import numpy as np


def _to_wav_bytes(y: np.ndarray, sr: int) -> bytes:
    """Convert float32 mono waveform to 16-bit PCM WAV bytes."""
    pcm = np.clip(y, -1.0, 1.0)
    pcm_i16 = (pcm * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_i16.tobytes())
    return buf.getvalue()


def transcribe(y: np.ndarray, sr: int) -> Optional[str]:
    """
    Attempt STT. Returns transcript string or None if unavailable.
    Caps audio at ~45s to keep latency reasonable for the prototype.
    """
    try:
        import speech_recognition as sr_lib
    except ImportError:
        return None

    # Downsample-friendly trim
    max_samples = sr * 45
    if len(y) > max_samples:
        y = y[:max_samples]

    wav_bytes = _to_wav_bytes(y, sr)
    recognizer = sr_lib.Recognizer()

    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
            tmp.write(wav_bytes)
            tmp.flush()
            with sr_lib.AudioFile(tmp.name) as source:
                # Mild ambient adjust helps short clips
                recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = recognizer.record(source)
        text = recognizer.recognize_google(audio)
        return text.strip() if text else None
    except sr_lib.UnknownValueError:
        return None
    except sr_lib.RequestError:
        # Offline / API blocked — acoustic path still valid
        return None
    except Exception:
        return None
