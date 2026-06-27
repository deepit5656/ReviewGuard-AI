import { useState, useCallback } from 'react'
import { predictAPI } from '../services/api'
import { Upload, FileText, CheckCircle, AlertTriangle, BarChart3, Loader, X } from 'lucide-react'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'
import toast from 'react-hot-toast'

const COLORS = ['var(--accent-red)', 'var(--accent-green)', 'var(--accent-amber)']

export default function UploadPage() {
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)

  const onDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer?.files[0] || e.target.files?.[0]
    if (f && f.name.endsWith('.csv')) {
      setFile(f)
      setResult(null)
    } else {
      toast.error('Please upload a .csv file')
    }
  }, [])

  const handleUpload = async () => {
    if (!file) return
    setLoading(true)
    try {
      const { data } = await predictAPI.upload(file)
      setResult(data)
      toast.success(`Analysed ${data.total_reviews} reviews`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  const pieData = result ? [
    { name: 'Fake', value: result.fake_count },
    { name: 'Genuine', value: result.genuine_count },
  ] : []

  const sentimentData = result ? Object.entries(result.sentiment_distribution || {}).map(([name, value]) => ({ name, value })) : []

  return (
    <div className="page-wrapper">
      <div style={{ marginBottom: 36 }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 10 }}>
          Batch CSV <span className="gradient-text">Analysis</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)' }}>Upload a CSV file with product reviews for bulk fake review detection.</p>
      </div>

      {!result ? (
        <div style={{ maxWidth: 600, margin: '0 auto' }}>
          {/* Drop zone */}
          <div
            onDrop={onDrop}
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onClick={() => document.getElementById('csv-input').click()}
            style={{
              border: `2px dashed ${dragging ? 'var(--accent-blue)' : 'var(--border-bright)'}`,
              borderRadius: 20,
              padding: '60px 40px',
              textAlign: 'center',
              cursor: 'pointer',
              background: dragging ? 'var(--accent-blue-dim)' : 'var(--bg-card)',
              transition: 'all 0.2s',
              marginBottom: 20,
            }}
          >
            <input id="csv-input" type="file" accept=".csv" style={{ display: 'none' }} onChange={onDrop} />
            <Upload size={40} color={dragging ? 'var(--accent-blue)' : 'var(--text-muted)'} style={{ margin: '0 auto 16px' }} />
            <div style={{ fontSize: '1rem', fontWeight: 600, marginBottom: 8 }}>
              {file ? file.name : 'Drop your CSV file here'}
            </div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              {file ? `${(file.size / 1024).toFixed(1)} KB` : 'or click to browse — CSV files only, max 10MB'}
            </div>
          </div>

          {file && (
            <div style={{ display: 'flex', gap: 10 }}>
              <button className="btn-secondary" style={{ flex: 1 }} onClick={() => setFile(null)}>
                <X size={15} /> Remove
              </button>
              <button className="btn-primary" style={{ flex: 2 }} onClick={handleUpload} disabled={loading}>
                {loading ? <><span className="spinner"><Loader size={15} /></span> Analysing...</> : <><BarChart3 size={15} /> Analyse Reviews</>}
              </button>
            </div>
          )}

          <div style={{ marginTop: 28, padding: 20, background: 'rgba(255,255,255,0.03)', borderRadius: 12, border: '1px solid var(--border)' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              CSV Format Guide
            </div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.7 }}>
              Your CSV should have a text column (named <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>text</code>, <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>review</code>, or <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>text_</code>) and optionally a <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>rating</code> column for consistency analysis.
            </div>
          </div>
        </div>
      ) : (
        <div className="animate-fade-in-up">
          {/* Summary cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 16, marginBottom: 28 }}>
            {[
              { label: 'Total Reviews', value: result.total_reviews, color: 'var(--accent-blue)' },
              { label: 'Fake Reviews', value: `${result.fake_count} (${result.fake_percentage}%)`, color: 'var(--accent-red)' },
              { label: 'Genuine Reviews', value: `${result.genuine_count} (${result.genuine_percentage}%)`, color: 'var(--accent-green)' },
              { label: 'Avg Trust Score', value: `${result.avg_trust_score}/100`, color: 'var(--accent-purple)' },
              { label: 'Duplicate Clusters', value: result.duplicate_clusters, color: 'var(--accent-amber)' },
            ].map(({ label, value, color }) => (
              <div key={label} className="stat-card">
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</div>
                <div style={{ fontSize: '1.5rem', fontWeight: 800, color }}>{value}</div>
              </div>
            ))}
          </div>

          {/* Charts */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 28 }}>
            <div className="glass-card" style={{ padding: 24 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: 16 }}>Fake vs Genuine</div>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" outerRadius={80} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                    {pieData.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="glass-card" style={{ padding: 24 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: 16 }}>Sentiment Distribution</div>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={sentimentData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8 }} />
                  <Bar dataKey="value" fill="var(--accent-blue)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Suspicious reviews table */}
          {result.suspicious_reviews?.length > 0 && (
            <div className="glass-card" style={{ padding: 24 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                <AlertTriangle size={16} color="var(--accent-red)" />
                Suspicious Reviews ({result.suspicious_reviews.length})
              </div>
              <div style={{ overflowX: 'auto' }}>
                <table className="tl-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Review Text</th>
                      <th>Prediction</th>
                      <th>Trust Score</th>
                      <th>Flags</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.suspicious_reviews.slice(0, 20).map((r) => (
                      <tr key={r.row_index}>
                        <td style={{ color: 'var(--text-muted)', width: 50 }}>{r.row_index + 1}</td>
                        <td style={{ maxWidth: 300, color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{r.review_text}</td>
                        <td><span className={`badge badge-${r.prediction.toLowerCase()}`}>{r.prediction}</span></td>
                        <td style={{ fontWeight: 600, color: r.trust_score < 40 ? 'var(--accent-red)' : 'var(--accent-amber)' }}>{r.trust_score}</td>
                        <td style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{r.flags?.join(', ') || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div style={{ marginTop: 20 }}>
            <button className="btn-secondary" onClick={() => { setResult(null); setFile(null) }}>
              ← Upload Another File
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
