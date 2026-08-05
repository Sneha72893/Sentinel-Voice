import ConfidenceGauge from "./ConfidenceGauge";
import Spectrogram from "./Spectrogram";
import PhishingFlags from "./PhishingFlags";

const SEV = {
  high: "text-rose-300 border-rose-500/40 bg-rose-500/10",
  medium: "text-amber-200 border-amber-500/40 bg-amber-500/10",
  low: "text-slate-300 border-slate-600 bg-slate-700/30",
};

/**
 * Full results breakdown: verdict, gauge, indicators, spectrogram, phishing.
 */
export default function ResultsPanel({ result }) {
  if (!result) return null;

  const isFake = result.verdict === "deepfake";
  const border = isFake ? "border-signal-danger/50 shadow-danger" : "border-signal-safe/40 shadow-glow";
  const badge = isFake
    ? "bg-signal-danger/20 text-rose-300 border-signal-danger/40"
    : "bg-signal-safe/20 text-emerald-300 border-signal-safe/40";

  return (
    <div className={`animate-fadeUp space-y-5 ${border}`}>
      {/* Verdict header */}
      <div className={`panel p-6 ${border}`}>
        <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Overall verdict</p>
            <h2 className="mt-1 font-display text-3xl font-bold tracking-tight md:text-4xl">
              {isFake ? "Deepfake / Synthetic" : "Authentic Voice"}
            </h2>
            <p className="mt-2 max-w-md text-sm text-slate-400">
              {isFake
                ? "Acoustic patterns resemble AI-generated or cloned speech — treat as a potential vishing threat."
                : "No strong synthetic artifacts detected. Still verify unexpected requests through official channels."}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-medium ${badge}`}>
                {result.label}
              </span>
              {result.filename && (
                <span className="font-mono text-xs text-slate-500">{result.filename}</span>
              )}
              <span className="font-mono text-xs text-slate-600">{result.processing_ms} ms</span>
            </div>
          </div>
          <ConfidenceGauge confidence={result.confidence} verdict={result.verdict} />
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Indicators */}
        <div className="panel p-5">
          <h3 className="font-display text-base font-semibold">Key indicators</h3>
          <p className="mb-4 text-xs text-slate-400">Forensic cues from the acoustic pipeline</p>
          <ul className="space-y-2">
            {result.indicators?.map((ind, i) => (
              <li key={i} className={`rounded-xl border px-3 py-2.5 ${SEV[ind.severity] || SEV.low}`}>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium">{ind.label}</span>
                  <span className="font-mono text-[10px] uppercase opacity-70">{ind.severity}</span>
                </div>
                <p className="mt-1 text-xs opacity-80">{ind.detail}</p>
              </li>
            ))}
          </ul>

          {result.features_summary && (
            <div className="mt-4 grid grid-cols-2 gap-2 border-t border-slate-700/60 pt-4 font-mono text-[11px] text-slate-400">
              {Object.entries(result.features_summary).map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2 rounded-lg bg-ink-800/50 px-2 py-1.5">
                  <span className="truncate text-slate-500">{k}</span>
                  <span className="text-slate-300">{String(v)}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Spectrogram */}
        <div className="panel p-5">
          <h3 className="mb-1 font-display text-base font-semibold">Mel spectrogram</h3>
          <p className="mb-4 text-xs text-slate-400">Time–frequency energy map of the clip</p>
          <Spectrogram spectrogram={result.spectrogram} />
        </div>
      </div>

      <PhishingFlags
        flags={result.phishing_flags}
        riskScore={result.phishing_risk_score}
        transcript={result.transcript}
      />
    </div>
  );
}
