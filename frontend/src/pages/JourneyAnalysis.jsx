import { useEffect, useState, useRef } from 'react'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'

const TYPE_BADGE = {
  IMPOSSIBLE_SPEED:    { label: 'Impossible Speed', cls: 'bg-red-100 text-red-700 border border-red-200' },
  RETURN_TRIP:         { label: 'Return Trip',       cls: 'bg-orange-100 text-orange-700 border border-orange-200' },
  EXTREME_JOURNEY_TIME:{ label: 'Extreme Time',      cls: 'bg-yellow-100 text-yellow-700 border border-yellow-200' },
}

const CORRIDOR_TYPES = ['urban', 'highway', 'rural']

function fmtTime(secs) {
  if (!secs && secs !== 0) return '—'
  if (secs < 60) return `${secs}s`
  return `${Math.floor(secs / 60)}m ${secs % 60}s`
}

/** Fetches an auth-gated image and renders it as a blob URL */
function AuthImg({ src, alt = '', className = '', onClick }) {
  const [blobUrl, setBlobUrl] = useState(null)
  const [err, setErr]         = useState(false)
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    setErr(false)
    setBlobUrl(null)
    const token = localStorage.getItem('tvvs_token')
    fetch(src, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then(r => { if (!r.ok) throw new Error(r.status); return r.blob() })
      .then(b => { if (mounted.current) setBlobUrl(URL.createObjectURL(b)) })
      .catch(() => { if (mounted.current) setErr(true) })
    return () => {
      mounted.current = false
      if (blobUrl) URL.revokeObjectURL(blobUrl)
    }
  }, [src])

  if (err) return (
    <div className={`flex items-center justify-center bg-gray-100 text-gray-600 text-xs ${className}`}>
      No image
    </div>
  )
  if (!blobUrl) return (
    <div className={`flex items-center justify-center bg-gray-100 animate-pulse ${className}`} />
  )
  return <img src={blobUrl} alt={alt} className={className} onClick={onClick} />
}

