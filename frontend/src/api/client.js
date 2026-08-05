/** API client for the DPVD backend. */

import { toWavFile } from "../utils/audioConvert";

const API_BASE = import.meta.env.VITE_API_URL || "";

/**
 * Upload an audio Blob/File to /api/analyze and return the JSON result.
 * Non-WAV inputs are converted client-side to 16 kHz mono WAV for reliability.
 */
export async function analyzeAudio(file, { skipTranscription = false } = {}) {
  let upload = file;
  const name = (file.name || "").toLowerCase();
  const needsConvert =
    !name.endsWith(".wav") &&
    !name.endsWith(".flac") &&
    !name.endsWith(".ogg");
  if (needsConvert || (file.type && !file.type.includes("wav") && !file.type.includes("flac"))) {
    upload = await toWavFile(file);
  }

  const form = new FormData();
  form.append("file", upload, upload.name || "recording.wav");
  form.append("skip_transcription", String(skipTranscription));

  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    let detail = `Analysis failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }

  return res.json();
}

export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) return false;
    const data = await res.json();
    return data.status === "ok";
  } catch {
    return false;
  }
}
