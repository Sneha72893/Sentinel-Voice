"""
Audio feature extraction module.

Primary path: NumPy + SciPy + soundfile (no Numba) for locked-down Windows.
Optional path: librosa when available for mel-spectrogram rendering & YIN pitch.

Extracts forensic-relevant descriptors used to discriminate
natural speech from TTS / voice-cloning artifacts.
"""

from __future__ import annotations

import io
import base64
import warnings
from dataclasses import dataclass, asdict
from typing import Tuple

import numpy as np
from scipy import signal
from scipy.fft import rfft, rfftfreq
import soundfile as sf

TARGET_SR = 16000
MAX_DURATION_SEC = 60

# Try optional librosa (may fail under Application Control / Numba DLL blocks)
_LIBROSA = None
try:
    import librosa as _librosa_mod

    _LIBROSA = _librosa_mod
except Exception:
    _LIBROSA = None


@dataclass
class AudioFeatures:
    """Aggregated scalar features used by the classifier."""

    duration_sec: float
    sample_rate: int
    mfcc_mean_std: float
    mfcc_var_mean: float
    mfcc_delta_energy: float
    spectral_centroid_mean: float
    spectral_centroid_std: float
    spectral_bandwidth_mean: float
    spectral_rolloff_mean: float
    spectral_flatness_mean: float
    zcr_mean: float
    zcr_std: float
    rms_mean: float
    rms_std: float
    pitch_mean: float
    pitch_std: float
    pitch_range: float
    pitch_voiced_ratio: float
    hf_energy_ratio: float
    harmonic_ratio: float
    silence_ratio: float

    def to_dict(self) -> dict:
        return asdict(self)


