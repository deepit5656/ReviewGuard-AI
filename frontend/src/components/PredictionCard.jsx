/**
 * PredictionCard — the main result display after a single review analysis.
 * Shows all signals: prediction, trust score, sentiment, explanation, flags.
 */
import { AlertTriangle, CheckCircle, Tag, Info, XCircle } from 'lucide-react'
import TrustScoreGauge from './TrustScoreGauge'

const SeverityIcon = ({ severity }) => {
  if (severity === 'high') return <XCircle size={13} color="var(--accent-red)" />
  if (severity === 'medium') return <AlertTriangle size={13} color="var(--accent-amber)" />
  return <Info size={13} color="var(--text-muted)" />
}

export default function PredictionCard({ result }) {
  const isFake = result.prediction === 'FAKE'

  return (
    <div className="animate-fade-in-up" style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Header row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: 20, alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
            {isFake
              ? <XCircle size={22} color="var(--accent-red)" />
              : <CheckCircle size={22} color="var(--accent-green)" />
            }
            <h3 style={{ fontSize: '1.3rem', fontWeight: 700, color: isFake ? 'var(--accent-red)' : 'var(--accent-green)' }}>
              {isFake ? 'Likely Fake Review' : 'Likely Genuine Review'}
            </h3>
          </div>

          {/* Confidence bar */}
          <div style={{ marginBottom: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              <span>Model Confidence</span>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{(result.confidence * 100).toFixed(1)}%</span>
            </div>
            <div className="confidence-bar-track">
              <div
                className="confidence-bar-fill"
                style={{
                  width: `${result.confidence * 100}%`,
                  background: isFake
                    ? 'linear-gradient(90deg, var(--accent-red), #ff8fa3)'
                    : 'linear-gradient(90deg, var(--accent-green), #67e8c4)',
                }}
              />
            </div>
          </div>

          {/* Sentiment */}
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 12 }}>
            <span className={`badge badge-${result.sentiment.toLowerCase()}`}>
              Sentiment: {result.sentiment}
            </span>
            {result.explanation?.rating_sentiment_mismatch && (
              <span className="badge badge-high">
                <AlertTriangle size={10} /> Rating Mismatch
              </span>
            )}
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', alignSelf: 'center' }}>
              {result.word_count} words
            </span>
          </div>
        </div>

        {/* Trust Score Gauge */}
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginBottom: 6, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Trust Score</div>
          <TrustScoreGauge score={result.trust_score} size={120} />
        </div>
      </div>

      {/* Explanation */}
      {result.explanation && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          {/* Fake keywords */}
          {result.explanation.top_fake_keywords?.length > 0 && (
            <div style={{ padding: 16, background: 'var(--accent-red-dim)', borderRadius: 12, border: '1px solid rgba(244,92,122,0.2)' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--accent-red)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
                <AlertTriangle size={12} /> Suspicious Keywords
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {result.explanation.top_fake_keywords.map((kw, i) => (
                  <span key={i} style={{
                    padding: '2px 8px', background: 'rgba(244,92,122,0.15)',
                    border: '1px solid rgba(244,92,122,0.3)', borderRadius: 6,
                    fontSize: '0.78rem', color: 'var(--accent-red)',
                    fontFamily: 'JetBrains Mono, monospace',
                  }}>{kw}</span>
                ))}
              </div>
            </div>
          )}

          {/* Genuine keywords */}
          {result.explanation.top_genuine_keywords?.length > 0 && (
            <div style={{ padding: 16, background: 'var(--accent-green-dim)', borderRadius: 12, border: '1px solid rgba(34,211,164,0.2)' }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--accent-green)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
                <CheckCircle size={12} /> Credibility Signals
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {result.explanation.top_genuine_keywords.map((kw, i) => (
                  <span key={i} style={{
                    padding: '2px 8px', background: 'rgba(34,211,164,0.1)',
                    border: '1px solid rgba(34,211,164,0.3)', borderRadius: 6,
                    fontSize: '0.78rem', color: 'var(--accent-green)',
                    fontFamily: 'JetBrains Mono, monospace',
                  }}>{kw}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Reasons */}
      {result.explanation?.reasons?.length > 0 && (
        <div style={{ padding: 16, background: 'rgba(255,255,255,0.03)', borderRadius: 12, border: '1px solid var(--border)' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 10, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Analysis Explanation
          </div>
          <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: 8 }}>
            {result.explanation.reasons.map((r, i) => (
              <li key={i} style={{ display: 'flex', gap: 10, fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                <span style={{ color: 'var(--accent-blue)', marginTop: 2, flexShrink: 0 }}>→</span>
                {r}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Suspicious flags */}
      {result.explanation?.suspicious_flags?.length > 0 && (
        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 10, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Detected Flags
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {result.explanation.suspicious_flags.map((f, i) => (
              <span key={i} className={`badge badge-${f.severity}`}>
                <SeverityIcon severity={f.severity} />
                {f.flag}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
