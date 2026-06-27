import { useEffect, useState } from 'react'
import { analyticsAPI } from '../services/api'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend, RadarChart, Radar, PolarGrid, PolarAngleAxis } from 'recharts'
import { Shield, AlertCircle, CheckCircle, TrendingUp, Loader } from 'lucide-react'

const FAKE_COLOR = 'var(--accent-red)'
const GENUINE_COLOR = 'var(--accent-green)'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    analyticsAPI.dashboard()
      .then(({ data }) => setStats(data))
      .catch(() => setError('Could not load dashboard. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: 300 }}>
      <Loader size={32} className="spinner" color="var(--accent-blue)" />
    </div>
  )

  if (error) return (
    <div className="page-wrapper" style={{ textAlign: 'center', paddingTop: 60 }}>
      <AlertCircle size={40} color="var(--accent-red)" style={{ margin: '0 auto 16px' }} />
      <p style={{ color: 'var(--text-secondary)' }}>{error}</p>
    </div>
  )

  if (!stats) return null

  const pieData = [
    { name: 'Fake', value: stats.total_fake },
    { name: 'Genuine', value: stats.total_genuine },
  ]

  const statCards = [
    { label: 'Total Analyses', value: stats.total_analyses, icon: Shield, color: 'var(--accent-blue)' },
    { label: 'Fake Reviews', value: stats.total_fake, icon: AlertCircle, color: 'var(--accent-red)' },
    { label: 'Genuine Reviews', value: stats.total_genuine, icon: CheckCircle, color: 'var(--accent-green)' },
    { label: 'Avg Trust Score', value: `${stats.avg_trust_score}/100`, icon: TrendingUp, color: 'var(--accent-purple)' },
  ]

  return (
    <div className="page-wrapper">
      <div style={{ marginBottom: 36 }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 10 }}>
          Analytics <span className="gradient-text">Dashboard</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)' }}>Aggregate statistics from all your analyses.</p>
      </div>

      {/* Stat cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16, marginBottom: 28 }}>
        {statCards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="stat-card" style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <div style={{ width: 48, height: 48, borderRadius: 14, background: `${color}20`, border: `1px solid ${color}30`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
              <Icon size={22} color={color} />
            </div>
            <div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, color }}>{value}</div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 24 }}>
        {/* Pie chart */}
        <div className="glass-card" style={{ padding: 28 }}>
          <div style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: 20 }}>Prediction Breakdown</div>
          {stats.total_analyses > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value">
                  <Cell fill={FAKE_COLOR} />
                  <Cell fill={GENUINE_COLOR} />
                </Pie>
                <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, color: 'var(--text-primary)' }} />
                <Legend formatter={(v) => <span style={{ color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{v}</span>} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div style={{ height: 240, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.9rem' }}>
              No data yet — run some analyses first
            </div>
          )}
        </div>

        {/* Percentage bar */}
        <div className="glass-card" style={{ padding: 28 }}>
          <div style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: 24 }}>Fake vs Genuine Rate</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
            {[
              { label: 'Fake', pct: stats.fake_percentage, color: FAKE_COLOR },
              { label: 'Genuine', pct: stats.genuine_percentage, color: GENUINE_COLOR },
            ].map(({ label, pct, color }) => (
              <div key={label}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: '0.85rem' }}>
                  <span style={{ color: 'var(--text-secondary)', fontWeight: 500 }}>{label} Reviews</span>
                  <span style={{ fontWeight: 700, color }}>{pct}%</span>
                </div>
                <div className="confidence-bar-track" style={{ height: 12 }}>
                  <div className="confidence-bar-fill" style={{ width: `${pct}%`, background: color }} />
                </div>
              </div>
            ))}
            <div style={{ paddingTop: 12, borderTop: '1px solid var(--border)' }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 8 }}>Average Confidence</div>
              <div className="confidence-bar-track" style={{ height: 8 }}>
                <div className="confidence-bar-fill" style={{ width: `${(stats.avg_confidence || 0) * 100}%`, background: 'linear-gradient(90deg, var(--accent-blue), var(--accent-purple))' }} />
              </div>
              <div style={{ textAlign: 'right', fontSize: '0.8rem', color: 'var(--accent-blue)', marginTop: 4, fontWeight: 600 }}>
                {((stats.avg_confidence || 0) * 100).toFixed(1)}%
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* No data state */}
      {stats.total_analyses === 0 && (
        <div style={{ textAlign: 'center', padding: '40px 20px', background: 'var(--bg-card)', borderRadius: 16, border: '1px solid var(--border)' }}>
          <Shield size={40} color="var(--text-muted)" style={{ margin: '0 auto 16px' }} />
          <h3 style={{ marginBottom: 8 }}>No analyses yet</h3>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Head to the <strong>Predict</strong> or <strong>Upload</strong> pages to start analysing reviews.
          </p>
        </div>
      )}
    </div>
  )
}
