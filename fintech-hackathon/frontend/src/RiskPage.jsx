import { useState, useEffect, useCallback } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell, ResponsiveContainer,
  PieChart, Pie, Legend,
  LineChart, Line,
} from 'recharts'

const API = 'http://localhost:5000'

const RISK_COLOR = {
  CRITICAL: '#dc2626',
  HIGH:     '#f97316',
  MEDIUM:   '#f59e0b',
  LOW:      '#22c55e',
}
const RISK_BG = {
  CRITICAL: '#fef2f2',
  HIGH:     '#fff7ed',
  MEDIUM:   '#fffbeb',
  LOW:      '#f0fdf4',
}

const EVENT_TYPES = [
  ['WAR',                     '+20 — WAR'],
  ['MILITARY_ESCALATION',     '+15 — MILITARY_ESCALATION'],
  ['EU_SANCTIONS_DISCUSSION', '+15 — EU_SANCTIONS_DISCUSSION'],
  ['US_SANCTIONS_DISCUSSION', '+15 — US_SANCTIONS_DISCUSSION'],
  ['UN_EMERGENCY_MEETING',    '+10 — UN_EMERGENCY_MEETING'],
  ['ASSET_FREEZE',            '+10 — ASSET_FREEZE'],
  ['OLIGARCH_SANCTIONS',      '+10 — OLIGARCH_SANCTIONS'],
  ['EXPORT_RESTRICTIONS',     '+8  — EXPORT_RESTRICTIONS'],
  ['DIPLOMATIC_CRISIS',       '+8  — DIPLOMATIC_CRISIS'],
  ['PEACE_AGREEMENT',         '−20 — PEACE_AGREEMENT'],
  ['CEASEFIRE',               '−15 — CEASEFIRE'],
  ['SANCTIONS_RELIEF',        '−15 — SANCTIONS_RELIEF'],
  ['DIPLOMATIC_NORMALIZATION','−10 — DIPLOMATIC_NORMALIZATION'],
  ['TRADE_RESTORATION',       '−10 — TRADE_RESTORATION'],
]

const LINE_COLORS = ['#6366f1', '#f97316', '#22c55e', '#ec4899', '#14b8a6']

// ── Helpers ────────────────────────────────────────────────────────────────────
function RiskBadge({ level }) {
  if (!level) return null
  return (
    <span className="risk-badge" style={{ color: RISK_COLOR[level], background: RISK_BG[level] }}>
      {level}
    </span>
  )
}

function ScoreBar({ score, level }) {
  return (
    <div className="score-bar-wrap">
      <div className="score-bar-fill"
           style={{ width: `${score}%`, background: RISK_COLOR[level || 'LOW'] }} />
      <span className="score-bar-num">{score}</span>
    </div>
  )
}

