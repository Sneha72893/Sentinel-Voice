const RISK_STYLE = {
  critical: "border-rose-500/50 bg-rose-500/15 text-rose-300",
  high: "border-orange-500/40 bg-orange-500/10 text-orange-300",
  medium: "border-amber-500/40 bg-amber-500/10 text-amber-200",
  low: "border-slate-500/40 bg-slate-500/10 text-slate-300",
};

/**
 * Vishing / social-engineering keyword flags + risk meter.
 */
export default function PhishingFlags({ flags = [], riskScore = 0, transcript }) {
  const hasTranscript = Boolean(transcript);

  return (
    <div className="panel p-5 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-display text-base font-semibold">Vishing language scan</h3>
          <p className="text-xs text-slate-400">
            Social-engineering keywords often used in voice phishing
          </p>
        </div>
        <div className="text-right">
          <p className="font-mono text-2xl font-medium text-slate-100">{riskScore.toFixed(0)}</p>
          <p className="text-[10px] uppercase tracking-wider text-slate-500">risk score</p>
        </div>
      </div>

      {/* Risk bar */}
      <div className="h-2 overflow-hidden rounded-full bg-ink-700">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{
            width: `${Math.min(100, riskScore)}%`,
            background:
              riskScore >= 70
                ? "linear-gradient(90deg,#f43f5e,#fb7185)"
                : riskScore >= 35
                  ? "linear-gradient(90deg,#f59e0b,#fbbf24)"
                  : "linear-gradient(90deg,#34d399,#2dd4bf)",
          }}
        />
      </div>

      {hasTranscript ? (
        <div className="rounded-xl border border-slate-700/60 bg-ink-800/60 p-3">
          <p className="mb-1 text-[10px] uppercase tracking-wider text-slate-500">Transcript</p>
          <p className="text-sm leading-relaxed text-slate-300">&ldquo;{transcript}&rdquo;</p>
        </div>
      ) : (
        <p className="text-sm text-slate-500">
          No transcript available (offline STT or unclear speech). Acoustic deepfake analysis still applies.
        </p>
      )}

      {flags.length === 0 ? (
        <p className="text-sm text-signal-safe">No common vishing phrases detected.</p>
      ) : (
        <ul className="space-y-2">
          {flags.map((f, i) => (
            <li
              key={`${f.keyword}-${i}`}
              className={`rounded-xl border px-3 py-2 text-sm ${RISK_STYLE[f.risk] || RISK_STYLE.low}`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium">{f.keyword}</span>
                <span className="font-mono text-[10px] uppercase opacity-80">
                  {f.category} · {f.risk}
                </span>
              </div>
              {f.context && (
                <p className="mt-1 text-xs opacity-80">{f.context}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
