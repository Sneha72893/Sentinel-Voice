import { useEffect, useRef, useState } from "react";

/**
 * Live microphone recorder with animated waveform bars.
 * Emits a WebM/WAV Blob via onRecording(blob) when the user stops.
 */
export default function Recorder({ onRecording, disabled }) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState(Array(24).fill(0.2));
  const [error, setError] = useState("");

  const mediaRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const rafRef = useRef(null);
  const analyserRef = useRef(null);
  const audioCtxRef = useRef(null);

  const cleanupAudio = () => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    if (timerRef.current) clearInterval(timerRef.current);
    analyserRef.current = null;
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
  };

  useEffect(() => () => {
    cleanupAudio();
    mediaRef.current?.stream?.getTracks()?.forEach((t) => t.stop());
  }, []);

  const startVisualizer = (stream) => {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    audioCtxRef.current = ctx;
    const source = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 64;
    source.connect(analyser);
    analyserRef.current = analyser;
    const data = new Uint8Array(analyser.frequencyBinCount);

    const tick = () => {
      analyser.getByteFrequencyData(data);
      const step = Math.max(1, Math.floor(data.length / 24));
      const next = [];
      for (let i = 0; i < 24; i++) {
        next.push(Math.max(0.12, data[i * step] / 255));
      }
      setLevels(next);
      rafRef.current = requestAnimationFrame(tick);
    };
    tick();
  };

  const start = async () => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/webm")
          ? "audio/webm"
          : "";
      const recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const type = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type });
        const file = new File([blob], `recording-${Date.now()}.webm`, { type });
        stream.getTracks().forEach((t) => t.stop());
        cleanupAudio();
        setLevels(Array(24).fill(0.2));
        onRecording(file);
      };
      mediaRef.current = recorder;
      recorder.start(100);
      setRecording(true);
      setSeconds(0);
      timerRef.current = setInterval(() => setSeconds((s) => s + 1), 1000);
      startVisualizer(stream);
    } catch (err) {
      setError("Microphone access denied or unavailable. Check browser permissions.");
    }
  };

  const stop = () => {
    if (mediaRef.current && mediaRef.current.state !== "inactive") {
      mediaRef.current.stop();
    }
    setRecording(false);
    if (timerRef.current) clearInterval(timerRef.current);
  };

  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");

  return (
    <div className="panel p-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="font-display text-base font-semibold text-slate-100">Live capture</h3>
          <p className="text-xs text-slate-400">Record speech for real-time deepfake screening</p>
        </div>
        <span className="font-mono text-sm text-slate-300 tabular-nums">
          {mm}:{ss}
        </span>
      </div>

      {/* Waveform bars */}
      <div className="mb-6 flex h-16 items-end justify-center gap-1">
        {levels.map((lv, i) => (
          <span
            key={i}
            className="w-1.5 origin-bottom rounded-full bg-signal-cyan/80"
            style={{
              height: `${Math.max(12, lv * 64)}px`,
              opacity: recording ? 0.55 + lv * 0.45 : 0.25,
              transition: recording ? "height 60ms linear" : "height 300ms ease",
              animationDelay: `${i * 40}ms`,
            }}
          />
        ))}
      </div>

      <div className="flex justify-center">
        {!recording ? (
          <button
            type="button"
            disabled={disabled}
            onClick={start}
            className="group relative flex h-16 w-16 items-center justify-center rounded-full bg-signal-cyan text-ink-950 transition hover:brightness-110 disabled:opacity-40"
            aria-label="Start recording"
          >
            <span className="absolute inset-0 rounded-full bg-signal-cyan/40 opacity-0 group-hover:animate-pulseRing" />
            <svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 14a3 3 0 003-3V6a3 3 0 10-6 0v5a3 3 0 003 3zm5-3a5 5 0 01-10 0H5a7 7 0 0014 0h-2zm-5 9a1 1 0 01-1-1v-2h2v2a1 1 0 01-1 1z" />
            </svg>
          </button>
        ) : (
          <button
            type="button"
            onClick={stop}
            className="relative flex h-16 w-16 items-center justify-center rounded-full bg-signal-danger text-white shadow-danger"
            aria-label="Stop recording"
          >
            <span className="absolute inset-0 animate-pulseRing rounded-full bg-signal-danger/50" />
            <span className="h-5 w-5 rounded-sm bg-white" />
          </button>
        )}
      </div>
      <p className="mt-3 text-center text-xs text-slate-500">
        {recording ? "Listening… tap stop to analyze" : "Tap the mic to begin"}
      </p>
      {error && (
        <p className="mt-3 rounded-lg border border-signal-danger/40 bg-signal-danger/10 px-3 py-2 text-sm text-rose-300">
          {error}
        </p>
      )}
    </div>
  );
}
