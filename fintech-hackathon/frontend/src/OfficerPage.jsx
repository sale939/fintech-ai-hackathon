import { useState, useEffect, useCallback } from 'react'
import { Link } from 'react-router-dom'

const API = 'http://localhost:5000'

const CR_COLOR = { CRITICAL: '#c41e3a', HIGH: '#c2410c', MEDIUM: '#b45309', LOW: '#15803d' }
const CR_BG    = {
  CRITICAL: '#fef2f2',
  HIGH:     '#fff7ed',
  MEDIUM:   '#fffbeb',
  LOW:      '#f0fdf4',
}

function CountryRiskBadge({ risk }) {
  if (!risk || !risk.risk_level) return null
  const color = CR_COLOR[risk.risk_level] || '#6b7280'
  const bg    = CR_BG[risk.risk_level]    || '#f3f4f6'
  return (
    <span className="cr-badge" style={{ color, background: bg }}
          title={`Country risk score: ${risk.score}`}>
      {risk.on_sanctions_list ? '🔴' : '⚠'} {risk.country}: {risk.risk_level} ({risk.score})
    </span>
  )
}

// ── Helpers ────────────────────────────────────────────────────────────────────
const PRIORITY_CFG = {
  HIGH:   { color: '#dc2626', bg: '#fef2f2', dot: '#dc2626', label: 'HIGH' },
  MEDIUM: { color: '#d97706', bg: '#fffbeb', dot: '#f59e0b', label: 'MED' },
  LOW:    { color: '#059669', bg: '#f0fdf4', dot: '#10b981', label: 'LOW' },
}

const VERDICT_CFG = {
  MATCH:    { color: '#dc2626', bg: '#fef2f2', label: 'MATCH' },
  REVIEW:   { color: '#d97706', bg: '#fffbeb', label: 'REVIEW' },
  NO_MATCH: { color: '#059669', bg: '#f0fdf4', label: 'CLEAR' },
}

const STATUS_CFG = {
  PENDING_REVIEW: { color: '#d97706', label: 'Pending Review' },
  CLEAR:          { color: '#059669', label: 'Auto-Cleared' },
  FALSE_POSITIVE: { color: '#6d28d9', label: 'False Positive' },
  ESCALATED:      { color: '#dc2626', label: 'Escalated' },
  NEEDS_INFO:     { color: '#0284c7', label: 'Needs Info' },
}

