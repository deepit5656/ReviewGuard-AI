/**
 * TrustScore Gauge — animated circular gauge component.
 * Renders a score from 0-100 with color-coded arcs.
 */
export default function TrustScoreGauge({ score, size = 140 }) {
  const radius = (size - 20) / 2
  const circumference = radius * Math.PI // half circle
  const filled = (score / 100) * circumference

  const getColor = (s) => {
    if (s >= 75) return 'var(--accent-green)'
    if (s >= 50) return 'var(--accent-blue)'
    if (s >= 30) return 'var(--accent-amber)'
    return 'var(--accent-red)'
  }

  const getLabel = (s) => {
    if (s >= 75) return 'High Trust'
    if (s >= 50) return 'Moderate'
    if (s >= 30) return 'Low Trust'
    return 'Very Low'
  }

  const color = getColor(score)
  const cx = size / 2
  const cy = size / 2

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
      <svg width={size} height={size / 2 + 20} viewBox={`0 0 ${size} ${size / 2 + 20}`}>
        {/* Track */}
        <path
          d={`M 10 ${cy} A ${radius} ${radius} 0 0 1 ${size - 10} ${cy}`}
          fill="none"
          stroke="rgba(255,255,255,0.08)"
          strokeWidth="10"
          strokeLinecap="round"
        />
        {/* Fill */}
        <path
          d={`M 10 ${cy} A ${radius} ${radius} 0 0 1 ${size - 10} ${cy}`}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={`${filled} ${circumference}`}
          style={{ transition: 'stroke-dasharray 1s cubic-bezier(0.4,0,0.2,1), stroke 0.3s' }}
          filter={`drop-shadow(0 0 6px ${color}88)`}
        />
        {/* Score text */}
        <text x={cx} y={cy - 2} textAnchor="middle" fill="var(--text-primary)" fontSize={size * 0.22} fontWeight="800" fontFamily="Inter">
          {Math.round(score)}
        </text>
      </svg>
      <div style={{ fontSize: '0.75rem', fontWeight: 600, color, marginTop: -4 }}>{getLabel(score)}</div>
    </div>
  )
}
