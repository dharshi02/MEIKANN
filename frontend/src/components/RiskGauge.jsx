export default function RiskGauge({ score = 0, level = 'uncertain' }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 78;
  const stroke = 14;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const colorMap = {
    high: '#b91c1c',
    medium: '#b45309',
    low: '#0f766e',
    uncertain: '#475569',
  };
  const strokeColor = colorMap[level] || colorMap.uncertain;

  return (
    <div className="gauge-wrap" aria-label={`Risk score ${clamped} out of 100`}>
      <svg width="196" height="196" viewBox="0 0 196 196">
        <circle
          cx="98"
          cy="98"
          r={radius}
          fill="none"
          stroke="#e2eae8"
          strokeWidth={stroke}
        />
        <circle
          cx="98"
          cy="98"
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 98 98)"
          style={{ transition: 'stroke-dashoffset 0.8s cubic-bezier(0.22, 1, 0.36, 1)' }}
        />
        <text
          x="98"
          y="94"
          textAnchor="middle"
          fill="#0e1f22"
          fontSize="40"
          fontWeight="800"
          fontFamily="JetBrains Mono, monospace"
        >
          {clamped}
        </text>
        <text
          x="98"
          y="120"
          textAnchor="middle"
          fill="#62777c"
          fontSize="13"
          fontWeight="600"
          fontFamily="Plus Jakarta Sans, sans-serif"
        >
          / 100 RISK
        </text>
      </svg>
    </div>
  );
}
