"""HTTP routes: health check + audio analysis."""

from __future__ import annotations

import time
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.schemas import AnalysisResult, SpectrogramMeta
from app.services.classifier import classify
from app.services.feature_extraction import (
    extract_features,
    load_audio,
    render_spectrogram_base64,
)
from app.services.phishing_analyzer import analyze_transcript
from app.services.transcription import transcribe

router = APIRouter()

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".webm", ".mpeg", ".mp4"}
MAX_BYTES = 25 * 1024 * 1024  # 25 MB


def _ext_ok(filename: str) -> bool:
    lower = filename.lower()
    return any(lower.endswith(ext) for ext in ALLOWED_EXTENSIONS)


@router.get("/health")
async def health():
    return {"status": "ok", "service": "dpvd-api", "version": "1.0.0"}


@router.post("/analyze", response_model=AnalysisResult)
async def analyze_audio(
    file: UploadFile = File(..., description="Audio file (wav/mp3/flac/ogg/webm)"),
    skip_transcription: Optional[bool] = Form(False),
):
    """
    Accept an audio upload (or MediaRecorder blob), run the full pipeline:
    feature extraction → deepfake classification → optional STT → vishing scan.
    """
    t0 = time.perf_counter()

    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    if not _ext_ok(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file.")
    if len(raw) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 25 MB limit.")

    try:
        y, sr = load_audio(raw, file.filename)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not decode audio: {exc}") from exc

    if len(y) < sr * 0.4:
        raise HTTPException(
            status_code=422,
            detail="Audio too short — please provide at least ~0.5 seconds of speech.",
        )

    features = extract_features(y, sr)
    result = classify(features)

    # Spectrogram preview
    try:
        spec_b64, n_frames = render_spectrogram_base64(y, sr)
        spectrogram = SpectrogramMeta(
            image_base64=spec_b64,
            sample_rate=sr,
            duration_sec=round(features.duration_sec, 3),
            n_frames=n_frames,
        )
    except Exception:
        spectrogram = SpectrogramMeta(
            image_base64=None,
            sample_rate=sr,
            duration_sec=round(features.duration_sec, 3),
            n_frames=0,
        )

    # Transcription + phishing
    transcript = None
    if not skip_transcription:
        transcript = transcribe(y, sr)
    flags, phish_score = analyze_transcript(transcript)

    verdict_word = "Deepfake" if result.verdict == "deepfake" else "Authentic"
    label = f"{result.confidence}% {verdict_word}"

    # Compact feature summary for the UI (not the full vector)
    summary = {
        "duration_sec": round(features.duration_sec, 2),
        "pitch_mean_hz": round(features.pitch_mean, 1),
        "pitch_std_hz": round(features.pitch_std, 1),
        "spectral_centroid_hz": round(features.spectral_centroid_mean, 1),
        "hf_energy_ratio": round(features.hf_energy_ratio, 4),
        "mfcc_delta_energy": round(features.mfcc_delta_energy, 4),
        "harmonic_ratio": round(features.harmonic_ratio, 3),
    }

    elapsed = (time.perf_counter() - t0) * 1000

    return AnalysisResult(
        verdict=result.verdict,
        confidence=result.confidence,
        label=label,
        indicators=result.indicators,
        transcript=transcript,
        phishing_flags=flags,
        phishing_risk_score=phish_score,
        spectrogram=spectrogram,
        features_summary=summary,
        filename=file.filename,
        processing_ms=round(elapsed, 1),
    )
