import { useEffect, useState } from 'react'
import { analyticsAPI } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis } from 'recharts'
import { Trophy, Loader, AlertCircle } from 'lucide-react'

const METRIC_LABELS = { accuracy: 'Accuracy', precision: 'Precision', recall: 'Recall', f1_score: 'F1 Score', roc_auc: 'ROC-AUC' }

export default function Models() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    analyticsAPI.models()
      .then(({ data: d }) => setData(d))
      .catch(() => setError('No model metrics found. Please run the training script first.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div style={{ display: 'flex', justifyContent: 'center', padding: 80 }}><Loader size={32} className="spinner" color="var(--accent-blue)" /></div>

  if (error) return (
    <div className="page-wrapper" style={{ textAlign: 'center', paddingTop: 80 }}>
      <AlertCircle size={40} color="var(--accent-amber)" style={{ margin: '0 auto 16px' }} />
      <h3 style={{ marginBottom: 8 }}>Models not trained yet</h3>
      <p style={{ color: 'var(--text-secondary)', maxWidth: 460, margin: '0 auto' }}>{error}</p>
      <code style={{ display: 'block', marginTop: 20, padding: '12px 20px', background: 'var(--bg-card)', borderRadius: 8, border: '1px solid var(--border)', fontSize: '0.85rem', color: 'var(--accent-green)' }}>
        cd ReviewGuard-AI/backend && python -m training.train
      </code>
    </div>
  )

  const chartData = data.models.map(m => ({
    name: m.model_name.replace('TF-IDF + ', '').replace(' (Primary)', ''),
    Accuracy: +(m.accuracy * 100).toFixed(1),
    'F1 Score': +(m.f1_score * 100).toFixed(1),
    'ROC-AUC': +(m.roc_auc * 100).toFixed(1),
  }))

  const radarData = Object.entries(METRIC_LABELS).map(([key, label]) => ({
    metric: label,
    ...Object.fromEntries(data.models.map(m => [
      m.model_name.replace('TF-IDF + ', '').replace(' (Primary)', ''),
      +(m[key] * 100).toFixed(1),
    ])),
  }))

  const colors = ['var(--accent-blue)', 'var(--accent-green)', 'var(--accent-amber)']

  return (
    <div className="page-wrapper">
      <div style={{ marginBottom: 36 }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 10 }}>
          Model <span className="gradient-text">Comparison</span>
        </h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, color: 'var(--text-secondary)' }}>
          <span>Best model: </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, color: 'var(--accent-amber)', fontWeight: 700 }}>
            <Trophy size={16} />{data.best_model}
          </span>
          {data.trained_at && <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>· Trained {new Date(data.trained_at).toLocaleDateString()}</span>}
        </div>
      </div>

      {/* Comparison table */}
      <div className="glass-card" style={{ marginBottom: 28, overflow: 'hidden' }}>
        <table className="tl-table">
          <thead>
            <tr>
              <th>Model</th>
              <th>Accuracy</th>
              <th>Precision</th>
              <th>Recall</th>
              <th>F1 Score</th>
              <th>ROC-AUC</th>
              <th>Train Time</th>
            </tr>
          </thead>
          <tbody>
            {data.models.map((m) => {
              const isBest = m.model_name === data.best_model
              return (
                <tr key={m.model_name}>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      {isBest && <Trophy size={14} color="var(--accent-amber)" />}
                      <span style={{ fontWeight: isBest ? 700 : 400, color: isBest ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
                        {m.model_name}
                      </span>
                    </div>
                  </td>
                  {['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc'].map(k => (
                    <td key={k} style={{ fontWeight: isBest ? 700 : 400, color: isBest && k === 'f1_score' ? 'var(--accent-blue)' : 'var(--text-primary)' }}>
                      {(m[k] * 100).toFixed(2)}%
                    </td>
                  ))}
                  <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{m.training_time_seconds}s</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Bar chart */}
      <div className="glass-card" style={{ padding: 28, marginBottom: 24 }}>
        <div style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: 20 }}>Performance Comparison</div>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={chartData} barGap={4}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
            <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
            <YAxis domain={[50, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} unit="%" />
            <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, color: 'var(--text-primary)' }} />
            <Bar dataKey="Accuracy" fill={colors[0]} radius={[4,4,0,0]} />
            <Bar dataKey="F1 Score" fill={colors[1]} radius={[4,4,0,0]} />
            <Bar dataKey="ROC-AUC" fill={colors[2]} radius={[4,4,0,0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
