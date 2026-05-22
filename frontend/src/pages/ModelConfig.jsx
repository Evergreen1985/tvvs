import { useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'

const STAGE_ICONS = {
  enhancement:       '🔆',
  vehicle_detection: '🚗',
  plate_ocr:         '🔤',
  llm_reasoning:     '🧠',
}

const STAGE_ORDER = ['enhancement', 'vehicle_detection', 'plate_ocr', 'llm_reasoning']

function Badge({ paid }) {
  return paid
    ? <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-yellow-100 border border-yellow-200 text-yellow-700">Paid</span>
    : <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-green-100 border border-green-200 text-green-700">Free</span>
}

function StatusDot({ hasKey, isPaid, provider }) {
  if (!isPaid) return <span className="w-2 h-2 rounded-full bg-green-500 inline-block" title="Ready" />
  if (hasKey)  return <span className="w-2 h-2 rounded-full bg-green-500 inline-block" title="API key configured" />
  return <span className="w-2 h-2 rounded-full bg-yellow-500 inline-block" title="API key required" />
}

export default function ModelConfig() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'

  const [data, setData]           = useState(null)   // { stages, catalogue }
  const [loading, setLoading]     = useState(true)
  const [saving, setSaving]       = useState({})      // stage -> bool
  const [testing, setTesting]     = useState({})      // stage -> bool
  const [testResult, setTestResult] = useState({})   // stage -> { ok, message }
  const [forms, setForms]         = useState({})      // stage -> form values
  const [expanded, setExpanded]   = useState({})      // stage -> bool

  const load = () => {
    setLoading(true)
    api.modelConfigs()
      .then(d => {
        setData(d)
        const init = {}
        for (const s of d.stages) {
          init[s.stage] = {
            provider:      s.provider,
            model_variant: s.model_variant || '',
            api_key:       '',
            api_secret:    '',
            api_endpoint:  s.api_endpoint || '',
          }
        }
        setForms(init)
      })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleSave = async (stage) => {
    setSaving(s => ({ ...s, [stage]: true }))
    setTestResult(r => ({ ...r, [stage]: null }))
    try {
      await api.updateModelConfig(stage, forms[stage])
      load()
    } catch (e) { alert(e.message) }
    finally { setSaving(s => ({ ...s, [stage]: false })) }
  }

  const handleTest = async (stage) => {
    setTesting(t => ({ ...t, [stage]: true }))
    setTestResult(r => ({ ...r, [stage]: null }))
    try {
      const result = await api.testModelConfig(stage)
      setTestResult(r => ({ ...r, [stage]: result }))
    } catch (e) {
      setTestResult(r => ({ ...r, [stage]: { ok: false, message: e.message } }))
    } finally {
      setTesting(t => ({ ...t, [stage]: false }))
    }
  }

  const setForm = (stage, key, value) => {
    setForms(f => ({ ...f, [stage]: { ...f[stage], [key]: value } }))
  }

  if (loading) return (
    <div className="p-6 flex items-center justify-center h-64">
      <div className="text-gray-500">Loading model configuration…</div>
    </div>
  )

  const stageMap = {}
  for (const s of (data?.stages || [])) stageMap[s.stage] = s

  return (
    <div className="p-6 space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Model Configuration</h1>
          <p className="text-gray-600 text-sm mt-1">
            Select free or paid AI providers for each pipeline stage. Changes take effect immediately.
          </p>
        </div>
        <button onClick={load}
          className="px-4 py-2 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg transition-colors">
          ↻ Refresh
        </button>
      </div>

      {/* Pipeline overview */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2">
        {STAGE_ORDER.map((stageId, i) => {
          const s = stageMap[stageId]
          if (!s) return null
          return (
            <div key={stageId} className="flex items-center gap-2">
              <div className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-medium whitespace-nowrap ${
                s.is_paid ? 'border-yellow-200 bg-yellow-50 text-yellow-700' : 'border-green-200 bg-green-50 text-green-700'
              }`}>
                <StatusDot hasKey={s.has_api_key} isPaid={s.is_paid} />
                <span>{STAGE_ICONS[stageId]}</span>
                <span>{s.stage_label}</span>
                <span className="text-gray-500">·</span>
                <span>{s.provider_label?.split(' ')[0]}</span>
              </div>
              {i < STAGE_ORDER.length - 1 && <span className="text-gray-600 text-lg">→</span>}
            </div>
          )
        })}
      </div>

      {/* Stage cards */}
      {STAGE_ORDER.map(stageId => {
        const current = stageMap[stageId]
        if (!current) return null
        const catalogue = (data?.catalogue?.[stageId] || [])
        const form = forms[stageId] || {}
        const selectedProvider = catalogue.find(p => p.id === form.provider)
        const isSaving = saving[stageId]
        const isTesting = testing[stageId]
        const result = testResult[stageId]
        const isExpanded = expanded[stageId] !== false  // default open

        return (
          <div key={stageId} className="bg-white border border-gray-200 rounded-xl overflow-hidden">
            {/* Card header */}
            <button
              onClick={() => setExpanded(e => ({ ...e, [stageId]: !isExpanded }))}
              className="w-full flex items-center justify-between px-5 py-4 hover:bg-gray-200/50 transition-colors">
              <div className="flex items-center gap-3">
                <span className="text-xl">{STAGE_ICONS[stageId]}</span>
                <div className="text-left">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-gray-900">{current.stage_label}</span>
                    <Badge paid={current.is_paid} />
                    {current.is_paid && !current.has_api_key && (
                      <span className="text-xs text-yellow-600">⚠ API key required</span>
                    )}
                  </div>
                  <div className="text-xs text-gray-500 mt-0.5">
                    {current.provider_label}
                    {current.model_variant && <span className="ml-1 text-gray-600">· {current.model_variant}</span>}
                    {current.cost_note && <span className="ml-2 text-gray-600">· {current.cost_note}</span>}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <StatusDot hasKey={current.has_api_key} isPaid={current.is_paid} />
                <span className="text-gray-600 text-xs">{isExpanded ? '▲' : '▼'}</span>
              </div>
            </button>

            {isExpanded && (
              <div className="px-5 pb-5 space-y-5 border-t border-gray-200">

                {/* Provider selector */}
                <div className="pt-4">
                  <div className="text-xs text-gray-500 uppercase tracking-wide mb-3">Select Provider</div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {catalogue.map(p => (
                      <label key={p.id}
                        className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
                          form.provider === p.id
                            ? 'border-brand-500 bg-brand-50'
                            : 'border-gray-300 hover:border-gray-300 bg-gray-100/30'
                        } ${!isAdmin ? 'pointer-events-none' : ''}`}>
                        <input type="radio" name={`provider-${stageId}`} value={p.id}
                          checked={form.provider === p.id}
                          onChange={() => setForm(stageId, 'provider', p.id)}
                          disabled={!isAdmin}
                          className="mt-0.5 accent-brand-500" />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-sm font-medium text-gray-900">{p.label}</span>
                            <Badge paid={p.is_paid} />
                          </div>
                          <div className="text-xs text-gray-600 mt-0.5 leading-relaxed">{p.description}</div>
                          <div className="text-xs text-gray-500 mt-1">{p.cost_note}</div>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>

                {/* Dynamic fields for selected provider */}
                {selectedProvider?.fields?.length > 0 && isAdmin && (
                  <div className="space-y-3">
                    <div className="text-xs text-gray-500 uppercase tracking-wide">Configuration</div>
                    {selectedProvider.fields.map(field => (
                      <div key={field.key}>
                        <label className="block text-xs text-gray-600 mb-1">
                          {field.label}
                          {field.hint && <span className="ml-2 text-gray-600">{field.hint}</span>}
                        </label>
                        {field.type === 'select' ? (
                          <select
                            value={form[field.key] || field.default || ''}
                            onChange={e => setForm(stageId, field.key, e.target.value)}
                            className="w-full max-w-xs px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg text-sm text-gray-900 focus:outline-none focus:border-brand-500">
                            {field.options.map(o => <option key={o} value={o}>{o}</option>)}
                          </select>
                        ) : (
                          <input
                            type={field.type === 'password' ? 'password' : 'text'}
                            placeholder={
                              field.type === 'password' && current.has_api_key
                                ? '••••••• (leave blank to keep current)'
                                : field.label
                            }
                            value={form[field.key] || ''}
                            onChange={e => setForm(stageId, field.key === 'api_secret' ? 'api_secret'
                              : field.key === 'api_endpoint' ? 'api_endpoint'
                              : field.key === 'api_key' ? 'api_key'
                              : field.key, e.target.value)}
                            className="w-full max-w-sm px-3 py-2 bg-gray-100 border border-gray-300 rounded-lg text-sm text-gray-900 placeholder-gray-600 focus:outline-none focus:border-brand-500 font-mono" />
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Actions */}
                {isAdmin && (
                  <div className="flex items-center gap-3 pt-2">
                    <button onClick={() => handleSave(stageId)} disabled={isSaving}
                      className="px-4 py-2 bg-brand-600 hover:bg-brand-500 text-white text-sm font-medium rounded-lg disabled:opacity-50 transition-colors">
                      {isSaving ? 'Saving…' : 'Save'}
                    </button>
                    <button onClick={() => handleTest(stageId)} disabled={isTesting}
                      className="px-4 py-2 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg disabled:opacity-50 transition-colors">
                      {isTesting ? 'Testing…' : '⚡ Test Connection'}
                    </button>

                    {result && (
                      <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-lg ${
                        result.ok ? 'bg-green-50 border border-green-200 text-green-700'
                                  : 'bg-red-50 border border-red-200 text-red-700'
                      }`}>
                        <span>{result.ok ? '✓' : '✗'}</span>
                        <span>{result.message}</span>
                      </div>
                    )}
                  </div>
                )}

                {!isAdmin && (
                  <div className="text-xs text-gray-600 pt-2">Admin access required to change model configuration.</div>
                )}
              </div>
            )}
          </div>
        )
      })}

      {/* Info box */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 text-xs text-gray-600 space-y-2">
        <div className="text-gray-700 font-semibold text-sm">How model selection affects billing</div>
        <p>Free providers run locally on your server — no per-use cost, no API key needed. Paid providers send
          image data to a cloud API and charge per image or per month. API keys are stored encrypted and never
          returned to the browser in plaintext.</p>
        <p>You can switch providers at any time. The new provider takes effect immediately on the next validation
          request — no restart required.</p>
      </div>
    </div>
  )
}