export default function JourneyAnalysis() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'

  const [findings, setFindings]     = useState([])
  const [routes, setRoutes]         = useState([])
  const [loading, setLoading]       = useState(true)
  const [tab, setTab]               = useState('findings')
  const [typeFilter, setTypeFilter] = useState('')
  const [showAddRoute, setShowAddRoute] = useState(false)
  const [saving, setSaving]         = useState(false)
  const [lightbox, setLightbox]     = useState(null)   // finding object or null

  const [form, setForm] = useState({
    origin: '', destination: '', distance_km: '', speed_limit_kmh: '',
    max_realistic_kmh: '', country_code: '', corridor_type: 'urban',
  })

  const load = () => {
    setLoading(true)
    Promise.all([api.suspiciousJourneys(), api.journeyRoutes()])
      .then(([sj, rt]) => { setFindings(sj.findings || []); setRoutes(rt) })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleAddRoute = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.createRoute({
        ...form,
        distance_km: parseFloat(form.distance_km),
        speed_limit_kmh: form.speed_limit_kmh ? parseInt(form.speed_limit_kmh) : undefined,
        max_realistic_kmh: parseInt(form.max_realistic_kmh),
        country_code: form.country_code || undefined,
      })
      setShowAddRoute(false)
      setForm({ origin: '', destination: '', distance_km: '', speed_limit_kmh: '', max_realistic_kmh: '', country_code: '', corridor_type: 'urban' })
      load()
    } catch (e) { alert(e.message) }
    finally { setSaving(false) }
  }

  const handleDeleteRoute = async (id) => {
    if (!confirm('Delete this route?')) return
    await api.deleteRoute(id).catch(e => alert(e.message))
    load()
  }

  const filtered = typeFilter ? findings.filter(f => f.type === typeFilter) : findings
  const impossibleCount = findings.filter(f => f.type === 'IMPOSSIBLE_SPEED').length
  const returnTripCount = findings.filter(f => f.type === 'RETURN_TRIP').length

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Journey Analysis</h1>
          <p className="text-gray-600 text-sm mt-1">
            Detect impossible journey speeds and suspicious return trips in ANPR OD studies
          </p>
        </div>
        <button onClick={load}
          className="px-4 py-2 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg transition-colors">
          ↻ Refresh
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Anomalies',   value: findings.length, color: '#6366f1' },
          { label: 'Impossible Speed',  value: impossibleCount,  color: '#ef4444' },
          { label: 'Return Trips',      value: returnTripCount,  color: '#f97316' },
          { label: 'Routes Configured', value: routes.length,    color: '#22c55e' },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide mb-2">{label}</div>
            <div className="text-2xl font-bold" style={{ color }}>{loading ? '…' : value}</div>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-200">
        {[['findings', 'Suspicious Journeys'], ['routes', 'Route Config'], ['about', 'How It Works']].map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              tab === id ? 'border-brand-500 text-brand-400' : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}>
            {label}
          </button>
        ))}
      </div>

      {/* ── Findings tab ── */}
      {tab === 'findings' && (
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <span className="text-xs text-gray-500">Filter:</span>
            {['', 'IMPOSSIBLE_SPEED', 'RETURN_TRIP'].map(t => (
              <button key={t} onClick={() => setTypeFilter(t)}
                className={`px-3 py-1 text-xs rounded-full border transition-colors ${
                  typeFilter === t
                    ? 'bg-brand-600 border-brand-500 text-white'
                    : 'border-gray-300 text-gray-600 hover:border-gray-300'
                }`}>
                {t === '' ? 'All' : t === 'IMPOSSIBLE_SPEED' ? 'Impossible Speed' : 'Return Trips'}
              </button>
            ))}
          </div>

          <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                  <th className="px-3 py-3 w-16">Capture</th>
                  <th className="text-left px-4 py-3">Type</th>
                  <th className="text-left px-4 py-3">Plate</th>
                  <th className="text-left px-4 py-3">Origin</th>
                  <th className="text-left px-4 py-3">Destination</th>
                  <th className="text-left px-4 py-3">Journey Time</th>
                  <th className="text-left px-4 py-3">Implied Speed</th>
                  <th className="text-left px-4 py-3">Study</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={8} className="text-center py-10 text-gray-600">Analysing journeys…</td></tr>
                ) : filtered.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="text-center py-10 text-gray-600">No suspicious journeys detected.</td>
                  </tr>
                ) : filtered.map((f, i) => {
                  const badge = TYPE_BADGE[f.type] || { label: f.type, cls: 'bg-gray-100 text-gray-600' }
                  return (
                    <tr key={i} className="border-b border-gray-200/50 hover:bg-gray-100/30">
                      {/* ANPR vehicle thumbnail */}
                      <td className="px-3 py-2 text-center">
                        {f.image_url ? (
                          <AuthImg
                            src={f.image_url}
                            alt={f.plate}
                            className="w-14 h-9 object-cover rounded cursor-pointer border border-gray-300 hover:border-brand-500 transition-colors"
                            onClick={() => setLightbox(f)}
                          />
                        ) : (
                          <div className="w-14 h-9 bg-gray-100 rounded border border-gray-300 flex items-center justify-center text-gray-600 text-xs">—</div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${badge.cls}`}>{badge.label}</span>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-gray-900">{f.plate}</td>
                      <td className="px-4 py-3 text-xs text-gray-600 max-w-[130px] truncate" title={f.origin}>{f.origin}</td>
                      <td className="px-4 py-3 text-xs text-gray-600 max-w-[130px] truncate" title={f.destination}>
                        {f.destination === f.origin
                          ? <span className="text-orange-600 italic">same site</span>
                          : f.destination}
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-700">{fmtTime(f.elapsed_seconds)}</td>
                      <td className="px-4 py-3 text-xs">
                        {f.implied_speed_kmh
                          ? <span className="text-red-600 font-semibold">{f.implied_speed_kmh} km/h</span>
                          : <span className="text-gray-600">—</span>}
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-500 max-w-[120px] truncate" title={f.study_name}>{f.study_name}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
            {filtered.length > 0 && (
              <div className="px-4 py-3 text-xs text-gray-600">{filtered.length} finding{filtered.length !== 1 ? 's' : ''}</div>
            )}
          </div>
        </div>
      )}

      {/* ── Routes tab ── */}
      {tab === 'routes' && (
        <div className="space-y-4">
          {isAdmin && (
            <div className="flex justify-end">
              <button onClick={() => setShowAddRoute(!showAddRoute)}
                className="px-4 py-2 bg-brand-600 hover:bg-brand-700 border border-brand-600 text-white text-sm font-medium rounded-lg transition-colors">
                {showAddRoute ? '✕ Cancel' : '+ Add Route'}
              </button>
            </div>
          )}

          {showAddRoute && (
            <form onSubmit={handleAddRoute} className="bg-white border border-gray-300 rounded-xl p-5 space-y-4">
              <h3 className="text-sm font-semibold text-gray-900">New Corridor Route</h3>
              <div className="grid grid-cols-2 gap-4">
                {[
                  ['origin', 'Origin site name', 'text'],
                  ['destination', 'Destination site name', 'text'],
                  ['distance_km', 'Distance (km)', 'number'],
                  ['max_realistic_kmh', 'Max realistic speed (km/h)', 'number'],
                  ['speed_limit_kmh', 'Speed limit (km/h, optional)', 'number'],
                  ['country_code', 'Country code (e.g. IND)', 'text'],
                ].map(([field, placeholder, type]) => (
                  <input key={field} type={type} placeholder={placeholder}
                    required={!['speed_limit_kmh', 'country_code'].includes(field)}
                    value={form[field]} onChange={e => setForm(f => ({ ...f, [field]: e.target.value }))}
                    className="px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg text-sm text-gray-900 placeholder-gray-600 focus:outline-none focus:border-brand-500" />
                ))}
                <select value={form.corridor_type} onChange={e => setForm(f => ({ ...f, corridor_type: e.target.value }))}
                  className="px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg text-sm text-gray-900 focus:outline-none focus:border-brand-500">
                  {CORRIDOR_TYPES.map(t => <option key={t}>{t}</option>)}
                </select>
              </div>
              <div className="flex gap-2 justify-end">
                <button type="submit" disabled={saving}
                  className="px-4 py-2 bg-brand-600 hover:bg-brand-500 text-white text-sm font-medium rounded-lg disabled:opacity-50">
                  {saving ? 'Saving…' : 'Save Route'}
                </button>
              </div>
            </form>
          )}

          <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-200">
              <h2 className="text-sm font-semibold text-gray-700">Configured Corridors</h2>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                  <th className="text-left px-4 py-3">Origin</th>
                  <th className="text-left px-4 py-3">Destination</th>
                  <th className="text-left px-4 py-3">Distance</th>
                  <th className="text-left px-4 py-3">Speed Limit</th>
                  <th className="text-left px-4 py-3">Max Realistic</th>
                  <th className="text-left px-4 py-3">Country</th>
                  <th className="text-left px-4 py-3">Type</th>
                  {isAdmin && <th className="px-4 py-3" />}
                </tr>
              </thead>
              <tbody>
                {routes.length === 0 ? (
                  <tr><td colSpan={8} className="text-center py-8 text-gray-600">No routes configured.</td></tr>
                ) : routes.map(r => (
                  <tr key={r.id} className="border-b border-gray-200/50 hover:bg-gray-100/30">
                    <td className="px-4 py-3 text-xs text-gray-700 max-w-[150px] truncate" title={r.origin}>{r.origin}</td>
                    <td className="px-4 py-3 text-xs text-gray-700 max-w-[150px] truncate" title={r.destination}>{r.destination}</td>
                    <td className="px-4 py-3 text-xs text-gray-600">{r.distance_km} km</td>
                    <td className="px-4 py-3 text-xs text-gray-600">{r.speed_limit_kmh ? `${r.speed_limit_kmh} km/h` : '—'}</td>
                    <td className="px-4 py-3 text-xs text-red-600 font-semibold">{r.max_realistic_kmh} km/h</td>
                    <td className="px-4 py-3 text-xs text-gray-500">{r.country_code || '—'}</td>
                    <td className="px-4 py-3 text-xs text-gray-500 capitalize">{r.corridor_type || '—'}</td>
                    {isAdmin && (
                      <td className="px-4 py-3">
                        <button onClick={() => handleDeleteRoute(r.id)}
                          className="text-gray-600 hover:text-red-400 text-xs transition-colors">✕</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── How it works tab ── */}
      {tab === 'about' && (
        <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-5">
          <h2 className="text-sm font-semibold text-gray-700">How Journey Analysis Works</h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs text-gray-600">
            <div className="space-y-2">
              <div className="text-brand-400 font-semibold text-sm">Impossible Speed Detection</div>
              <p>When an ANPR camera matches a plate across two sites, the system calculates
                implied travel speed: <code className="text-gray-700 bg-gray-100 px-1 rounded">distance ÷ journey_time</code>.
                If the implied speed exceeds the corridor maximum, the journey is flagged.</p>
            </div>
            <div className="space-y-2">
              <div className="text-brand-400 font-semibold text-sm">Return Trip Detection</div>
              <p>The system checks if the same plate passes the same ANPR site in opposite
                directions within a 30-minute window — indicating a cloned plate or u-turn event.</p>
            </div>
            <div className="space-y-2">
              <div className="text-brand-400 font-semibold text-sm">Vehicle Capture Images</div>
              <p>Each suspicious finding links back to the original ANPR camera capture.
                Click any thumbnail in the findings table to view the full vehicle image,
                plate overlay, speed reading, site name, and timestamp as recorded by the camera.</p>
            </div>
            <div className="space-y-2">
              <div className="text-brand-400 font-semibold text-sm">Route Configuration</div>
              <p>Corridors are configured in Route Config. Each route defines origin/destination
                site names, distance, and maximum realistic speed. Routes are bidirectional —
                one entry covers both A→B and B→A.</p>
            </div>
          </div>
        </div>
      )}

      {/* ── Lightbox ── */}
      {lightbox && (
        <div className="fixed inset-0 bg-black/90 z-50 flex items-center justify-center p-4"
          onClick={() => setLightbox(null)}>
          <div className="bg-white border border-gray-300 rounded-2xl overflow-hidden max-w-2xl w-full shadow-2xl"
            onClick={e => e.stopPropagation()}>

            {/* Image */}
            <div className="relative bg-black">
              {lightbox.image_url ? (
                <AuthImg
                  src={lightbox.image_url}
                  alt={lightbox.plate}
                  className="w-full max-h-72 object-contain"
                />
              ) : (
                <div className="w-full h-48 flex items-center justify-center text-gray-600">No image available</div>
              )}
              {/* Plate overlay on image */}
              <div className="absolute bottom-2 left-2 bg-yellow-400 text-black font-bold text-lg px-4 py-1 rounded font-mono tracking-wider shadow-lg">
                {lightbox.plate}
              </div>
              {/* Anomaly badge */}
              <div className={`absolute top-2 right-2 text-xs px-2 py-1 rounded-full font-medium ${(TYPE_BADGE[lightbox.type] || {}).cls || 'bg-gray-100 text-gray-600'}`}>
                {(TYPE_BADGE[lightbox.type] || {}).label || lightbox.type}
              </div>
            </div>

            {/* Details */}
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <div className="text-gray-500 mb-1">Site / Origin</div>
                  <div className="text-gray-900">{lightbox.origin}</div>
                </div>
                <div>
                  <div className="text-gray-500 mb-1">Destination</div>
                  <div className="text-gray-900">
                    {lightbox.destination === lightbox.origin
                      ? <span className="text-orange-600 italic">same site (return trip)</span>
                      : lightbox.destination}
                  </div>
                </div>
                <div>
                  <div className="text-gray-500 mb-1">Journey Time</div>
                  <div className="text-gray-900">{fmtTime(lightbox.elapsed_seconds)}</div>
                </div>
                <div>
                  <div className="text-gray-500 mb-1">Implied Speed</div>
                  <div className={lightbox.implied_speed_kmh ? 'text-red-600 font-semibold' : 'text-gray-500'}>
                    {lightbox.implied_speed_kmh ? `${lightbox.implied_speed_kmh} km/h` : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-gray-500 mb-1">Captured At</div>
                  <div className="text-gray-700 font-mono">{lightbox.captured_at?.slice(0, 19).replace('T', ' ')}</div>
                </div>
                <div>
                  <div className="text-gray-500 mb-1">Study</div>
                  <div className="text-gray-600 truncate">{lightbox.study_name}</div>
                </div>
              </div>

              <div className="bg-gray-100 rounded-lg px-3 py-2 text-xs text-gray-600">
                <span className="text-gray-500">Reason: </span>{lightbox.reason}
              </div>

              <div className="flex justify-end">
                <button onClick={() => setLightbox(null)}
                  className="px-4 py-2 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-700 text-sm rounded-lg transition-colors">
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
