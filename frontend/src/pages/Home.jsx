import { Link } from 'react-router-dom'
import { Shield, Zap, Brain, BarChart3, Upload, Clock, ArrowRight, CheckCircle } from 'lucide-react'

const features = [
  { icon: Brain, title: 'AI-Powered Detection', desc: 'TF-IDF + LinearSVC trained on 40k real and fake reviews. Over 88% accuracy with calibrated probability scores.', color: 'var(--accent-blue)' },
  { icon: Zap, title: 'Explainable AI', desc: 'See exactly which keywords triggered the prediction. Understand why a review is suspicious with human-readable explanations.', color: 'var(--accent-purple)' },
  { icon: Shield, title: 'Trust Score', desc: 'Multi-signal credibility score (0–100) combining model confidence, sentiment consistency, and linguistic quality signals.', color: 'var(--accent-green)' },
  { icon: BarChart3, title: 'Sentiment Analysis', desc: 'VADER sentiment detection with rating-text consistency checking. A 5-star negative review is automatically flagged.', color: 'var(--accent-amber)' },
  { icon: Upload, title: 'Batch CSV Upload', desc: 'Upload thousands of reviews at once. Get fake percentage, average trust score, and a suspicious review list instantly.', color: 'var(--accent-red)' },
  { icon: Clock, title: 'Analysis History', desc: 'Every prediction is stored and searchable. Track patterns over time and export results for further analysis.', color: 'var(--accent-blue)' },
]

const stats = [
  { value: '88%+', label: 'Detection Accuracy' },
  { value: '40k', label: 'Training Reviews' },
  { value: '<100ms', label: 'Inference Time' },
  { value: '6 Models', label: 'Compared & Benchmarked' },
]

export default function Home() {
  return (
    <div className="page-wrapper">
      {/* Hero */}
      <div style={{ textAlign: 'center', padding: '80px 0 60px', maxWidth: 760, margin: '0 auto' }}>
        <div style={{
          display: 'inline-flex', alignItems: 'center', gap: 8,
          padding: '6px 16px',
          background: 'var(--accent-blue-dim)',
          border: '1px solid rgba(79,142,247,0.25)',
          borderRadius: 99,
          fontSize: '0.8rem', fontWeight: 600, color: 'var(--accent-blue)',
          marginBottom: 28,
        }}>
          <Shield size={13} />
          AI-Powered Fake Review Detection
        </div>

        <h1 style={{ fontSize: 'clamp(2.4rem, 6vw, 4rem)', fontWeight: 900, lineHeight: 1.1, marginBottom: 24 }}>
          See Through<br />
          <span className="gradient-text">Fake Reviews</span>
        </h1>

        <p style={{ fontSize: '1.1rem', color: 'var(--text-secondary)', lineHeight: 1.7, marginBottom: 40, maxWidth: 560, margin: '0 auto 40px' }}>
          ReviewGuard-AI uses machine learning to detect computer-generated fake product reviews with explainable AI, sentiment analysis, and multi-signal trust scoring.
        </p>

        <div style={{ display: 'flex', gap: 14, justifyContent: 'center', flexWrap: 'wrap' }}>
          <Link to="/predict" className="btn-primary" style={{ fontSize: '0.95rem', padding: '14px 32px' }}>
            Analyse a Review <ArrowRight size={16} />
          </Link>
          <Link to="/upload" className="btn-secondary" style={{ fontSize: '0.95rem', padding: '14px 32px' }}>
            <Upload size={16} /> Upload CSV
          </Link>
        </div>
      </div>

      {/* Stats bar */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 1,
        background: 'var(--border)',
        borderRadius: 16, overflow: 'hidden',
        marginBottom: 80,
      }}>
        {stats.map(({ value, label }) => (
          <div key={label} style={{ background: 'var(--bg-card)', padding: '24px 20px', textAlign: 'center' }}>
            <div style={{ fontSize: '1.8rem', fontWeight: 800 }} className="gradient-text">{value}</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 4 }}>{label}</div>
          </div>
        ))}
      </div>

      {/* Features grid */}
      <div style={{ marginBottom: 80 }}>
        <h2 style={{ textAlign: 'center', fontSize: '1.8rem', fontWeight: 800, marginBottom: 48 }}>
          Everything you need to <span className="gradient-text">trust reviews</span>
        </h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 20 }}>
          {features.map(({ icon: Icon, title, desc, color }) => (
            <div key={title} className="glass-card" style={{ padding: 28 }}>
              <div style={{
                width: 44, height: 44, borderRadius: 12, marginBottom: 18,
                background: `${color}20`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                border: `1px solid ${color}30`,
              }}>
                <Icon size={20} color={color} />
              </div>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 8 }}>{title}</h3>
              <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>{desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* CTA */}
      <div style={{
        padding: '60px 40px', borderRadius: 24,
        background: 'linear-gradient(135deg, rgba(79,142,247,0.12), rgba(155,89,232,0.12))',
        border: '1px solid rgba(79,142,247,0.2)',
        textAlign: 'center',
      }}>
        <h2 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 14 }}>Ready to detect fake reviews?</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 32 }}>No signup required. Paste any review and get instant results.</p>
        <Link to="/predict" className="btn-primary" style={{ fontSize: '1rem', padding: '14px 36px' }}>
          Try it now — it's free <ArrowRight size={16} />
        </Link>
      </div>
    </div>
  )
}
