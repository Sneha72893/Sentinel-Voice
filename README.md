# Sentinel Voice — Deepfake Phishing Voice Detector

Prototype web app that screens uploaded or live-recorded audio for **synthetic / deepfake voice artifacts** and **vishing (voice-phishing) social-engineering language**.

```
dpvd/
├── backend/                 # FastAPI + librosa acoustic pipeline
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes.py
│   │   ├── models/schemas.py
│   │   └── services/
│   │       ├── feature_extraction.py
│   │       ├── classifier.py
│   │       ├── phishing_analyzer.py
│   │       └── transcription.py
│   └── requirements.txt
├── frontend/                # React + Vite + Tailwind
│   └── src/
└── README.md
```

## Features

| Area | What it does |
|------|----------------|
| **Upload** | Drag-and-drop WAV / MP3 / FLAC / OGG / M4A / WebM with format & size checks |
| **Live mic** | Browser `MediaRecorder` + animated waveform bars |
| **Features** | MFCCs + deltas, spectral centroid/flatness/rolloff, ZCR, pitch (autocorr / optional YIN), HF energy, harmonicity |
| **Classifier** | Heuristic deepfake scorer → **Authentic** or **Deepfake** + confidence % + forensic indicators |
| **Spectrogram** | Mel-spectrogram PNG returned as base64 for the results panel |
| **Vishing scan** | Optional Google Web Speech STT + keyword/phrase detector (urgency, credentials, authority, financial, secrecy) |
| **Browser encode** | Live recordings / MP3 are converted to 16 kHz WAV in the browser before upload |

> **Note:** Feature extraction uses **NumPy + SciPy + soundfile** by default (works on locked-down Windows where Numba/librosa DLLs are blocked). Install `librosa` optionally for YIN pitch and broader codecs. The classifier is a transparent heuristic for demos — swap `classifier.py` for a fine-tuned Wav2Vec2 / RawNet2 head without changing the API contract.

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm
- (Optional) **ffmpeg** on `PATH` for broader MP3/M4A decode support via librosa
- Microphone permission in the browser for live recording
- Network access if you want speech-to-text (Google Web Speech via `SpeechRecognition`)

---

## Quick start — one command (recommended)

Everything runs on **one port** (UI + API together).

### Windows

Double-click **`run.bat`**, or in PowerShell from the project folder:

```powershell
.\run.ps1
```

Then open **http://127.0.0.1:8000**

The script will:
1. Build the frontend (first time only)
2. Install Python dependencies (first time only)
3. Start a single server — no separate frontend terminal needed

Press **Ctrl+C** to stop.

---

## Manual setup (optional — two terminals)

If you prefer separate dev servers during development:

### Backend

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (dev mode with hot reload)

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173 (Vite proxies `/api` to port 8000).

---

## Backend-only setup

---

## API response shape

```json
{
  "verdict": "deepfake",
  "confidence": 87.3,
  "label": "87.3% Deepfake",
  "indicators": [
    {
      "label": "Unnatural pitch consistency",
      "severity": "high",
      "detail": "F0 coefficient of variation is 0.031 ..."
    }
  ],
  "transcript": "Please verify your identity and bank account immediately",
  "phishing_flags": [
    {
      "keyword": "verify your identity",
      "category": "credentials",
      "context": "…verify your identity and bank…",
      "risk": "critical"
    }
  ],
  "phishing_risk_score": 72.0,
  "spectrogram": {
    "image_base64": "...",
    "sample_rate": 16000,
    "duration_sec": 4.2,
    "n_frames": 132
  },
  "features_summary": { "pitch_mean_hz": 148.2, "...": "..." },
  "filename": "call.wav",
  "processing_ms": 812.4
}
```

---

## Architecture (pipeline)

```
Audio upload / MediaRecorder blob
        │
        ▼
  load + normalize (16 kHz mono)
        │
        ├─► feature_extraction (MFCC, pitch, spectral, HF…)
        │         │
        │         ▼
        │   heuristic classifier → verdict + confidence + indicators
        │
        ├─► mel spectrogram PNG (base64)
        │
        └─► STT (optional) → phishing keyword analyzer
                    │
                    ▼
              AnalysisResult JSON → React dashboard
```

---

## UI overview

- Dark, security-oriented **SentinelVoice** dashboard
- Color-coded verdict: **green = Authentic**, **red = Deepfake**
- Confidence gauge, indicator list, spectrogram, vishing risk score
- Live API health pill in the header

---

## Limitations (prototype)

- Heuristic scoring can misclassify noisy or heavily compressed audio
- STT requires outbound network; offline runs still return acoustic results
- Not certified for legal / forensic use — educational and demo purposes only

---

## License

MIT — use freely for learning and prototyping.