def _resample(y: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr:
        return y.astype(np.float32)
    gcd = np.gcd(orig_sr, target_sr)
    up, down = target_sr // gcd, orig_sr // gcd
    return signal.resample_poly(y, up, down).astype(np.float32)


def load_audio(file_bytes: bytes, filename: str = "audio.wav") -> Tuple[np.ndarray, int]:
    """Decode uploaded / recorded audio into a mono float32 waveform at TARGET_SR."""
    y = None
    sr = TARGET_SR

    # Prefer soundfile (wav/flac/ogg)
    try:
        data, sr = sf.read(io.BytesIO(file_bytes), always_2d=False)
        y = np.asarray(data, dtype=np.float32)
        if y.ndim > 1:
            y = y.mean(axis=1)
    except Exception:
        y = None

    # Fallback: librosa (mp3/m4a when ffmpeg present)
    if y is None and _LIBROSA is not None:
        try:
            y, sr = _LIBROSA.load(
                io.BytesIO(file_bytes), sr=TARGET_SR, mono=True, duration=MAX_DURATION_SEC
            )
            y = np.asarray(y, dtype=np.float32)
            return _normalize(y), TARGET_SR
        except Exception as exc:
            raise ValueError(f"Could not decode audio: {exc}") from exc

    if y is None or y.size == 0:
        raise ValueError(
            "Empty or unreadable audio. Use WAV/FLAC/OGG, or install ffmpeg for MP3/M4A."
        )

    if len(y) / sr > MAX_DURATION_SEC:
        y = y[: int(MAX_DURATION_SEC * sr)]

    if sr != TARGET_SR:
        y = _resample(y, sr, TARGET_SR)
        sr = TARGET_SR

    return _normalize(y), sr


def _normalize(y: np.ndarray) -> np.ndarray:
    peak = float(np.max(np.abs(y)))
    if peak > 0:
        y = y / peak * 0.95
    return y.astype(np.float32)


def _frame_signal(y: np.ndarray, frame_length: int, hop_length: int) -> np.ndarray:
    if len(y) < frame_length:
        y = np.pad(y, (0, frame_length - len(y)))
    n_frames = 1 + (len(y) - frame_length) // hop_length
    frames = np.lib.stride_tricks.as_strided(
        y,
        shape=(n_frames, frame_length),
        strides=(y.strides[0] * hop_length, y.strides[0]),
        writeable=False,
    )
    return np.copy(frames)


def _hz_to_mel(hz: np.ndarray) -> np.ndarray:
    return 2595.0 * np.log10(1.0 + hz / 700.0)


def _mel_to_hz(mel: np.ndarray) -> np.ndarray:
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


def _mel_filterbank(sr: int, n_fft: int, n_mels: int = 26) -> np.ndarray:
    fmin, fmax = 0.0, sr / 2.0
    mels = np.linspace(_hz_to_mel(np.array([fmin]))[0], _hz_to_mel(np.array([fmax]))[0], n_mels + 2)
    hz = _mel_to_hz(mels)
    bins = np.floor((n_fft + 1) * hz / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for i in range(n_mels):
        left, center, right = bins[i], bins[i + 1], bins[i + 2]
        for j in range(left, center):
            if center != left:
                fb[i, j] = (j - left) / (center - left)
        for j in range(center, right):
            if right != center:
                fb[i, j] = (right - j) / (right - center)
    return fb


def _mfcc(y: np.ndarray, sr: int, n_mfcc: int = 20) -> np.ndarray:
    """Compute MFCCs with a SciPy STFT + mel filterbank + DCT."""
    n_fft, hop = 512, 160
    frames = _frame_signal(y, n_fft, hop)
    window = np.hanning(n_fft).astype(np.float32)
    specs = np.abs(rfft(frames * window, axis=1)) ** 2
    fb = _mel_filterbank(sr, n_fft, n_mels=26)
    mel = specs @ fb.T
    mel = np.log(mel + 1e-10)
    # DCT-II
    n_frames, n_mels = mel.shape
    n = np.arange(n_mels)
    k = np.arange(n_mfcc)[:, None]
    dct = np.cos(np.pi * (n + 0.5) * k / n_mels)
    return (mel @ dct.T).T  # (n_mfcc, n_frames)


def _spectral_shape(y: np.ndarray, sr: int):
    n_fft, hop = 512, 160
    frames = _frame_signal(y, n_fft, hop)
    window = np.hanning(n_fft).astype(np.float32)
    mag = np.abs(rfft(frames * window, axis=1)) + 1e-12
    freqs = rfftfreq(n_fft, d=1.0 / sr)

    # Centroid / bandwidth / rolloff / flatness per frame
    power = mag ** 2
    centroid = (power * freqs).sum(axis=1) / power.sum(axis=1)
    bandwidth = np.sqrt(((freqs - centroid[:, None]) ** 2 * power).sum(axis=1) / power.sum(axis=1))
    cumsum = np.cumsum(power, axis=1)
    thresh = 0.85 * cumsum[:, -1]
    rolloff = np.array(
        [freqs[np.searchsorted(cumsum[i], thresh[i])] for i in range(len(thresh))],
        dtype=np.float32,
    )
    geo = np.exp(np.mean(np.log(mag), axis=1))
    arith = np.mean(mag, axis=1)
    flatness = geo / (arith + 1e-12)

    # HF energy ratio (global)
    freqs_2d = freqs
    hf_mask = freqs_2d >= 4000
    hf_energy = float(np.sum(power[:, hf_mask]))
    total = float(np.sum(power)) + 1e-12

    return centroid, bandwidth, rolloff, flatness, hf_energy / total


def _zcr_rms(y: np.ndarray, frame_length: int = 512, hop: int = 160):
    frames = _frame_signal(y, frame_length, hop)
    # Zero-crossing rate
    signs = np.sign(frames)
    signs[signs == 0] = 1
    zcr = np.mean(np.abs(np.diff(signs, axis=1)) > 0, axis=1)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    return zcr, rms


def _estimate_pitch(y: np.ndarray, sr: int) -> Tuple[float, float, float, float]:
    """Autocorrelation-based pitch estimate (fallback when librosa YIN unavailable)."""
    if _LIBROSA is not None:
        try:
            f0 = _LIBROSA.yin(y, fmin=65, fmax=500, sr=sr)
            voiced = f0[(f0 > 0) & np.isfinite(f0)]
            if voiced.size > 4:
                return (
                    float(np.mean(voiced)),
                    float(np.std(voiced)),
                    float(np.percentile(voiced, 95) - np.percentile(voiced, 5)),
                    float(voiced.size / max(f0.size, 1)),
                )
        except Exception:
            pass

    # Simple frame-wise autocorrelation pitch
    frame_len = int(0.04 * sr)
    hop = int(0.02 * sr)
    frames = _frame_signal(y, frame_len, hop)
    fmin, fmax = 65.0, 500.0
    min_lag, max_lag = int(sr / fmax), int(sr / fmin)
    pitches = []
    for fr in frames:
        fr = fr - np.mean(fr)
        if np.max(np.abs(fr)) < 1e-4:
            continue
        corr = np.correlate(fr, fr, mode="full")
        corr = corr[len(corr) // 2 :]
        segment = corr[min_lag:max_lag]
        if segment.size == 0:
            continue
        lag = int(np.argmax(segment)) + min_lag
        if corr[lag] > 0.3 * corr[0]:
            pitches.append(sr / lag)

    if len(pitches) < 4:
        return 0.0, 0.0, 0.0, 0.0
    arr = np.array(pitches)
    return (
        float(np.mean(arr)),
        float(np.std(arr)),
        float(np.percentile(arr, 95) - np.percentile(arr, 5)),
        float(len(pitches) / max(frames.shape[0], 1)),
    )


def _harmonic_ratio(y: np.ndarray, sr: int) -> float:
    """Crude harmonicity via spectral peak prominence vs residual."""
    n_fft = 2048
    if len(y) < n_fft:
        y = np.pad(y, (0, n_fft - len(y)))
    window = np.hanning(n_fft)
    # Average a few frames
    hops = max(1, (len(y) - n_fft) // (n_fft // 2))
    ratios = []
    for i in range(min(hops, 20)):
        start = i * (n_fft // 2)
        frame = y[start : start + n_fft] * window
        mag = np.abs(rfft(frame))
        if mag.sum() < 1e-8:
            continue
        # Peak energy in lower harmonics band vs total
        freqs = rfftfreq(n_fft, d=1.0 / sr)
        band = (freqs >= 80) & (freqs <= 2000)
        peak = float(np.max(mag[band])) if np.any(band) else 0.0
        mean = float(np.mean(mag[band])) + 1e-12
        ratios.append(peak / (peak + mean * 5))
    return float(np.mean(ratios)) if ratios else 0.5


def extract_features(y: np.ndarray, sr: int) -> AudioFeatures:
    """Compute the full feature vector from a mono waveform."""
    duration = float(len(y) / sr)

    mfcc = _mfcc(y, sr, n_mfcc=20)
    # Delta approx
    mfcc_delta = np.diff(mfcc, axis=1)
    if mfcc_delta.size == 0:
        mfcc_delta = np.zeros_like(mfcc)
    mfcc_mean_std = float(np.mean(np.std(mfcc, axis=1)))
    mfcc_var_mean = float(np.mean(np.var(mfcc, axis=1)))
    mfcc_delta_energy = float(np.mean(np.abs(mfcc_delta)))

    centroid, bandwidth, rolloff, flatness, hf_ratio = _spectral_shape(y, sr)
    zcr, rms = _zcr_rms(y)
    pitch_mean, pitch_std, pitch_range, pitch_voiced = _estimate_pitch(y, sr)

    thresh = 0.02 * (float(np.max(rms)) + 1e-9)
    silence_ratio = float(np.mean(rms < thresh))
    harmonic_ratio = _harmonic_ratio(y, sr)

    return AudioFeatures(
        duration_sec=duration,
        sample_rate=sr,
        mfcc_mean_std=mfcc_mean_std,
        mfcc_var_mean=mfcc_var_mean,
        mfcc_delta_energy=mfcc_delta_energy,
        spectral_centroid_mean=float(np.mean(centroid)),
        spectral_centroid_std=float(np.std(centroid)),
        spectral_bandwidth_mean=float(np.mean(bandwidth)),
        spectral_rolloff_mean=float(np.mean(rolloff)),
        spectral_flatness_mean=float(np.mean(flatness)),
        zcr_mean=float(np.mean(zcr)),
        zcr_std=float(np.std(zcr)),
        rms_mean=float(np.mean(rms)),
        rms_std=float(np.std(rms)),
        pitch_mean=pitch_mean,
        pitch_std=pitch_std,
        pitch_range=pitch_range,
        pitch_voiced_ratio=pitch_voiced,
        hf_energy_ratio=float(hf_ratio),
        harmonic_ratio=harmonic_ratio,
        silence_ratio=silence_ratio,
    )


def render_spectrogram_base64(y: np.ndarray, sr: int) -> Tuple[str, int]:
    """
    Render a mel-spectrogram (or STFT fallback) PNG and return (base64, n_frames).
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n_fft, hop = 512, 160
    frames = _frame_signal(y, n_fft, hop)
    window = np.hanning(n_fft).astype(np.float32)
    power = np.abs(rfft(frames * window, axis=1)) ** 2
    fb = _mel_filterbank(sr, n_fft, n_mels=64)
    mel = power @ fb.T
    S_db = 10.0 * np.log10(mel.T + 1e-10)  # (n_mels, n_frames)
    S_db = S_db - np.max(S_db)

    fig, ax = plt.subplots(figsize=(8, 3), dpi=100)
    extent = [0, len(y) / sr, 0, sr / 2]
    im = ax.imshow(S_db, aspect="auto", origin="lower", cmap="magma", extent=extent)
    ax.set_xlabel("Time (s)", color="#94a3b8", fontsize=8)
    ax.set_ylabel("Mel band → Hz", color="#94a3b8", fontsize=8)
    ax.tick_params(colors="#64748b", labelsize=7)
    for spine in ax.spines.values():
        spine.set_color("#334155")
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")
    cbar = fig.colorbar(im, ax=ax, format="%+2.0f dB", pad=0.02)
    cbar.ax.yaxis.set_tick_params(color="#64748b", labelsize=6)
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#64748b")
    fig.tight_layout(pad=0.4)

    buf = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii"), int(S_db.shape[1])
