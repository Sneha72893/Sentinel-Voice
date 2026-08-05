import { useCallback, useState } from "react";

const ACCEPT = ".wav,.mp3,.flac,.ogg,.m4a,.webm,audio/*";
const MAX_MB = 25;

/**
 * Drag-and-drop audio upload zone with format / size validation.
 */
export default function UploadZone({ onFile, disabled }) {
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");

  const validate = (file) => {
    if (!file) return "No file selected.";
    const name = file.name.toLowerCase();
    const okExt =
      /\.(wav|mp3|flac|ogg|m4a|webm|mpeg|mp4)$/.test(name) ||
      (file.type && file.type.startsWith("audio/"));
    if (!okExt) return "Unsupported format. Use WAV, MP3, FLAC, OGG, M4A, or WebM.";
    if (file.size > MAX_MB * 1024 * 1024) return `File exceeds ${MAX_MB} MB limit.`;
    return null;
  };

  const handleFile = useCallback(
    (file) => {
      const err = validate(file);
      if (err) {
        setError(err);
        return;
      }
      setError("");
      onFile(file);
    },
    [onFile]
  );

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    const file = e.dataTransfer.files?.[0];
    handleFile(file);
  };

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={[
          "relative overflow-hidden rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-300",
          dragging
            ? "border-signal-cyan bg-signal-cyan/10 shadow-glow"
            : "border-slate-600/70 bg-ink-800/40 hover:border-slate-500",
          disabled ? "opacity-50 pointer-events-none" : "cursor-pointer",
        ].join(" ")}
      >
        <input
          type="file"
          accept={ACCEPT}
          disabled={disabled}
          className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
        <div className="pointer-events-none flex flex-col items-center gap-3">
          <div className="flex h-14 w-14 items-center justify-center rounded-full border border-slate-600 bg-ink-900">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" className="text-signal-cyan">
              <path d="M12 16V4M12 4l-4 4M12 4l4 4" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2" strokeLinecap="round" />
            </svg>
          </div>
          <div>
            <p className="font-display text-lg font-semibold text-slate-100">
              Drop audio here
            </p>
            <p className="mt-1 text-sm text-slate-400">
              or click to browse · WAV, MP3, FLAC, OGG, WebM · max {MAX_MB} MB
            </p>
          </div>
        </div>
      </div>
      {error && (
        <p className="rounded-lg border border-signal-danger/40 bg-signal-danger/10 px-3 py-2 text-sm text-rose-300">
          {error}
        </p>
      )}
    </div>
  );
}
