import { useState, useEffect } from 'react'

const API = 'http://localhost:5000'
const CURRENCIES = ['EUR', 'USD', 'GBP', 'CHF', 'RSD', 'CAD', 'AUD']

const CUSTOMER_VERDICT = {
  CLEAR:   { icon: '✅', title: 'Payment Submitted', color: '#059669',
              msg: 'Your payment has been accepted and is being processed. You will receive a confirmation shortly.' },
  REVIEW:  { icon: '⏳', title: 'Payment Under Review', color: '#d97706',
              msg: 'Your payment requires additional verification. Our team will contact you within 1 business day.' },
  BLOCKED: { icon: '⏳', title: 'Payment Under Review', color: '#d97706',
              msg: 'Your payment requires additional verification. Our team will contact you within 1 business day.' },
}

function Field({ label, required, children }) {
  return (
    <div className="form-field">
      <label className="form-label">{label}{required && <span className="req">*</span>}</label>
      {children}
    </div>
  )
}

export default function CustomerPage() {
  const [clients, setClients] = useState([])
  const [senderId, setSenderId] = useState('')
  const [form, setForm] = useState({
    name: '', country: '', bank: '', dob: '', passport: '',
    amount: '', currency: 'EUR', purpose: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch(`${API}/api/clients`)
      .then(r => r.json())
      .then(data => { setClients(data); if (data.length) setSenderId(data[0].id) })
      .catch(() => setError('Cannot connect to server'))
  }, [])

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.name || !form.country || !form.bank || !form.amount || !form.purpose) return
    setSubmitting(true)
    setError(null)
    try {
      const res = await fetch(`${API}/api/transaction`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sender_client_id: senderId,
          recipient: { name: form.name, country: form.country, bank: form.bank,
                       dob: form.dob, passport: form.passport },
          amount: parseFloat(form.amount),
          currency: form.currency,
          purpose: form.purpose,
        }),
      })
      const data = await res.json()
      setResult(data)
    } catch {
      setError('Failed to submit payment. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const sender = clients.find(c => c.id === senderId)

  // ── Result screen ──────────────────────────────────────────────────────────
  if (result) {
    const verdict = result.screening?.transaction_verdict || 'CLEAR'
    const cfg = CUSTOMER_VERDICT[verdict] || CUSTOMER_VERDICT.CLEAR
    return (
      <div className="cp-wrap">
        <div className="cp-result-card">
          <div className="cp-result-icon">{cfg.icon}</div>
          <h2 style={{ color: cfg.color, margin: '0 0 8px' }}>{cfg.title}</h2>
          <p className="cp-result-msg">{cfg.msg}</p>
          <div className="cp-result-details">
            <div className="cp-detail-row"><span>Reference</span><code>{result.id?.slice(0, 8).toUpperCase()}</code></div>
            <div className="cp-detail-row"><span>Amount</span><strong>{result.amount?.toLocaleString('de-DE')} {result.currency}</strong></div>
            <div className="cp-detail-row"><span>Recipient</span><strong>{result.recipient?.name}</strong></div>
            <div className="cp-detail-row"><span>Purpose</span><span>{result.purpose}</span></div>
            <div className="cp-detail-row"><span>Status</span><strong style={{ color: cfg.color }}>{result.payment_status}</strong></div>
          </div>
          <button className="cp-btn-secondary" onClick={() => setResult(null)}>Make Another Payment</button>
        </div>
      </div>
    )
  }

  // ── Payment form ───────────────────────────────────────────────────────────
  return (
    <div className="cp-wrap">
      <div className="cp-card">
        <div className="cp-card-header">
          <h2 className="cp-title">International Payment</h2>
          <p className="cp-subtitle">ISO 20022 Credit Transfer</p>
        </div>

        {error && <div className="cp-error">{error}</div>}

        <form onSubmit={handleSubmit} className="cp-form">
          {/* Debtor (sender) */}
          <div className="cp-section">
            <div className="cp-section-title">Debtor (You)</div>
            <Field label="Account Holder">
              <select className="form-input" value={senderId} onChange={e => setSenderId(e.target.value)}>
                {clients.map(c => (
                  <option key={c.id} value={c.id}>
                    {c.first_name} {c.last_name} — {c.country}
                  </option>
                ))}
              </select>
            </Field>
            {sender && (
              <div className="cp-sender-info">
                <span>{sender.address}, {sender.city}</span>
                <span>Passport: {sender.passport_number}</span>
                <span>DOB: {sender.date_of_birth}</span>
              </div>
            )}
          </div>

          {/* Creditor (recipient) */}
          <div className="cp-section">
            <div className="cp-section-title">Creditor (Recipient)</div>
            <div className="cp-grid-2">
              <Field label="Full Name" required>
                <input className="form-input" placeholder="e.g. Ivan Petrovic"
                  value={form.name} onChange={e => set('name', e.target.value)} required />
              </Field>
              <Field label="Country" required>
                <input className="form-input" placeholder="e.g. Serbia"
                  value={form.country} onChange={e => set('country', e.target.value)} required />
              </Field>
            </div>
            <Field label="Bank / Financial Institution" required>
              <input className="form-input" placeholder="e.g. OTP Bank"
                value={form.bank} onChange={e => set('bank', e.target.value)} required />
            </Field>
          </div>

          {/* Payment details */}
          <div className="cp-section">
            <div className="cp-section-title">Payment Details</div>
            <div className="cp-grid-2">
              <Field label="Amount" required>
                <input className="form-input" type="number" min="0.01" step="0.01"
                  placeholder="0.00" value={form.amount}
                  onChange={e => set('amount', e.target.value)} required />
              </Field>
              <Field label="Currency" required>
                <select className="form-input" value={form.currency}
                  onChange={e => set('currency', e.target.value)}>
                  {CURRENCIES.map(c => <option key={c}>{c}</option>)}
                </select>
              </Field>
            </div>
            <Field label="Purpose of Payment" required>
              <input className="form-input" placeholder="e.g. Consulting services"
                value={form.purpose} onChange={e => set('purpose', e.target.value)} required />
            </Field>
          </div>

          {/* Additional KYC */}
          <div className="cp-section">
            <div className="cp-section-title">Additional Verification <span className="cp-section-opt">(recommended for amounts over 1,000 EUR)</span></div>
            <div className="cp-grid-2">
              <Field label="Recipient Date of Birth">
                <input className="form-input" type="date" value={form.dob}
                  onChange={e => set('dob', e.target.value)} />
              </Field>
              <Field label="Recipient Passport Number">
                <input className="form-input" placeholder="e.g. RS8654321"
                  value={form.passport} onChange={e => set('passport', e.target.value)} />
              </Field>
            </div>
          </div>

          <button type="submit" className="cp-btn-primary" disabled={submitting}>
            {submitting ? 'Processing…' : 'Submit Payment'}
          </button>
        </form>
      </div>
    </div>
  )
}