function fmt(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString('en-GB', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

function fmtDate(d) { return d || '—' }
function fmtAmt(amount, currency) {
  return `${Number(amount).toLocaleString('de-DE', { minimumFractionDigits: 2 })} ${currency}`
}

// Parse match_reasons into per-field status
function fieldMatch(field, reasons = []) {
  if (field === 'passport') {
    if (reasons.includes('passport_exact_match')) return 'exact'
    return 'none'
  }
  if (field === 'dob') {
    if (reasons.includes('dob_exact_match')) return 'exact'
    if (reasons.includes('birth_year_match')) return 'partial'
    return 'none'
  }
  if (field === 'name') {
    const sim = reasons.find(r => r.startsWith('name_similarity='))
    if (!sim) return 'none'
    const v = parseFloat(sim.split('=')[1])
    return v >= 0.95 ? 'near_exact' : 'similar'
  }
  if (field === 'country') return reasons.includes('country_match') ? 'match' : 'none'
  return 'none'
}

const MATCH_ICON = {
  exact:     { icon: '✓ Exact',     color: '#dc2626' },
  near_exact:{ icon: '≈ Near exact',color: '#dc2626' },
  similar:   { icon: '~ Similar',   color: '#d97706' },
  partial:   { icon: '~ Partial',   color: '#d97706' },
  match:     { icon: '✓ Match',     color: '#6d28d9' },
  none:      { icon: '—',           color: '#9ca3af' },
}

const FLAG_SOURCE_CFG = {
  OFFICIAL_SANCTIONS_LIST: {
    icon: '🔴',
    label: 'Official Sanctions List',
    borderColor: '#fca5a5',
    background: '#fef2f2',
    labelColor: '#dc2626',
  },
  AI_RISK_ENGINE: {
    icon: '⚠',
    label: 'AI Country Risk Engine',
    borderColor: '#fcd34d',
    background: '#fffbeb',
    labelColor: '#b45309',
  },
}

function CountryRiskFlags({ flags }) {
  if (!flags || flags.length === 0) return null
  return (
    <div className="crf-panel">
      {flags.map((f, i) => {
        const cfg = FLAG_SOURCE_CFG[f.flag_source] || FLAG_SOURCE_CFG.AI_RISK_ENGINE
        return (
          <div key={i} className="crf-item"
               style={{ background: cfg.background, borderColor: cfg.borderColor }}>
            <div className="crf-header">
              <span className="crf-icon">{cfg.icon}</span>
              <span className="crf-country">{f.country}</span>
              <span className="crf-role">({f.role})</span>
              <span className="crf-level" style={{ color: CR_COLOR[f.risk_level] }}>
                {f.risk_level}
              </span>
              <span className="crf-score">score {f.score}/100</span>
              <span className="crf-source-tag" style={{ color: cfg.labelColor }}>
                {cfg.label}
              </span>
            </div>
            <div className="crf-reason">{f.flag_reason}</div>
            {f.sanctions_regimes?.length > 0 && (
              <ul className="crf-regimes">
                {f.sanctions_regimes.map((r, ri) => (
                  <li key={ri} className="crf-regime-item">{r}</li>
                ))}
              </ul>
            )}
          </div>
        )
      })}
    </div>
  )
}

// ── Sub-components ─────────────────────────────────────────────────────────────

function PriorityDot({ priority }) {
  const cfg = PRIORITY_CFG[priority] || PRIORITY_CFG.LOW
  return <span className="priority-dot" style={{ background: cfg.dot }} title={priority} />
}

function VerdictBadge({ verdict }) {
  const cfg = VERDICT_CFG[verdict] || VERDICT_CFG.NO_MATCH
  if (!verdict || verdict === 'NO_MATCH') {
    return <span className="rv-acc-badge rv-acc-badge-clear">CLEAR</span>
  }
  return (
    <span className="verdict-badge" style={{ color: cfg.color, background: cfg.bg }}>
      {cfg.label}
    </span>
  )
}

function StatusBadge({ status }) {
  const cfg = STATUS_CFG[status] || { color: '#6b7280', label: status }
  return <span className="status-badge" style={{ color: cfg.color }}>{cfg.label}</span>
}

function AlertItem({ txn, selected, onClick }) {
  const pcfg   = PRIORITY_CFG[txn.priority] || PRIORITY_CFG.LOW
  const isAuto = txn.decision?.auto === true
  return (
    <button
      className={`alert-item ${selected ? 'selected' : ''}`}
      style={selected ? { borderLeftColor: pcfg.dot } : {}}
      onClick={onClick}
    >
      <div className="ai-top">
        <PriorityDot priority={txn.priority} />
        <span className="ai-id">{txn.id.slice(0, 8).toUpperCase()}</span>
        <VerdictBadge verdict={txn.screening?.transaction_verdict} />
        {isAuto && <span className="ai-auto-badge">AUTO</span>}
        {txn.osint_flags?.length > 0 && (() => {
          const top = txn.osint_flags.reduce((a, b) => a.risk_score > b.risk_score ? a : b)
          return (
            <span className="ai-osint-badge" style={{ color: CR_COLOR[top.risk_level], background: CR_BG[top.risk_level] }}>
              🌐 {top.risk_score}/10
            </span>
          )
        })()}
      </div>
      <div className="ai-parties">
        <span className="ai-name">{txn.sender?.name}</span>
        <span className="ai-arrow"> → </span>
        <span className="ai-name">{txn.recipient?.name}</span>
      </div>
      <div className="ai-meta">
        <span>{fmtAmt(txn.amount, txn.currency)}</span>
        <span>{fmt(txn.created_at)}</span>
      </div>
    </button>
  )
}

function ComparisonTable({ partyData, screening, partyLabel }) {
  const top = screening?.top_matches?.[0]
  if (!top) return null
  const entry = top.entry
  const reasons = top.match_reasons || []

  const rows = [
    { field: 'name',     label: 'Full Name',    val: partyData?.name,    sdn: entry.name },
    { field: 'dob',      label: 'Date of Birth', val: partyData?.dob,    sdn: entry.dob },
    { field: 'passport', label: 'Passport',      val: partyData?.passport, sdn: entry.passport },
    { field: 'country',  label: 'Country',       val: partyData?.country, sdn: entry.country },
  ]

  return (
    <div className="comparison-wrap">
      <div className="comparison-meta">
        <VerdictBadge verdict={screening.verdict} />
        <span className="cmp-entry-id">{entry.id} — {entry.list}</span>
        <span className="cmp-reason-text">{entry.reason}</span>
        <span className="cmp-score">Score: {Math.round(top.score * 100)}%</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>Field</th>
            <th>{partyLabel} Data</th>
            <th>Sanctions Entry</th>
            <th>Match</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ field, label, val, sdn }) => {
            const m = fieldMatch(field, reasons)
            const mc = MATCH_ICON[m]
            return (
              <tr key={field} className={m !== 'none' ? 'cmp-row-hit' : ''}>
                <td className="cmp-field">{label}</td>
                <td className="cmp-val">{val || '—'}</td>
                <td className="cmp-val sdn">{sdn || '—'}</td>
                <td className="cmp-match" style={{ color: mc.color }}>{mc.icon}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      {screening.top_matches.length > 1 && (
        <div className="cmp-more">+{screening.top_matches.length - 1} additional hit(s) with lower scores</div>
      )}
    </div>
  )
}

function PartyCard({ label, data, screening, osintFlags }) {
  if (!data) return <div className="rv-party-card" />
  const verdict = screening?.verdict || 'NO_MATCH'
  const vcfg    = VERDICT_CFG[verdict] || VERDICT_CFG.NO_MATCH
  const partyKey = label.toLowerCase()
  const myOsint  = (osintFlags || []).filter(f => f.party === partyKey)
  const topOsint = myOsint.length > 0
    ? myOsint.reduce((a, b) => a.risk_score > b.risk_score ? a : b)
    : null

  const sdnLabel = verdict === 'NO_MATCH' ? '✓ SDN Clear'
    : verdict === 'MATCH' ? '⛔ SDN Match' : '⚠ SDN Review'

  return (
    <div className="rv-party-card">
      <div className="rv-party-label">{label}</div>
      <div className="rv-party-name">{data.name}</div>
      <div className="rv-party-fields">
        {[['Country', data.country], ['Bank', data.bank], ['DOB', data.dob],
          ['Passport', data.passport], ['National ID', data.national_id]]
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} className="rv-party-field">
              <span className="rv-pf-key">{k}</span>
              <span className="rv-pf-val">{v}</span>
            </div>
          ))}
      </div>
      <div className="rv-party-badges">
        <span className="rv-badge-screening" style={{ color: vcfg.color, background: vcfg.bg }}>
          {sdnLabel}
        </span>
        {topOsint && (
          <span className="rv-badge-osint"
                style={{ color: CR_COLOR[topOsint.risk_level], background: CR_BG[topOsint.risk_level] }}>
            🌐 {topOsint.risk_score}/10 OSINT
          </span>
        )}
        {data.pep_status && <span className="rv-badge-pep">PEP</span>}
        {data.adverse_media && data.adverse_media !== 'none' && (
          <span className="rv-badge-pep" style={{ background: '#fef3c7', color: '#92400e' }}>
            📰 Adverse Media
          </span>
        )}
      </div>
    </div>
  )
}

