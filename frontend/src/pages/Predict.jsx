import { useState } from 'react'
import { predictAPI } from '../services/api'
import PredictionCard from '../components/PredictionCard'
import { Send, Loader, RotateCcw, Lightbulb } from 'lucide-react'
import toast from 'react-hot-toast'

const EXAMPLES = [
  { label: 'Suspicious', text: 'This is the most AMAZING product I have ever purchased!!! Absolutely incredible!!! Highly recommend to everyone! Five stars! Must buy! Life changing! Best purchase ever!!!' },
  { label: 'Genuine', text: 'I bought this laptop stand three weeks ago and have used it daily. It holds my 15-inch MacBook Pro securely. Setup took about 5 minutes. The only issue is the cable management slot is slightly small for thicker USB-C cables. Overall solid build for the price.' },
  { label: 'Mismatch', text: 'The product arrived broken and the build quality is terrible. Plastic feels very cheap and the hinges are already wobbly after two days. Customer service was unresponsive. Very disappointed.', rating: 5 },
]

export default function Predict() {
  const [text, setText] = useState('')
  const [rating, setRating] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e?.preventDefault()
    if (!text.trim() || text.trim().length < 10) {
      toast.error('Please enter at least 10 characters')
      return
    }
    setLoading(true)
    setResult(null)
    try {
      const { data } = await predictAPI.single({
        review_text: text.trim(),
        rating: rating ? parseFloat(rating) : null,
      })
      setResult(data)
    } catch (err) {
      const msg = err.response?.data?.detail || 'Prediction failed. Is the backend running?'
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  const loadExample = (ex) => {
    setText(ex.text)
    setRating(ex.rating ? String(ex.rating) : '')
    setResult(null)
  }

  return (
    <div className="page-wrapper" style={{ maxWidth: 900 }}>
      {/* Header */}
      <div style={{ marginBottom: 36 }}>
        <h1 style={{ fontSize: '2rem', fontWeight: 800, marginBottom: 10 }}>
          Live Review <span className="gradient-text">Analysis</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)' }}>
          Paste any product review to get an instant AI prediction with full explanation.
        </p>
      </div>

      {/* Example buttons */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
        <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', alignSelf: 'center', marginRight: 4 }}>
          <Lightbulb size={13} style={{ marginRight: 4 }} />
          Try an example:
        </span>
        {EXAMPLES.map((ex) => (
          <button key={ex.label} className="btn-secondary" style={{ padding: '5px 14px', fontSize: '0.8rem' }} onClick={() => loadExample(ex)}>
            {ex.label}
          </button>
        ))}
      </div>

      {/* Form */}
      <div className="glass-card" style={{ padding: 28, marginBottom: 24 }}>
        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 16 }}>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              Review Text *
            </label>
            <textarea
              className="textarea-field"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste or type a product review here..."
              style={{ minHeight: 180 }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6, fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <span>Minimum 10 characters</span>
              <span>{text.length} / 5000</span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: 16, alignItems: 'flex-end' }}>
            <div style={{ flex: 1 }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Star Rating (optional)
              </label>
              <select
                className="input-field"
                value={rating}
                onChange={(e) => setRating(e.target.value)}
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                <option value="">Select rating...</option>
                {[1, 2, 3, 4, 5].map(n => (
                  <option key={n} value={n}>{n} star{n > 1 ? 's' : ''}</option>
                ))}
              </select>
            </div>

            <div style={{ display: 'flex', gap: 10 }}>
              {result && (
                <button type="button" className="btn-secondary" onClick={() => { setResult(null); setText(''); setRating('') }}>
                  <RotateCcw size={15} /> Reset
                </button>
              )}
              <button type="submit" className="btn-primary" disabled={loading} style={{ padding: '12px 32px' }}>
                {loading ? <span className="spinner"><Loader size={16} /></span> : <Send size={16} />}
                {loading ? 'Analysing...' : 'Analyse Review'}
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Result */}
      {result && (
        <div className="glass-card" style={{ padding: 28 }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 20, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Analysis Results
          </div>
          <PredictionCard result={result} />
        </div>
      )}
    </div>
  )
}
