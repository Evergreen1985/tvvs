import { useState } from 'react'
import { api } from '../api'

const COUNTRIES = ['UK', 'IND', 'USA', 'DEU', 'UAE', 'AUS', 'CAN', 'FRA', 'JPN']

const SOURCE_BADGE = {
  live:  'bg-green-900/40 border-green-700 text-green-300',
  mock:  'bg-gray-100 border-gray-300 text-gray-600',
  error: 'bg-red-900/30 border-red-700 text-red-400',
}

function Flag({ found, stolen, expired, sanctions }) {
  if (stolen)    return <span className="px-2 py-0.5 rounded text-xs font-bold bg-red-600 text-gray-900">STOLEN</span>
  if (sanctions) return <span className="px-2 py-0.5 rounded text-xs font-bold bg-orange-600 text-gray-900">SANCTIONS</span>
  if (!found)    return <span className="px-2 py-0.5 rounded text-xs font-bold bg-gray-200 text-gray-700">NOT FOUND</span>
  if (expired)   return <span className="px-2 py-0.5 rounded text-xs font-bold bg-yellow-600 text-gray-900">EXPIRED</span>
  return <span className="px-2 py-0.5 rounded text-xs font-bold bg-green-700 text-white">CLEAR</span>
}

function RegistryRow({ label, value }) {
  if (value == null || value === '' || value === false) return null
  const display = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return (
    <div className="flex justify-between items-start gap-2 py-1 border-b border-gray-200/50">
      <span className="text-xs text-gray-500 shrink-0">{label}</span>
      <span className="text-xs text-gray-200 text-right max-w-[60%] break-words">{display}</span>
    </div>
  )
}

// Render all registry fields except the known control fields
const SKIP_KEYS = new Set(['found','stolen','sanctions_match','registration_expired','confidence','source','reason'])

function RegistryFields({ data }) {
  const entries = Object.entries(data).filter(([k]) => !SKIP_KEYS.has(k))
  if (!entries.length) return <p className="text-xs text-gray-600 py-2">No additional fields returned.</p>
  return (
    <div className="space-y-0">
      {entries.map(([k, v]) => (
        <RegistryRow key={k} label={k.replace(/_/g, ' ')} value={v === false ? null : v} />
      ))}
    </div>
  )
}

// ── Inline panel shown inside Case detail ─────────────────────────────────────

export function CaseRegistryPanel({ caseData }) {
  const registryRaw = caseData?.validation_layers?.layer2?.details?.registry
  const [manualResult, setManualResult] = useState(null)
  const [loading, setLoading]           = useState(false)
  const [error, setError]               = useState('')

  const refresh = async () => {
    if (!caseData.detected_plate) return
    setLoading(true); setError('')
    try {
      const res = await api.registryLookup(caseData.detected_plate, caseData.country_code)
      setManualResult(res)
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  const data = manualResult ?? registryRaw

  if (!data && !caseData.detected_plate) {
    return <p className="text-xs text-gray-600">No plate detected — registry lookup unavailable.</p>
  }

  const isLive = data?.source?.includes('live')
  const badgeClass = data?.source?.includes('error') ? SOURCE_BADGE.error : isLive ? SOURCE_BADGE.live : SOURCE_BADGE.mock

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {data && <Flag found={data.found} stolen={data.stolen} expired={data.registration_expired} sanctions={data.sanctions_match} />}
          {data?.source && (
            <span className={`text-xs px-2 py-0.5 rounded border ${badgeClass}`}>
              {isLive ? '● Live' : '○ Mock'} · {data.source}
            </span>
          )}
        </div>
        {caseData.detected_plate && (
          <button onClick={refresh} disabled={loading}
            className="text-xs text-brand-400 hover:text-brand-300 disabled:opacity-50 transition-colors">
            {loading ? 'Querying…' : '↻ Re-query'}
          </button>
        )}
      </div>

      {error && <p className="text-xs text-red-400">{error}</p>}

      {data ? (
        data.found
          ? <RegistryFields data={data} />
          : <p className="text-xs text-gray-500 py-2">{data.reason ?? 'Not found in registry.'}</p>
      ) : (
        <p className="text-xs text-gray-600">No registry data stored for this case.</p>
      )}

      {data?.confidence != null && (
        <div className="flex items-center gap-2 pt-1">
          <span className="text-xs text-gray-500">Registry confidence</span>
          <div className="flex-1 h-1 bg-gray-200 rounded-full overflow-hidden">
            <div className="h-full bg-brand-500 rounded-full" style={{ width: `${data.confidence * 100}%` }} />
          </div>
          <span className="text-xs text-gray-600">{(data.confidence * 100).toFixed(0)}%</span>
        </div>
      )}
    </div>
  )
}


// ── Standalone lookup tool (used in Cases page header) ────────────────────────

export default function RegistryLookupTool({ onClose }) {
  const [plate, setPlate]       = useState('')
  const [country, setCountry]   = useState('UK')
  const [result, setResult]     = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState('')

  const lookup = async (e) => {
    e.preventDefault()
    if (!plate.trim()) return
    setLoading(true); setError(''); setResult(null)
    try {
      const res = await api.registryLookup(plate.trim(), country)
      setResult(res)
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  const isLive = result?.source?.includes('live')
  const badgeClass = result?.source?.includes('error') ? SOURCE_BADGE.error : isLive ? SOURCE_BADGE.live : SOURCE_BADGE.mock

  return (
    <div className="bg-white border border-gray-300 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold text-gray-900">Manual Registry Lookup</div>
          <div className="text-xs text-gray-500 mt-0.5">Query any plate against the national registry</div>
        </div>
        <button onClick={onClose} className="text-gray-600 hover:text-gray-900 text-lg">×</button>
      </div>

      <form onSubmit={lookup} className="flex gap-2">
        <input
          value={plate}
          onChange={e => setPlate(e.target.value.toUpperCase())}
          placeholder="Enter plate e.g. AA19AAA"
          className="flex-1 bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500 font-mono uppercase placeholder-gray-600"
        />
        <select value={country} onChange={e => setCountry(e.target.value)}
          className="bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500">
          {COUNTRIES.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <button type="submit" disabled={loading || !plate.trim()}
          className="px-4 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-40 text-white text-sm font-semibold rounded-lg transition-colors">
          {loading ? '…' : 'Lookup'}
        </button>
      </form>

      {error && <p className="text-xs text-red-400">{error}</p>}

      {result && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Flag found={result.found} stolen={result.stolen} expired={result.registration_expired} sanctions={result.sanctions_match} />
            <span className={`text-xs px-2 py-0.5 rounded border ${badgeClass}`}>
              {isLive ? '● Live' : '○ Mock'} · {result.source}
            </span>
          </div>
          {result.found
            ? <RegistryFields data={result} />
            : <p className="text-xs text-gray-500">{result.reason}</p>}
          {result.confidence != null && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-500">Confidence</span>
              <div className="flex-1 h-1 bg-gray-200 rounded-full overflow-hidden">
                <div className="h-full bg-brand-500 rounded-full" style={{ width: `${result.confidence * 100}%` }} />
              </div>
              <span className="text-xs text-gray-600">{(result.confidence * 100).toFixed(0)}%</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
