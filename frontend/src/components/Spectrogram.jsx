/**
 * Mel-spectrogram image from the backend (base64 PNG), with scan overlay.
 */
export default function Spectrogram({ spectrogram }) {
  if (!spectrogram) {
    return (
      <div className="flex h-36 items-center justify-center rounded-xl border border-dashed border-slate-700 bg-ink-800/50 text-sm text-slate-500">
        Spectrogram will appear after analysis
      </div>
    );
  }

  const { image_base64, duration_sec, sample_rate } = spectrogram;

  return (
    <div className="space-y-2">
      <div className="relative overflow-hidden rounded-xl border border-slate-700/70 bg-ink-950">
        {image_base64 ? (
          <>
            <img
              src={`data:image/png;base64,${image_base64}`}
              alt="Mel spectrogram"
              className="w-full object-contain"
            />
            <div className="pointer-events-none absolute inset-x-0 top-0 h-1/3 bg-gradient-to-b from-signal-cyan/10 to-transparent animate-scan opacity-40" />
          </>
        ) : (
          <div className="flex h-36 items-center justify-center text-sm text-slate-500">
            Spectrogram unavailable for this clip
          </div>
        )}
      </div>
      <div className="flex gap-4 font-mono text-[11px] text-slate-500">
        <span>{duration_sec?.toFixed(2)}s</span>
        <span>{sample_rate} Hz</span>
        <span>{spectrogram.n_frames} frames</span>
      </div>
    </div>
  );
}
