import { useEffect, useState } from "react";
import UploadZone from "./components/UploadZone";
import Recorder from "./components/Recorder";
import ResultsPanel from "./components/ResultsPanel";
import { analyzeAudio, checkHealth } from "./api/client";

export default function App() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [apiOk, setApiOk] = useState(null);
  const [activeFile, setActiveFile] = useState(null);

  useEffect(() => {
    checkHealth().then(setApiOk);
    const id = setInterval(() => checkHealth().then(setApiOk), 15000);
    return () => clearInterval(id);
  }, []);

  const runAnalysis = async (file) => {
    setBusy(true);
    setError("");
    setResult(null);
    setActiveFile(file);
    try {
      const data = await analyzeAudio(file);
      setResult(data);
    } catch (err) {
      setError(err.message || "Analysis failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto min-h-screen max-w-6xl px-4 pb-16 pt-8 sm:px-6">
      {/* Header */}
      <header className="mb-10 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-slate-700/80 bg-ink-900/80 px-3 py-1">
            <span
              className={`h-2 w-2 rounded-full ${
                apiOk === true
                  ? "bg-signal-safe"
                  : apiOk === false
                    ? "bg-signal-danger"
                    : "bg-slate-500"
              }`}
            />
            <span className="font-mono text-[11px] text-slate-400">
              {apiOk === true ? "API online" : apiOk === false ? "API offline" : "Checking API…"}
            </span>
          </div>
          <h1 className="font-display text-4xl font-extrabold tracking-tight text-slate-50 sm:text-5xl">
            Sentinel<span className="text-signal-cyan">Voice</span>
          </h1>
          <p className="mt-2 max-w-xl text-sm text-slate-400 sm:text-base">
            Deepfake phishing voice detector — upload or record audio to screen for
            synthetic speech artifacts and vishing social-engineering cues.
          </p>
        </div>
        <p className="font-mono text-[11px] uppercase tracking-widest text-slate-600">
          Prototype · Acoustic forensics
        </p>
      </header>

      {/* Input grid */}
      <section className="mb-8 grid gap-5 lg:grid-cols-5">
        <div className="panel p-5 lg:col-span-3">
          <h2 className="mb-1 font-display text-lg font-semibold">Upload audio</h2>
          <p className="mb-4 text-xs text-slate-400">
            Screen call recordings, voicemails, or clipped samples for AI voice cloning
          </p>
          <UploadZone onFile={runAnalysis} disabled={busy} />
          {activeFile && (
            <p className="mt-3 font-mono text-xs text-slate-500">
              Queued: {activeFile.name} · {(activeFile.size / 1024).toFixed(1)} KB
            </p>
          )}
        </div>
        <div className="lg:col-span-2">
          <Recorder onRecording={runAnalysis} disabled={busy} />
        </div>
      </section>

      {/* Status */}
      {busy && (
        <div className="mb-6 flex items-center gap-3 rounded-xl border border-signal-cyan/30 bg-signal-cyan/5 px-4 py-3 text-sm text-teal-200">
          <span className="relative flex h-3 w-3">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-signal-cyan opacity-60" />
            <span className="relative inline-flex h-3 w-3 rounded-full bg-signal-cyan" />
          </span>
          Extracting MFCCs, pitch, spectral cues &amp; scanning for vishing language…
        </div>
      )}

      {error && (
        <div className="mb-6 rounded-xl border border-signal-danger/40 bg-signal-danger/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* Results */}
      {result && <ResultsPanel result={result} />}

      {!result && !busy && !error && (
        <div className="panel relative overflow-hidden p-10 text-center">
          <div className="pointer-events-none absolute inset-0 opacity-30">
            <div className="absolute left-1/2 top-0 h-full w-px -translate-x-1/2 bg-gradient-to-b from-transparent via-signal-cyan/40 to-transparent" />
          </div>
          <p className="font-display text-xl font-semibold text-slate-200">Awaiting sample</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
            Drop a voicemail, upload a call clip, or record live. Results include a binary
            verdict, confidence gauge, spectrogram, and phishing keyword flags.
          </p>
        </div>
      )}

      <footer className="mt-12 border-t border-slate-800 pt-6 text-center text-xs text-slate-600">
        Sentinel Voice is a research prototype. Heuristic acoustic scoring is not a substitute
        for certified forensic tools or formal authentication procedures.
      </footer>
    </div>
  );
}