// Build merged timeline dataset for LineChart (fills forward per country)
function buildTimeline(events, countryNames) {
  const historiesByCountry = {}
  for (const name of countryNames) {
    const evts = events
      .filter(e => e.country === name)
      .sort((a, b) => a.created_at.localeCompare(b.created_at))
    let running = 0
    historiesByCountry[name] = evts.map(e => {
      running = Math.min(100, Math.max(0, running + e.impact_score))
      return { date: e.created_at.slice(0, 10), score: Math.round(running * 10) / 10 }
    })
  }

  const allDates = [...new Set(
    Object.values(historiesByCountry).flat().map(h => h.date)
  )].sort()

  return allDates.map(date => {
    const point = { date }
    for (const [name, history] of Object.entries(historiesByCountry)) {
      const relevant = history.filter(h => h.date <= date)
      if (relevant.length) point[name] = relevant[relevant.length - 1].score
    }
    return point
  })
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function RiskPage() {
  const [countries, setCountries]               = useState([])
  const [events, setEvents]                     = useState([])
  const [hideOfficialSanctioned, setHide]       = useState(false)
  const [search, setSearch]                     = useState('')
  const [selectedCountry, setSelectedCountry]   = useState(null)

  // Event form state
  const [mode, setMode]                         = useState('manual') // 'manual' | 'ai'
  const [form, setForm]                         = useState({ country: '', event_type: '', title: '', description: '', analyst_name: '' })
  const [newsText, setNewsText]                 = useState('')
  const [aiResult, setAiResult]                 = useState(null)
  const [analyzing, setAnalyzing]               = useState(false)
  const [submitting, setSubmitting]             = useState(false)
  const [submitMsg, setSubmitMsg]               = useState(null)

  const fetchData = useCallback(async () => {
    const [cData, eData] = await Promise.all([
      fetch(`${API}/api/countries`).then(r => r.json()),
      fetch(`${API}/api/events`).then(r => r.json()),
    ])
    setCountries(cData)
    setEvents(eData)
  }, [])

  useEffect(() => { fetchData() }, [fetchData])

  const analyzeNews = async () => {
    if (!newsText.trim()) return
    setAnalyzing(true); setAiResult(null)
    try {
      const res = await fetch(`${API}/api/analyze-news`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: newsText }),
      })
      const data = await res.json()
      setAiResult(data)
      setForm(f => ({ ...f, event_type: data.event_type, title: newsText.slice(0, 80) }))
    } finally {
      setAnalyzing(false)
    }
  }

  const submitEvent = async (e) => {
    e.preventDefault()
    if (!form.country || !form.event_type) return
    setSubmitting(true); setSubmitMsg(null)
    try {
      const res = await fetch(`${API}/api/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const data = await res.json()
      setSubmitMsg({ ok: true, text: `Added. ${data.country} new score: ${data.new_score} (${data.new_risk_level})` })
      setForm({ country: '', event_type: '', title: '', description: '', analyst_name: '' })
      setNewsText(''); setAiResult(null)
      await fetchData()
    } catch {
      setSubmitMsg({ ok: false, text: 'Failed to add event.' })
    } finally {
      setSubmitting(false)
    }
  }

  // ── Derived data ─────────────────────────────────────────────────────────────
  const visibleCountries = countries
    .filter(c => !hideOfficialSanctioned || !c.on_sanctions_list)
    .filter(c => !search || c.name.toLowerCase().includes(search.toLowerCase()))

  const top10 = countries.slice(0, 10)

  const distribution = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map(l => ({
    name: l, value: countries.filter(c => c.risk_level === l).length, color: RISK_COLOR[l],
  })).filter(d => d.value > 0)

  const timelineCountries = selectedCountry
    ? [selectedCountry.name]
    : countries.slice(0, 5).map(c => c.name)
  const timelineData = buildTimeline(events, timelineCountries)

  const recentEvents = events.slice(0, 25)

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="risk-page">
      {/* Header */}
      <div className="risk-header">
        <div>
          <h2 className="risk-title">Country Risk Intelligence</h2>
          <p className="risk-sub">Predictive AML — Dynamic geopolitical scoring with −0.5/day decay</p>
        </div>
        <div className="risk-header-chips">
          <span className="chip-ai">AI Engine</span>
          <span className="chip-decay">Decay −0.5 / day</span>
          <span className="chip-countries">{countries.length} countries tracked</span>
        </div>
      </div>

      {/* ── Row 1: table + form ── */}
      <div className="risk-main-row">

        {/* Country table */}
        <div className="risk-table-panel">
          <div className="risk-table-controls">
            <input className="risk-search" placeholder="Search country…"
              value={search} onChange={e => setSearch(e.target.value)} />
            <label className="risk-checkbox-label">
              <input type="checkbox" checked={hideOfficialSanctioned}
                onChange={e => setHide(e.target.checked)} />
              <span>Hide officially sanctioned — show AI-only</span>
            </label>
          </div>
          <div className="risk-table-wrap">
            <table className="risk-table">
              <thead>
                <tr>
                  <th>Country</th>
                  <th>Risk Score</th>
                  <th>Level</th>
                  <th>Status</th>
                  <th>Events</th>
                </tr>
              </thead>
              <tbody>
                {visibleCountries.map(c => (
                  <tr key={c.name}
                      className={selectedCountry?.name === c.name ? 'selected' : ''}
                      onClick={() => setSelectedCountry(prev => prev?.name === c.name ? null : c)}>
                    <td className="rt-country">{c.name}</td>
                    <td><ScoreBar score={c.current_score} level={c.risk_level} /></td>
                    <td><RiskBadge level={c.risk_level} /></td>
                    <td>
                      {c.on_sanctions_list
                        ? <span className="tag-official">Official</span>
                        : <span className="tag-ai">AI</span>}
                    </td>
                    <td className="rt-events">{c.events_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Event form */}
        <div className="risk-form-panel">
          <div className="rf-title">Add Event</div>
          <div className="rf-mode-tabs">
            <button className={`rf-tab ${mode === 'manual' ? 'active' : ''}`} onClick={() => setMode('manual')}>Manual Entry</button>
            <button className={`rf-tab ${mode === 'ai' ? 'active' : ''}`} onClick={() => setMode('ai')}>AI News Analysis</button>
          </div>

          {mode === 'ai' && (
            <div className="rf-ai-section">
              <textarea className="rf-news-input" rows={4}
                placeholder={'Paste a news headline or paragraph…\ne.g. "EU leaders discuss new sanctions against Country X following military escalation"'}
                value={newsText} onChange={e => setNewsText(e.target.value)} />
              <button className="rf-analyze-btn" onClick={analyzeNews} disabled={analyzing || !newsText.trim()}>
                {analyzing ? 'Analysing…' : 'Analyse with AI'}
              </button>
              {aiResult && (
                <div className="rf-ai-result">
                  <span>Detected: <strong>{aiResult.event_type}</strong></span>
                  <span>Impact: <strong style={{ color: aiResult.impact_score > 0 ? '#dc2626' : '#059669' }}>
                    {aiResult.impact_score > 0 ? '+' : ''}{aiResult.impact_score}
                  </strong></span>
                  <span>Confidence: <strong>{aiResult.confidence}</strong></span>
                </div>
              )}
            </div>
          )}

          <form onSubmit={submitEvent} className="rf-form">
            <div className="rf-row-2">
              <div className="rf-field">
                <label>Country *</label>
                <input className="rf-input" placeholder="e.g. Serbia"
                  value={form.country} onChange={e => setForm(f => ({ ...f, country: e.target.value }))} required />
              </div>
              <div className="rf-field">
                <label>Event Type *</label>
                <select className="rf-input" value={form.event_type}
                  onChange={e => setForm(f => ({ ...f, event_type: e.target.value }))} required>
                  <option value="">— select —</option>
                  {EVENT_TYPES.map(([val, label]) => <option key={val} value={val}>{label}</option>)}
                </select>
              </div>
            </div>
            <div className="rf-field">
              <label>Title</label>
              <input className="rf-input" placeholder="Short event description"
                value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} />
            </div>
            <div className="rf-field">
              <label>Details</label>
              <textarea className="rf-input rf-textarea" rows={2} placeholder="Additional context…"
                value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} />
            </div>
            <div className="rf-field">
              <label>Officer Name <span className="rf-opt">(leave blank for AI source)</span></label>
              <input className="rf-input" placeholder="e.g. Ivana Pegić"
                value={form.analyst_name} onChange={e => setForm(f => ({ ...f, analyst_name: e.target.value }))} />
            </div>
            {submitMsg && (
              <div className={`rf-msg ${submitMsg.ok ? 'ok' : 'err'}`}>{submitMsg.text}</div>
            )}
            <button type="submit" className="rf-submit" disabled={submitting}>
              {submitting ? 'Saving…' : 'Add Event'}
            </button>
          </form>
        </div>
      </div>

      {/* ── Charts row ── */}
      <div className="risk-charts-row">
        {/* Top 10 Bar */}
        <div className="risk-chart-card wide">
          <div className="rcc-title">Top 10 Highest Risk Countries</div>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={top10} margin={{ top: 4, right: 16, left: 0, bottom: 24 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} angle={-25} textAnchor="end" interval={0} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => [`${v}`, 'Risk Score']} />
              <Bar dataKey="current_score" radius={[4, 4, 0, 0]}>
                {top10.map(c => <Cell key={c.name} fill={RISK_COLOR[c.risk_level] || '#6b7280'} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Pie distribution */}
        <div className="risk-chart-card narrow">
          <div className="rcc-title">Risk Distribution</div>
          <ResponsiveContainer width="100%" height={210}>
            <PieChart>
              <Pie data={distribution} dataKey="value" nameKey="name"
                cx="50%" cy="50%" outerRadius={72} label={({ name, value }) => `${name} (${value})`}
                labelLine={false} fontSize={11}>
                {distribution.map(d => <Cell key={d.name} fill={d.color} />)}
              </Pie>
              <Tooltip />
              <Legend iconSize={10} wrapperStyle={{ fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ── Timeline ── */}
      <div className="risk-chart-card full">
        <div className="rcc-title">
          Score Timeline —&nbsp;
          {selectedCountry
            ? <strong>{selectedCountry.name}</strong>
            : <span>Top 5 countries (click a row above to focus)</span>}
        </div>
        {timelineData.length > 0 ? (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={timelineData} margin={{ top: 8, right: 24, left: 0, bottom: 24 }}>
              <XAxis dataKey="date" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" interval="preserveStartEnd" />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend iconSize={10} wrapperStyle={{ fontSize: 12 }} />
              {timelineCountries.map((name, i) => (
                <Line key={name} type="monotone" dataKey={name}
                  stroke={LINE_COLORS[i % LINE_COLORS.length]}
                  strokeWidth={2} dot={false} connectNulls />
              ))}
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="rcc-empty">No event data for selected countries.</p>
        )}
      </div>

      {/* ── News / Event feed ── */}
      <div className="risk-feed-section">
        <div className="rcc-title">Recent Events Feed</div>
        <p className="rf-feed-note">
          AI-analyzed events are marked <span className="tag-ai">AI</span>.
          Manual entries show the officer's name.
          Countries on official sanctions lists are marked <span className="tag-official">Official</span>.
          <label className="risk-checkbox-label inline">
            <input type="checkbox" checked={hideOfficialSanctioned}
              onChange={e => setHide(e.target.checked)} />
            <span>Hide officially sanctioned countries</span>
          </label>
        </p>
        <div className="risk-feed">
          {recentEvents
            .filter(e => !hideOfficialSanctioned || !e.on_sanctions_list)
            .map(e => (
              <div key={e.id} className="feed-item">
                <div className="fi-left">
                  <span className={`fi-etype fi-${e.impact_score > 0 ? 'neg' : 'pos'}`}>
                    {e.impact_score > 0 ? '+' : ''}{e.impact_score}
                  </span>
                  <div>
                    <div className="fi-title">{e.title}</div>
                    <div className="fi-meta">
                      <strong>{e.country}</strong>
                      <span>{e.event_type.replace(/_/g, ' ')}</span>
                      <span>{e.created_at?.slice(0, 10)}</span>
                    </div>
                  </div>
                </div>
                <div className="fi-right">
                  {e.on_sanctions_list && <span className="tag-official">Official</span>}
                  {e.source === 'MANUAL' && e.analyst_name
                    ? <span className="tag-officer">{e.analyst_name}</span>
                    : <span className="tag-ai">AI</span>}
                  <RiskBadge level={e.current_risk_level} />
                </div>
              </div>
            ))}
        </div>
      </div>
    </div>
  )
}
