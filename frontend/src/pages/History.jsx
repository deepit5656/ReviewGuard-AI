import { useEffect, useState } from 'react'
import { historyAPI } from '../services/api'
import { Clock, Search, Trash2, ChevronLeft, ChevronRight, Loader, AlertCircle } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'

const formatDate = (dt) => new Date(dt).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })

export default function History() {
  const { user } = useAuth()
  const [items, setItems] = useState([])
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)

  const fetchHistory = (p = 1) => {
    setLoading(true)
    historyAPI.list({ page: p, page_size: 15, analysis_type: filter || undefined })
      .then(({ data }) => {
        setItems(data.items)
        setPages(data.pages)
        setTotal(data.total)
        setPage(p)
      })
      .catch(() => toast.error('Failed to load history'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { fetchHistory(1) }, [filter])

  const handleDelete = async (id) => {
    try {
      await historyAPI.delete(id)
      toast.success('Deleted')
      fetchHistory(page)
    } catch {
      toast.error('Failed to delete')
    }
  }

  return (
    <div className="page-wrapper">
      <div style={{ marginBottom: 36 }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 10 }}>
          Analysis <span className="gradient-text">History</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)' }}>
          {user ? 'Your previous analyses.' : 'All recent analyses — sign in to see only yours.'}
        </p>
      </div>

      {/* Filter */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 24 }}>
        {['', 'single', 'batch'].map((f) => (
          <button
            key={f}
            className={filter === f ? 'btn-primary' : 'btn-secondary'}
            style={{ padding: '7px 18px', fontSize: '0.85rem' }}
            onClick={() => setFilter(f)}
          >
            {f === '' ? 'All' : f === 'single' ? 'Single Reviews' : 'Batch Uploads'}
          </button>
        ))}
        <div style={{ marginLeft: 'auto', fontSize: '0.8rem', color: 'var(--text-muted)', alignSelf: 'center' }}>
          {total} total
        </div>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <Loader size={28} className="spinner" color="var(--accent-blue)" />
        </div>
      ) : items.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '60px 20px', background: 'var(--bg-card)', borderRadius: 16, border: '1px solid var(--border)' }}>
          <Clock size={40} color="var(--text-muted)" style={{ margin: '0 auto 16px' }} />
          <h3 style={{ marginBottom: 8 }}>No history yet</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: 20 }}>Start by analysing a review or uploading a CSV.</p>
          <Link to="/predict" className="btn-primary">Go to Predict</Link>
        </div>
      ) : (
        <>
          <div className="glass-card" style={{ overflow: 'hidden' }}>
            <table className="tl-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Content</th>
                  <th>Result</th>
                  <th>Trust</th>
                  <th>Date</th>
                  {user && <th></th>}
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item._id}>
                    <td>
                      <span className={`badge ${item.type === 'batch' ? 'badge-neutral' : item.prediction === 'FAKE' ? 'badge-fake' : 'badge-genuine'}`} style={{ fontSize: '0.7rem' }}>
                        {item.type === 'batch' ? 'Batch' : 'Single'}
                      </span>
                    </td>
                    <td style={{ maxWidth: 300, color: 'var(--text-secondary)', fontSize: '0.82rem', lineHeight: 1.4 }}>
                      {item.type === 'batch'
                        ? <><strong style={{ color: 'var(--text-primary)' }}>{item.filename}</strong><br />{item.total_reviews} reviews</>
                        : item.review_text?.slice(0, 80) + (item.review_text?.length > 80 ? '…' : '')
                      }
                    </td>
                    <td>
                      {item.prediction && <span className={`badge badge-${item.prediction?.toLowerCase()}`}>{item.prediction}</span>}
                    </td>
                    <td style={{ fontWeight: 700, color: item.trust_score >= 70 ? 'var(--accent-green)' : item.trust_score >= 40 ? 'var(--accent-amber)' : 'var(--accent-red)' }}>
                      {item.trust_score != null ? `${item.trust_score}/100` : `${item.avg_trust_score ?? '—'}/100`}
                    </td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                      {formatDate(item.created_at)}
                    </td>
                    {user && (
                      <td>
                        <button
                          onClick={() => handleDelete(item._id)}
                          style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: 6 }}
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {pages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'center', gap: 10, marginTop: 24 }}>
              <button className="btn-secondary" style={{ padding: '7px 14px' }} disabled={page <= 1} onClick={() => fetchHistory(page - 1)}>
                <ChevronLeft size={15} />
              </button>
              <span style={{ alignSelf: 'center', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                Page {page} of {pages}
              </span>
              <button className="btn-secondary" style={{ padding: '7px 14px' }} disabled={page >= pages} onClick={() => fetchHistory(page + 1)}>
                <ChevronRight size={15} />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
