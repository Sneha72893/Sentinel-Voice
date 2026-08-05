/**
 * Semi-circular confidence gauge (SVG).
 */
export default function ConfidenceGauge({ confidence, verdict }) {
  const isFake = verdict === "deepfake";
  const color = isFake ? "#f43f5e" : "#34d399";
  const track = "#1e293b";
  // Arc from 180° → 0° (bottom-left to bottom-right via top)
  const r = 70;
  const cx = 90;
  const cy = 88;
  const circumference = Math.PI * r; // half circle
  const progress = Math.min(100, Math.max(0, confidence)) / 100;
  const dash = circumference * progress;

  return (
    <div className="flex flex-col items-center">
      <svg width="180" height="110" viewBox="0 0 180 110" className="overflow-visible">
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none"
          stroke={track}
          strokeWidth="12"
          strokeLinecap="round"
        />
        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none"
          stroke={color}
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circumference}`}
          style={{ transition: "stroke-dasharray 0.8s ease" }}
        />
        <text
          x={cx}
          y={cy - 8}
          textAnchor="middle"
          className="fill-slate-100"
          style={{ fontFamily: "Syne, sans-serif", fontSize: 28, fontWeight: 700 }}
        >
          {confidence.toFixed(1)}%
        </text>
        <text
          x={cx}
          y={cy + 14}
          textAnchor="middle"
          style={{ fontFamily: "DM Sans, sans-serif", fontSize: 11, fill: "#94a3b8" }}
        >
          confidence
        </text>
      </svg>
    </div>
  );
}