function DecisionPanel({ txn, onDecide }) {
  const [action, setAction] = useState(null)
  const [reason, setReason] = useState('')
  const [saving, setSaving] = useState(false)
  const [err, setErr] = useState(null)

  if (txn.status !== 'PENDING_REVIEW') {
    const decision = txn.decision
    const isAuto   = decision?.auto === true
    return (
      <div className={`decision-panel decided ${isAuto ? 'auto-decided' : ''}`}>
        <div className="dp-decided-label">
          {isAuto ? 'Automatically escalated — no officer review required' : 'Officer decision recorded'}
        </div>
        <div className="dp-decided-action" style={isAuto ? { color: 'var(--accent)' } : {}}>
          {isAuto ? 'AUTO-ESCALATED' : txn.status.replace(/_/g, ' ')}
        </div>
        {decision && <>
          <div className="dp-decided-reason" style={isAuto ? { fontStyle: 'normal', fontSize: '0.78rem', color: 'var(--text)' } : {}}>
            {isAuto ? decision.reason : `"${decision.reason}"`}
          </div>
          <div className="dp-decided-time">{fmt(decision.decided_at)}</div>
        </>}
      </div>
    )
  }

  const submit = async () => {
    if (!action) return setErr('Select an action.')
    if (!reason.trim()) return setErr('Reason is required before closing.')
    setSaving(true); setErr(null)
    try {
      const res = await fetch(`${API}/api/transaction/${txn.id}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, reason: reason.trim() }),
      })
      if (!res.ok) { const d = await res.json(); throw new Error(d.error) }
      const updated = await res.json()
      onDecide(updated)
    } catch (e) {
      setErr(e.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="decision-panel">
      <div className="dp-title">Officer Decision</div>
      <div className="dp-actions">
        <button
          className={`dp-btn false-positive ${action === 'FALSE_POSITIVE' ? 'selected' : ''}`}
          onClick={() => setAction('FALSE_POSITIVE')}>
          False Positive
        </button>
        <button
          className={`dp-btn escalate ${action === 'ESCALATE' ? 'selected' : ''}`}
          onClick={() => setAction('ESCALATE')}>
          Real Hit — Escalate
        </button>
        <button
          className={`dp-btn needs-info ${action === 'NEEDS_INFO' ? 'selected' : ''}`}
          onClick={() => setAction('NEEDS_INFO')}>
          Needs More Info
        </button>
      </div>
      <textarea
        className="dp-reason"
        placeholder="Reason for decision (required) — e.g. passport numbers differ, different date of birth confirmed via client records..."
        value={reason}
        onChange={e => setReason(e.target.value)}
        rows={3}
      />
      {err && <div className="dp-error">{err}</div>}
      <button className="dp-submit" disabled={saving || !action} onClick={submit}>
        {saving ? 'Saving…' : 'Submit Decision'}
      </button>
    </div>
  )
}

function AccordionSection({ id, icon, title, badgeText, badgeType, open, onToggle, children }) {
  return (
    <div className="rv-accordion-section">
      <button className={`rv-accordion-header ${open ? 'open' : ''}`} onClick={onToggle}>
        <span className="rv-acc-icon">{icon}</span>
        <span className="rv-acc-title">{title}</span>
        {badgeText && (
          <span className={`rv-acc-badge rv-acc-badge-${badgeType || 'info'}`}>{badgeText}</span>
        )}
        <span className="rv-acc-chevron">{open ? '▲' : '▼'}</span>
      </button>
      {open && <div className="rv-accordion-body">{children}</div>}
    </div>
  )
}

function ConsolidatedFlags({ txn }) {
  const sc    = txn.screening || {}
  const items = []

  // SDN hard matches (most severe)
  if (sc.sender?.verdict === 'MATCH')
    items.push({ level: 'CRITICAL', tag: 'SDN', text: `SDN Match — Sender "${txn.sender?.name}"`, sub: `Confidence: ${Math.round((sc.sender.top_matches?.[0]?.score || 0) * 100)}%` })
  if (sc.recipient?.verdict === 'MATCH')
    items.push({ level: 'CRITICAL', tag: 'SDN', text: `SDN Match — Recipient "${txn.recipient?.name}"`, sub: `Confidence: ${Math.round((sc.recipient.top_matches?.[0]?.score || 0) * 100)}%` })

  // Official country sanctions
  ;(txn.country_risk_flags || [])
    .filter(f => f.flag_source === 'OFFICIAL_SANCTIONS_LIST')
    .forEach(f => items.push({
      level: 'CRITICAL', tag: 'SANCTIONS',
      text: `Official Sanctions — ${f.country} (${f.role})`,
      sub:  (f.sanctions_regimes || [])[0] || '',
    }))

  // OSINT flags
  ;(txn.osint_flags || []).forEach(f => items.push({
    level: f.risk_level, tag: 'OSINT',
    text: `OSINT ${f.risk_level} — ${f.name} (${f.party}) · ${f.risk_score}/10`,
    sub:  (f.suspicious_signals || [])[0]?.slice(0, 90) || '',
  }))

  // SDN soft reviews
  if (sc.sender?.verdict === 'REVIEW')
    items.push({ level: 'HIGH', tag: 'SDN', text: `SDN Review — Sender "${txn.sender?.name}"`, sub: `Possible match: ${Math.round((sc.sender.top_matches?.[0]?.score || 0) * 100)}%` })
  if (sc.recipient?.verdict === 'REVIEW')
    items.push({ level: 'HIGH', tag: 'SDN', text: `SDN Review — Recipient "${txn.recipient?.name}"`, sub: `Possible match: ${Math.round((sc.recipient.top_matches?.[0]?.score || 0) * 100)}%` })

  // AI country risk flags
  ;(txn.country_risk_flags || [])
    .filter(f => f.flag_source === 'AI_RISK_ENGINE')
    .forEach(f => items.push({
      level: f.risk_level, tag: 'AI RISK',
      text: `AI Country Risk — ${f.country} (${f.role}) · ${f.risk_level} ${f.score}/100`,
      sub:  '',
    }))

  const ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 }
  items.sort((a, b) => (ORDER[a.level] ?? 4) - (ORDER[b.level] ?? 4))

  if (items.length === 0) {
    return (
      <div className="rv-risk-flags rv-risk-flags-clear">
        <span className="rv-no-flags">All automated screening checks passed — no risk flags detected</span>
      </div>
    )
  }

  return (
    <div className="rv-risk-flags">
      <span className="rv-flags-count">{items.length} Risk Flag{items.length !== 1 ? 's' : ''} Detected</span>
      {items.map((f, i) => (
        <div key={i} className="rv-flag-row" style={{ borderLeftColor: CR_COLOR[f.level] || '#6b7280' }}>
          <span className="rv-flag-tag" style={{ background: CR_BG[f.level], color: CR_COLOR[f.level] }}>
            {f.tag}
          </span>
          <div className="rv-flag-body">
            <span className="rv-flag-text" style={{ color: CR_COLOR[f.level] }}>{f.text}</span>
            {f.sub && <span className="rv-flag-sub">{f.sub}</span>}
          </div>
          <span className="rv-flag-level-badge"
                style={{ background: CR_BG[f.level], color: CR_COLOR[f.level] }}>
            {f.level}
          </span>
        </div>
      ))}
    </div>
  )
}

function ScreeningMatrix({ txn }) {
  const sc  = txn.screening || {}
  const crf = txn.country_risk_flags || []
  const scr = txn.sender_country_risk
  const rcr = txn.recipient_country_risk

  const senderVerdict    = sc.sender?.verdict    || 'NO_MATCH'
  const recipientVerdict = sc.recipient?.verdict  || 'NO_MATCH'
  const senderOfficial   = crf.filter(f => f.role === 'sender'    && f.flag_source === 'OFFICIAL_SANCTIONS_LIST')
  const recipientOfficial= crf.filter(f => f.role === 'recipient' && f.flag_source === 'OFFICIAL_SANCTIONS_LIST')
  const senderAI         = crf.filter(f => f.role === 'sender'    && f.flag_source === 'AI_RISK_ENGINE')
  const recipientAI      = crf.filter(f => f.role === 'recipient' && f.flag_source === 'AI_RISK_ENGINE')
  const topSenderOsint   = (txn.osint_flags || []).filter(f => f.party === 'sender')
    .reduce((a, b) => !a || b.risk_score > a.risk_score ? b : a, null)
  const topRecipOsint    = (txn.osint_flags || []).filter(f => f.party === 'recipient')
    .reduce((a, b) => !a || b.risk_score > a.risk_score ? b : a, null)

  const Mb = ({ color, bg, children }) => (
    <span className="rv-matrix-badge" style={{ color, background: bg }}>{children}</span>
  )

  const VerdictCell = ({ v }) => {
    if (v === 'MATCH')  return <Mb color="#dc2626" bg="#fef2f2">⛔ MATCH</Mb>
    if (v === 'REVIEW') return <Mb color="#d97706" bg="#fffbeb">⚠ REVIEW</Mb>
    return <span className="rv-matrix-badge rv-mbadge-clear">CLEAR</span>
  }

  const OfficialCell = ({ flags, cr }) => {
    const hit = flags[0] || (cr?.on_sanctions_list ? { country: cr.country } : null)
    if (hit) return <Mb color="#dc2626" bg="#fef2f2">🔴 {hit.country}</Mb>
    return <span className="rv-matrix-badge rv-mbadge-clear">CLEAR</span>
  }

  const AICell = ({ flags, cr }) => {
    const f = flags[0]
    if (f) return <Mb color={CR_COLOR[f.risk_level]} bg={CR_BG[f.risk_level]}>⚠ {f.country} {f.risk_level} {f.score}/100</Mb>
    if (!cr) return <span className="rv-matrix-badge rv-mbadge-neutral">—</span>
    return <Mb color={CR_COLOR[cr.risk_level] || '#6b7280'} bg={CR_BG[cr.risk_level] || '#f9fafb'}>
      {cr.country} {cr.risk_level} {cr.score}/100
    </Mb>
  }

  const OsintCell = ({ top }) => {
    if (!top) return <span className="rv-matrix-badge rv-mbadge-neutral">— Not screened</span>
    return <Mb color={CR_COLOR[top.risk_level]} bg={CR_BG[top.risk_level]}>🌐 {top.risk_score}/10 {top.risk_level}</Mb>
  }

  const senderFirst = txn.sender?.name?.split(' ')[0] || 'Sender'
  const recipFirst  = txn.recipient?.name?.split(' ')[0] || 'Recipient'

  return (
    <table className="rv-matrix">
      <thead>
        <tr>
          <th className="rv-matrix-check-col">Screening Check</th>
          <th>{senderFirst} (Sender)</th>
          <th>{recipFirst} (Recipient)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td className="rv-matrix-check-name">SDN / Sanctions List</td>
          <td><VerdictCell v={senderVerdict} /></td>
          <td><VerdictCell v={recipientVerdict} /></td>
        </tr>
        <tr>
          <td className="rv-matrix-check-name">Official Country Sanctions</td>
          <td><OfficialCell flags={senderOfficial} cr={scr} /></td>
          <td><OfficialCell flags={recipientOfficial} cr={rcr} /></td>
        </tr>
        <tr>
          <td className="rv-matrix-check-name">AI Country Risk Engine</td>
          <td><AICell flags={senderAI} cr={scr} /></td>
          <td><AICell flags={recipientAI} cr={rcr} /></td>
        </tr>
        <tr>
          <td className="rv-matrix-check-name">OSINT Internet Screening</td>
          <td><OsintCell top={topSenderOsint} /></td>
          <td><OsintCell top={topRecipOsint} /></td>
        </tr>
      </tbody>
    </table>
  )
}

function TransactionDetail({ txn, onUpdate }) {
  const [openSection, setOpenSection] = useState(null)

  if (!txn) return (
    <div className="detail-empty">
      <div className="detail-empty-icon">⬅</div>
      <p>Select an alert from the list to review</p>
    </div>
  )

  const sc               = txn.screening || {}
  const senderFlagged    = sc.sender?.verdict    !== 'NO_MATCH'
  const recipientFlagged = sc.recipient?.verdict  !== 'NO_MATCH'
  const hasCountryFlags  = (txn.country_risk_flags || []).length > 0
  const hasOsintFlags    = (txn.osint_flags || []).length > 0
  const toggle           = key => setOpenSection(o => o === key ? null : key)

  const sanctionsBadge = (senderFlagged || recipientFlagged)
    ? { text: 'HIT', type: 'hit' }
    : { text: 'CLEAR', type: 'clear' }

  const countryBadge = hasCountryFlags
    ? { text: `${txn.country_risk_flags.length} FLAG${txn.country_risk_flags.length > 1 ? 'S' : ''}`, type: 'hit' }
    : { text: 'CLEAR', type: 'clear' }

  const osintBadge = hasOsintFlags
    ? { text: `${txn.osint_flags.length} FLAG${txn.osint_flags.length > 1 ? 'S' : ''}`, type: 'hit' }
    : { text: 'NOT SCREENED', type: 'info' }

  return (
    <div className="detail-panel">

      {/* ── 1. Header ── */}
      <div className="rv-header">
        <div className="rv-header-left">
          <span className="rv-id">#{txn.id.slice(0, 8).toUpperCase()}</span>
          <StatusBadge status={txn.status} />
          {txn.decision?.auto && (
            <span className="rv-auto-badge">AUTO-ESCALATED</span>
          )}
          {txn.priority && !txn.decision?.auto && (
            <span className="rv-priority" style={{ color: PRIORITY_CFG[txn.priority]?.dot }}>
              {txn.priority} PRIORITY
            </span>
          )}
        </div>
        <span className="rv-time">{fmt(txn.created_at)}</span>
      </div>

      {/* ── 2. Consolidated risk flags ── */}
      <ConsolidatedFlags txn={txn} />

      {/* ── 3. Transaction strip ── */}
      <div className="rv-txn-strip">
        <span className="rv-amount">{fmtAmt(txn.amount, txn.currency)}</span>
        <span className="rv-strip-div">·</span>
        <span className="rv-purpose">{txn.purpose}</span>
        <span className="rv-strip-div">·</span>
        <span className="rv-pstatus">Payment: <strong>{txn.payment_status}</strong></span>
      </div>

      {/* ── 4. Parties ── */}
      <div className="rv-parties">
        <PartyCard label="Sender" data={txn.sender} screening={sc.sender} osintFlags={txn.osint_flags} />
        <div className="rv-parties-arrow">→</div>
        <PartyCard label="Recipient" data={txn.recipient} screening={sc.recipient} osintFlags={txn.osint_flags} />
      </div>

      {/* ── 5. Screening overview matrix ── */}
      <div className="rv-screening-section">
        <div className="rv-section-title">Screening Overview</div>
        <ScreeningMatrix txn={txn} />
      </div>

      {/* ── 6. Accordion detail sections ── */}
      <div className="rv-accordions">

        <AccordionSection
          icon="—" title="Sanctions List Screening"
          badgeText={sanctionsBadge.text} badgeType={sanctionsBadge.type}
          open={openSection === 'sanctions'} onToggle={() => toggle('sanctions')}
        >
          {!senderFlagged && !recipientFlagged ? (
            <div className="rv-acc-clear">
              ✓ Both parties verified against OFAC SDN, EU Consolidated, and UN sanctions databases — no matches found.
            </div>
          ) : (
            <>
              {senderFlagged && (
                <div className="rv-acc-block">
                  <div className="rv-acc-block-label">Sender — {txn.sender?.name}</div>
                  <ComparisonTable partyData={txn.sender} screening={sc.sender} partyLabel="Sender" />
                </div>
              )}
              {recipientFlagged && (
                <div className="rv-acc-block">
                  <div className="rv-acc-block-label">Recipient — {txn.recipient?.name}</div>
                  <ComparisonTable partyData={txn.recipient} screening={sc.recipient} partyLabel="Recipient" />
                </div>
              )}
            </>
          )}
        </AccordionSection>

        <AccordionSection
          icon="—" title="Country Risk"
          badgeText={countryBadge.text} badgeType={countryBadge.type}
          open={openSection === 'country'} onToggle={() => toggle('country')}
        >
          {hasCountryFlags
            ? <CountryRiskFlags flags={txn.country_risk_flags} />
            : <div className="rv-acc-clear">✓ No official sanctions or elevated AI risk detected for sender or recipient countries.</div>
          }
          <div className="rv-acc-cr-scores">
            {txn.sender_country_risk && (
              <div className="rv-cr-score-row">
                <span className="rv-cr-score-label">{txn.sender_country_risk.country} (sender)</span>
                <span style={{ color: CR_COLOR[txn.sender_country_risk.risk_level] }}>
                  {txn.sender_country_risk.risk_level} · {txn.sender_country_risk.score}/100
                </span>
                <Link to="/risk" className="rv-cr-link">→ Risk Intelligence</Link>
              </div>
            )}
            {txn.recipient_country_risk && (
              <div className="rv-cr-score-row">
                <span className="rv-cr-score-label">{txn.recipient_country_risk.country} (recipient)</span>
                <span style={{ color: CR_COLOR[txn.recipient_country_risk.risk_level] }}>
                  {txn.recipient_country_risk.risk_level} · {txn.recipient_country_risk.score}/100
                </span>
                <Link to="/risk" className="rv-cr-link">→ Risk Intelligence</Link>
              </div>
            )}
          </div>
        </AccordionSection>

        <AccordionSection
          icon="🌐" title="OSINT Internet Screening"
          badgeText={osintBadge.text} badgeType={osintBadge.type}
          open={openSection === 'osint'} onToggle={() => toggle('osint')}
        >
          {hasOsintFlags && <OsintFlagsPanel flags={txn.osint_flags} />}
          <div style={{ marginTop: hasOsintFlags ? 16 : 0 }}>
            <p className="osint-section-sub" style={{ marginBottom: 14 }}>
              Live web search + AI analysis per party. Results scored HIGH or CRITICAL can be flagged directly on this transaction.
            </p>
            <div className="osint-two-col">
              <div className="osint-party-col">
                <div className="osint-party-label">Sender — {txn.sender?.name}</div>
                <OsintPanel
                  key={txn.id + '-sender'}
                  name={txn.sender?.name} country={txn.sender?.country}
                  txnId={txn.id} party="sender" onApplied={onUpdate}
                />
              </div>
              <div className="osint-party-col">
                <div className="osint-party-label">Recipient — {txn.recipient?.name}</div>
                <OsintPanel
                  key={txn.id + '-recipient'}
                  name={txn.recipient?.name} country={txn.recipient?.country}
                  txnId={txn.id} party="recipient" onApplied={onUpdate}
                />
              </div>
            </div>
          </div>
        </AccordionSection>

      </div>

      {/* ── 7. Decision ── */}
      <DecisionPanel txn={txn} onDecide={onUpdate} />
    </div>
  )
}

function OsintFlagsPanel({ flags }) {
  const [openIdx, setOpenIdx] = useState(null)
  if (!flags || flags.length === 0) return null
  return (
    <div className="crf-panel">
      <div className="crf-panel-title">OSINT Internet Screening — Applied Flags</div>
      {flags.map((f, i) => (
        <div key={i} className="crf-item"
             style={{ background: '#fef2f2', borderColor: '#fca5a5' }}>
          <div className="crf-header">
            <span className="crf-icon">🌐</span>
            <span className="crf-country">{f.name}</span>
            <span className="crf-role">({f.party})</span>
            <span className="crf-level" style={{ color: CR_COLOR[f.risk_level] }}>
              {f.risk_level}
            </span>
            <span className="crf-score">score {f.risk_score}/10</span>
            <span className="crf-source-tag" style={{ color: '#b45309' }}>OSINT Internet</span>
          </div>
          <div className="crf-reason">{f.flag_reason}</div>
          {f.suspicious_signals?.length > 0 && (
            <div className="osint-signals" style={{ margin: '6px 0 0', borderRadius: 6 }}>
              <div className="osint-signals-title">Signals</div>
              {f.suspicious_signals.map((s, j) => (
                <div key={j} className="osint-signal-item">• {s}</div>
              ))}
            </div>
          )}
          {f.sources?.length > 0 && (
            <>
              <button className="osint-sources-toggle"
                      style={{ borderTop: 'none', background: 'none', paddingLeft: 0 }}
                      onClick={() => setOpenIdx(openIdx === i ? null : i)}>
                {openIdx === i ? '▲' : '▼'} {f.sources.length} source(s)
              </button>
              {openIdx === i && (
                <div className="osint-sources-list" style={{ paddingTop: 0 }}>
                  {f.sources.map((s, j) => (
                    <div key={j} className="osint-source-item">
                      <span className="osint-source-num">[{s.index}]</span>
                      <div className="osint-source-body">
                        <a href={s.url} target="_blank" rel="noopener noreferrer"
                           className="osint-source-link">{s.title}</a>
                        <div className="osint-source-relevance">{s.relevance}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      ))}
    </div>
  )
}

const SCOPE_LABELS = {
  negative_news:          'Negative news & crime',
  sanctions_or_pep:       'Sanctions & PEP status',
  business_ownership:     'Corporate ownership & associations',
  legal_issues:           'Litigation & financial distress',
  lifestyle_social_media: 'Lifestyle & digital footprint',
  identity_consistency:   'Identity consistency',
}

const SCOPE_CFG = {
  FLAG:              { color: '#dc2626', bg: '#fef2f2' },
  CLEAR:             { color: '#059669', bg: '#f0fdf4' },
  INSUFFICIENT_DATA: { color: '#9ca3af', bg: '#f9fafb' },
}

function OsintPanel({ name, country, txnId, party, onApplied }) {
  const [status, setStatus]       = useState('idle')
  const [report, setReport]       = useState(null)
  const [sourcesOpen, setOpen]    = useState(false)
  const [err, setErr]             = useState(null)
  const [applying, setApplying]   = useState(false)
  const [applied, setApplied]     = useState(false)

  const applyToTransaction = async () => {
    if (!txnId) return
    setApplying(true)
    try {
      const res = await fetch(`${API}/api/transaction/${txnId}/osint-result`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ ...report, party }),
      })
      if (!res.ok) throw new Error('Failed to apply')
      const updated = await res.json()
      setApplied(true)
      if (onApplied) onApplied(updated)
    } catch (e) {
      setErr(e.message)
    } finally {
      setApplying(false)
    }
  }

  const run = async () => {
    setStatus('loading'); setErr(null)
    try {
      const res = await fetch(`${API}/api/osint-screen`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ name, country }),
      })
      if (!res.ok) { const d = await res.json(); throw new Error(d.error) }
      setReport(await res.json())
      setStatus('done')
    } catch (e) {
      setErr(e.message); setStatus('error')
    }
  }

  const downloadPdf = async () => {
    const res = await fetch(`${API}/api/osint-report-pdf`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(report),
    })
    const blob = await res.blob()
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a')
    a.href     = url
    a.download = `${name.replace(/\s+/g, '_')}_AML_report.pdf`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (status === 'idle') {
    return (
      <button className="osint-trigger-btn" onClick={run}>
        🔍 OSINT Internet Screen — {name}
      </button>
    )
  }

  if (status === 'loading') {
    return (
      <div className="osint-loading">
        <span className="osint-spinner">⟳</span>
        Searching internet sources for <strong>{name}</strong>… this may take 15–30 s
      </div>
    )
  }

  if (status === 'error') {
    return (
      <div className="osint-error">
        OSINT search failed: {err}
        <button className="osint-retry" onClick={run}>Retry</button>
      </div>
    )
  }

  const r     = report
  const level = r.risk_level || 'LOW'
  const levelColor = CR_COLOR[level] || '#6b7280'
  const levelBg    = CR_BG[level]    || '#f3f4f6'
  const isAI       = r._analysis_method === 'ai'

  return (
    <div className="osint-result">
      {/* Result header */}
      <div className="osint-result-header" style={{ borderLeftColor: levelColor }}>
        <span className="osint-score" style={{ background: levelColor }}>
          {r.risk_score}/10
        </span>
        <span className="osint-level" style={{ color: levelColor }}>{level}</span>
        <span className="osint-conf">Confidence: <strong>{r.confidence}</strong></span>
        <span className="osint-method-tag" style={{ background: isAI ? '#ede9fe' : '#fef3c7', color: isAI ? '#6d28d9' : '#92400e' }}>
          {isAI ? 'AI Analysis' : 'Keyword Scan'}
        </span>
        <button className="osint-pdf-btn" onClick={downloadPdf} title="Download PDF report">
          ↓ PDF
        </button>
      </div>

      {/* Summary */}
      <p className="osint-summary">{r.summary}</p>

      {/* Scope grid */}
      {r.scope && (
        <div className="osint-scope-grid">
          {Object.entries(SCOPE_LABELS).map(([key, label]) => {
            const result = r.scope[key] || 'INSUFFICIENT_DATA'
            const cfg    = SCOPE_CFG[result] || SCOPE_CFG.INSUFFICIENT_DATA
            return (
              <div key={key} className="osint-scope-cell"
                   style={{ background: cfg.bg, borderColor: cfg.color + '44' }}>
                <span className="osint-scope-label">{label}</span>
                <span className="osint-scope-result" style={{ color: cfg.color }}>
                  {result.replace('_', ' ')}
                </span>
              </div>
            )
          })}
        </div>
      )}

      {/* Suspicious signals */}
      {r.suspicious_signals?.length > 0 && (
        <div className="osint-signals">
          <div className="osint-signals-title">Key Signals</div>
          {r.suspicious_signals.map((s, i) => (
            <div key={i} className="osint-signal-item">• {s}</div>
          ))}
        </div>
      )}

      {/* Recommended action */}
      {r.recommended_action && (
        <div className="osint-recommended">
          → <strong>{r.recommended_action}</strong>
        </div>
      )}

      {/* Apply flag to transaction */}
      {txnId && ['HIGH', 'CRITICAL'].includes(r.risk_level) && (
        <div className="osint-apply-row">
          {applied ? (
            <span className="osint-applied-ok">✓ OSINT flag applied — transaction status updated</span>
          ) : (
            <button className="osint-apply-btn" onClick={applyToTransaction} disabled={applying}>
              {applying ? 'Applying…' : `⚑ Flag transaction based on OSINT (${r.risk_level})`}
            </button>
          )}
        </div>
      )}

      {/* Sources toggle */}
      <button className="osint-sources-toggle" onClick={() => setOpen(o => !o)}>
        {sourcesOpen ? '▲' : '▼'} {r.sources?.length || 0} internet source(s) found
      </button>

      {sourcesOpen && r.sources?.length > 0 && (
        <div className="osint-sources-list">
          {r.sources.map((s, i) => {
            const raw = r.raw_sources?.find(rs => rs.url === s.url)
            return (
              <div key={i} className="osint-source-item">
                <span className="osint-source-num">[{s.index}]</span>
                <div className="osint-source-body">
                  <a href={s.url} target="_blank" rel="noopener noreferrer"
                     className="osint-source-link">
                    {s.title}
                  </a>
                  <div className="osint-source-relevance">{s.relevance}</div>
                  {raw?.snippet && (
                    <div className="osint-source-snippet">"{raw.snippet}"</div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

// ── Main OfficerPage ───────────────────────────────────────────────────────────
const TABS = [
  { key: 'PENDING_REVIEW', label: 'Alerts' },
  { key: 'CLEAR',          label: 'Auto-Cleared' },
  { key: 'decided',        label: 'Decided' },
  { key: 'all',            label: 'All' },
]

export default function OfficerPage() {
  const [tab, setTab] = useState('PENDING_REVIEW')
  const [search, setSearch] = useState('')
  const [txns, setTxns] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  const fetchTxns = useCallback(async () => {
    setLoading(true)
    let url = `${API}/api/transactions`
    const params = new URLSearchParams()
    if (tab !== 'all' && tab !== 'decided') params.set('status', tab)
    if (search.trim()) params.set('search', search.trim())
    const qs = params.toString()
    try {
      const data = await fetch(`${url}${qs ? '?' + qs : ''}`).then(r => r.json())
      let result = data
      if (tab === 'decided') {
        result = data.filter(t =>
          ['FALSE_POSITIVE', 'ESCALATED', 'NEEDS_INFO'].includes(t.status))
      }
      // sort: pending by priority then time; others by time desc
      result.sort((a, b) => {
        if (tab === 'PENDING_REVIEW') {
          const po = { HIGH: 0, MEDIUM: 1, LOW: 2 }
          const pd = (po[a.priority] ?? 3) - (po[b.priority] ?? 3)
          if (pd !== 0) return pd
        }
        return new Date(b.created_at) - new Date(a.created_at)
      })
      setTxns(result)
      // keep selected in sync
      if (selected) {
        const updated = result.find(t => t.id === selected.id)
        if (updated) setSelected(updated)
      }
    } finally {
      setLoading(false)
    }
  }, [tab, search, selected?.id])

  useEffect(() => { fetchTxns() }, [tab, search])

  const handleUpdate = (updatedTxn) => {
    setTxns(prev => prev.map(t => t.id === updatedTxn.id ? updatedTxn : t))
    setSelected(updatedTxn)
  }

  const alertCount = txns.filter(t => t.status === 'PENDING_REVIEW').length

  return (
    <div className="officer-layout">
      {/* ── Sidebar ── */}
      <aside className="officer-sidebar">
        <div className="sidebar-search-wrap">
          <input
            className="sidebar-search"
            placeholder="Search by name or ID…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>

        <div className="sidebar-tabs">
          {TABS.map(t => (
            <button
              key={t.key}
              className={`sidebar-tab ${tab === t.key ? 'active' : ''}`}
              onClick={() => { setTab(t.key); setSelected(null) }}
            >
              {t.label}
              {t.key === 'PENDING_REVIEW' && alertCount > 0 && (
                <span className="alert-count">{alertCount}</span>
              )}
            </button>
          ))}
        </div>

        <div className="sidebar-list">
          {loading && <div className="sidebar-msg">Loading…</div>}
          {!loading && txns.length === 0 && (
            <div className="sidebar-msg">No transactions found.</div>
          )}
          {!loading && txns.map(t => (
            <AlertItem
              key={t.id}
              txn={t}
              selected={selected?.id === t.id}
              onClick={() => setSelected(t)}
            />
          ))}
        </div>
      </aside>

      {/* ── Main panel ── */}
      <main className="officer-main">
        <TransactionDetail txn={selected} onUpdate={handleUpdate} />
      </main>
    </div>
  )
}
