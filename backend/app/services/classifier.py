"""
Heuristic deepfake / TTS voice classifier.

This prototype scores audio against known acoustic fingerprints of
synthetic speech (overly stable pitch, low MFCC dynamics, elevated
high-frequency quantization artifacts, unnatural silence boundaries).

In production this would be replaced/augmented by a fine-tuned
Wav2Vec2 or RawNet2 classifier; the interface stays the same.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from app.models.schemas import Indicator
from app.services.feature_extraction import AudioFeatures


@dataclass
class ClassificationOutput:
    verdict: str  # "authentic" | "deepfake"
    confidence: float  # 0–100
    score_fake: float  # raw 0–1 deepfake likelihood
    indicators: List[Indicator]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def classify(features: AudioFeatures) -> ClassificationOutput:
    """
    Score each forensic cue and aggregate into a deepfake likelihood.

    Higher individual scores → more synthetic-like.
    """
    indicators: List[Indicator] = []
    scores: List[Tuple[float, float]] = []  # (score, weight)

    # 1) Unnaturally stable pitch (TTS often has low F0 variance)
    if features.pitch_voiced_ratio > 0.15 and features.pitch_mean > 0:
        # Natural speech CV typically ~0.08–0.25; clones often << 0.06
        cv = features.pitch_std / (features.pitch_mean + 1e-6)
        pitch_score = _clamp((0.10 - cv) / 0.10)
        scores.append((pitch_score, 1.4))
        if pitch_score > 0.55:
            indicators.append(
                Indicator(
                    label="Unnatural pitch consistency",
                    severity="high" if pitch_score > 0.75 else "medium",
                    detail=(
                        f"F0 coefficient of variation is {cv:.3f} "
                        "(natural speech is typically more variable)."
                    ),
                )
            )
        elif cv > 0.22:
            # Very high jitter can also be an artifact of poor vocoders
            vocoder_jitter = _clamp((cv - 0.22) / 0.15)
            scores.append((vocoder_jitter, 0.8))
            if vocoder_jitter > 0.5:
                indicators.append(
                    Indicator(
                        label="Erratic pitch modulation",
                        severity="medium",
                        detail=f"Abnormally high F0 variance (CV={cv:.3f}) suggestive of vocoder instability.",
                    )
                )
    else:
        scores.append((0.35, 0.5))  # weak prior when pitch can't be estimated

    # 2) Low MFCC temporal dynamics → oversmoothed synthesis
    # Natural mfcc_delta_energy often higher; overly smooth → synthetic
    delta_score = _clamp((0.55 - features.mfcc_delta_energy) / 0.55)
    scores.append((delta_score, 1.2))
    if delta_score > 0.6:
        indicators.append(
            Indicator(
                label="Oversmoothed cepstral trajectory",
                severity="high" if delta_score > 0.8 else "medium",
                detail="MFCC deltas are unusually low — common in neural TTS output.",
            )
        )

    # 3) Low MFCC frame variance across coefficients
    var_score = _clamp((8.0 - features.mfcc_var_mean) / 8.0)
    scores.append((var_score, 1.0))
    if var_score > 0.65:
        indicators.append(
            Indicator(
                label="Reduced spectral texture",
                severity="medium",
                detail="MFCC variance is compressed relative to natural conversational speech.",
            )
        )

    # 4) High-frequency energy / phase-proxy artifacts (quantization bands)
    hf = features.hf_energy_ratio
    # Natural speech HF ratio ~0.02–0.12; some TTS dump energy oddly or cut it
    if hf > 0.18:
        hf_score = _clamp((hf - 0.18) / 0.15)
        scores.append((hf_score, 1.1))
        indicators.append(
            Indicator(
                label="High-frequency artifacts",
                severity="high" if hf_score > 0.7 else "medium",
                detail=f"Elevated energy above 4 kHz (ratio={hf:.3f}) — artifacts common in TTS models.",
            )
        )
    elif hf < 0.008 and features.duration_sec > 1.0:
        hf_score = _clamp((0.008 - hf) / 0.008)
        scores.append((hf_score, 0.9))
        indicators.append(
            Indicator(
                label="Suspicious spectral band-limiting",
                severity="medium",
                detail="Near-absent high-frequency content may indicate vocoder low-pass filtering.",
            )
        )
    else:
        scores.append((0.15, 0.6))

    # 5) Spectral flatness extremes
    flat = features.spectral_flatness_mean
    if flat < 0.02:
        flat_score = _clamp((0.02 - flat) / 0.02)
        scores.append((flat_score, 0.7))
        if flat_score > 0.5:
            indicators.append(
                Indicator(
                    label="Overly tonal spectrum",
                    severity="low",
                    detail="Spectral flatness is extremely low — synthetic harmonic stacks.",
                )
            )
    elif flat > 0.35:
        flat_score = _clamp((flat - 0.35) / 0.3)
        scores.append((flat_score, 0.7))
        indicators.append(
            Indicator(
                label="Noise-like spectral flatness",
                severity="medium",
                detail="Unusually high flatness can indicate vocoder residual noise.",
            )
        )
    else:
        scores.append((0.1, 0.4))

    # 6) Unnatural silence / RMS dynamics (hard gates in synthesis)
    if features.silence_ratio > 0.55:
        sil_score = _clamp((features.silence_ratio - 0.55) / 0.35)
        scores.append((sil_score, 0.6))
        indicators.append(
            Indicator(
                label="Abrupt silence patterning",
                severity="low",
                detail="Large silence ratio with sharp RMS edges often seen in concatenated TTS.",
            )
        )
    else:
        # Very steady RMS (low std relative to mean) also suspicious
        rms_cv = features.rms_std / (features.rms_mean + 1e-9)
        if rms_cv < 0.25 and features.duration_sec > 1.5:
            rms_score = _clamp((0.25 - rms_cv) / 0.25)
            scores.append((rms_score, 0.8))
            indicators.append(
                Indicator(
                    label="Unnaturally steady amplitude",
                    severity="medium",
                    detail="Loudness envelope lacks natural micro-dynamics of live speech.",
                )
            )
        else:
            scores.append((0.12, 0.5))

    # 7) Centroid stability (phase / formant lock)
    if features.spectral_centroid_mean > 0:
        c_cv = features.spectral_centroid_std / (features.spectral_centroid_mean + 1e-6)
        if c_cv < 0.12:
            c_score = _clamp((0.12 - c_cv) / 0.12)
            scores.append((c_score, 1.0))
            indicators.append(
                Indicator(
                    label="Phase / formant lock anomalies",
                    severity="high" if c_score > 0.7 else "medium",
                    detail="Spectral centroid barely moves — formant trajectories look synthetic.",
                )
            )
        else:
            scores.append((0.1, 0.5))

    # Weighted average → fake likelihood
    total_w = sum(w for _, w in scores) or 1.0
    fake_likelihood = sum(s * w for s, w in scores) / total_w
    fake_likelihood = _clamp(fake_likelihood)

    # Mild calibration: pull mid-range apart so UI feels decisive
    calibrated = _clamp(0.5 + (fake_likelihood - 0.5) * 1.35)

    is_fake = calibrated >= 0.48
    confidence = calibrated * 100 if is_fake else (1.0 - calibrated) * 100
    # Floor / ceiling for UX
    confidence = float(_clamp(confidence, 52.0, 97.5))

    verdict = "deepfake" if is_fake else "authentic"

    if not indicators:
        indicators.append(
            Indicator(
                label="No strong synthetic artifacts",
                severity="low",
                detail="Acoustic cues align with natural human speech patterns.",
            )
        )

    # Sort high severity first
    order = {"high": 0, "medium": 1, "low": 2}
    indicators.sort(key=lambda i: order.get(i.severity, 9))

    return ClassificationOutput(
        verdict=verdict,
        confidence=round(confidence, 1),
        score_fake=round(calibrated, 4),
        indicators=indicators,
    )
