import { useState } from 'react'

const SERVICES = [
  {
    id: 'vehicle_validation',
    label: 'Vehicle Validation',
    icon: '◉',
    desc: 'AI-powered plate recognition, document parsing & fraud detection',
    highlights: ['95%+ auto-approval rate', '< 2s processing', 'Multi-country registries'],
  },
  {
    id: 'traffic_studies',
    label: 'Traffic Studies',
    icon: '⟳',
    desc: 'TMC, ANPR, pedestrian, queue & parking survey management',
    highlights: ['5 study types', 'Real-time dashboard', 'Excel & PDF export'],
  },
  {
    id: 'analytics',
    label: 'Analytics',
    icon: '◈',
    desc: 'Live dashboards, ML performance metrics & journey analysis',
    highlights: ['50+ chart types', 'Role-based views', 'Scheduled reports'],
  },
  {
    id: 'full_suite',
    label: 'Full Suite',
    icon: '▦',
    desc: 'The complete traffic & vehicle intelligence platform',
    highlights: ['All modules included', '100% cloud-native', 'SLA-backed support'],
  },
]

const TIMEZONES = [
  'UTC', 'Asia/Kolkata', 'Europe/London', 'America/New_York',
  'America/Los_Angeles', 'Asia/Dubai', 'Australia/Sydney', 'Asia/Singapore',
]

const TIMES = Array.from({ length: 19 }, (_, i) => {
  const h = i + 8
  return [`${String(h).padStart(2, '0')}:00`, `${String(h).padStart(2, '0')}:30`]
}).flat()

function today() {
  return new Date().toISOString().split('T')[0]
}

export default function LandingPage() {
  const [selectedService, setSelectedService] = useState('')
  const [form, setForm] = useState({
    name: '', email: '', organization: '', phone: '',
    preferred_date: today(), preferred_time: '10:00', timezone: 'Asia/Kolkata', message: '',
  })
  const [step, setStep] = useState('service')  // service | form | done
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handle = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }))

  const submit = async e => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await fetch('/api/demo/request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, service_type: selectedService }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Submission failed')
      setStep('done')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      {/* Nav */}
      <nav className="border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <div>
          <span className="text-xs font-semibold text-brand-500 tracking-widest uppercase">IntelliVerify</span>
          <div className="text-sm font-bold text-gray-900 leading-tight">AI Solutions · intelliverify.ai</div>
        </div>
        <a href="/"
           className="text-xs text-gray-600 hover:text-gray-900 border border-gray-300 hover:border-gray-400 px-3 py-1.5 rounded-lg transition-colors">
          Client Login →
        </a>
      </nav>

      <div className="max-w-5xl mx-auto px-6 py-16">

        {/* Hero */}
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 bg-brand-900/30 border border-brand-700/40 text-brand-400 text-xs font-medium px-3 py-1.5 rounded-full mb-6">
            <span className="w-1.5 h-1.5 rounded-full bg-brand-400 animate-pulse"></span>
            Free live demonstration — no commitment
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4 leading-tight">
            See IntelliVerify in Action
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Book a personalised demo and watch our AI process real vehicle data, run traffic studies, and generate insights — live, with your questions answered in real time.
          </p>
        </div>

        {step === 'done' ? (
          <div className="max-w-lg mx-auto text-center bg-white border border-gray-200 rounded-2xl p-10">
            <div className="text-5xl mb-4">✓</div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Request Received!</h2>
            <p className="text-gray-600 mb-6">
              We'll confirm your demo slot within 24 hours and send a Google Meet link to your email.
            </p>
            <button
              onClick={() => { setStep('service'); setSelectedService(''); setForm({ name: '', email: '', organization: '', phone: '', preferred_date: today(), preferred_time: '10:00', timezone: 'Asia/Kolkata', message: '' }) }}
              className="text-sm text-gray-500 hover:text-gray-900 transition-colors"
            >
              Book another demo
            </button>
          </div>
        ) : step === 'service' ? (
          <>
            <h2 className="text-xl font-semibold text-gray-900 text-center mb-8">
              Which product would you like to demo?
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
              {SERVICES.map(svc => (
                <button
                  key={svc.id}
                  onClick={() => { setSelectedService(svc.id); setStep('form') }}
                  className="text-left bg-white hover:bg-gray-100 border border-gray-200 hover:border-brand-600 rounded-xl p-6 transition-all group"
                >
                  <div className="flex items-start gap-4">
                    <span className="text-2xl text-brand-400 mt-0.5">{svc.icon}</span>
                    <div className="flex-1">
                      <div className="font-semibold text-gray-900 text-lg mb-1 group-hover:text-brand-300 transition-colors">
                        {svc.label}
                      </div>
                      <div className="text-sm text-gray-600 mb-3">{svc.desc}</div>
                      <ul className="space-y-1">
                        {svc.highlights.map(h => (
                          <li key={h} className="text-xs text-gray-500 flex items-center gap-1.5">
                            <span className="text-brand-500">✓</span> {h}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </>
        ) : (
          <div className="max-w-2xl mx-auto">
            <button onClick={() => setStep('service')} className="text-sm text-gray-500 hover:text-gray-900 mb-6 flex items-center gap-1 transition-colors">
              ← Back
            </button>

            <div className="bg-white border border-gray-200 rounded-2xl p-8">
              <div className="flex items-center gap-3 mb-6">
                <span className="text-2xl text-brand-400">
                  {SERVICES.find(s => s.id === selectedService)?.icon}
                </span>
                <div>
                  <div className="font-semibold text-gray-900">
                    {SERVICES.find(s => s.id === selectedService)?.label} Demo
                  </div>
                  <div className="text-xs text-gray-500">Fill in your details and preferred slot</div>
                </div>
              </div>

              <form onSubmit={submit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <Field label="Full Name *" name="name" value={form.name} onChange={handle} required />
                  <Field label="Work Email *" name="email" type="email" value={form.email} onChange={handle} required />
                  <Field label="Organisation *" name="organization" value={form.organization} onChange={handle} required />
                  <Field label="Phone" name="phone" value={form.phone} onChange={handle} />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <Field label="Preferred Date *" name="preferred_date" type="date"
                         value={form.preferred_date} onChange={handle} required min={today()} />
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">Preferred Time *</label>
                    <select name="preferred_time" value={form.preferred_time} onChange={handle} required
                            className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500">
                      {TIMES.map(t => <option key={t} value={t}>{t}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">Timezone *</label>
                    <select name="timezone" value={form.timezone} onChange={handle}
                            className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500">
                      {TIMEZONES.map(tz => <option key={tz} value={tz}>{tz}</option>)}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs text-gray-600 mb-1">Anything specific you'd like to see?</label>
                  <textarea
                    name="message"
                    value={form.message}
                    onChange={handle}
                    rows={3}
                    placeholder="e.g. We process 500 vehicles/day and need DVLA integration..."
                    className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 placeholder-gray-600 focus:outline-none focus:border-brand-500 resize-none"
                  />
                </div>

                {error && <p className="text-red-400 text-sm">{error}</p>}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors text-sm"
                >
                  {loading ? 'Submitting…' : 'Request Demo →'}
                </button>

                <p className="text-xs text-gray-600 text-center">
                  We'll send a Google Meet link to your email within 24 hours. No sales pressure — promise.
                </p>
              </form>
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="border-t border-gray-900 py-8 text-center">
        <p className="text-xs text-gray-600">
          © 2026 IntelliVerify AI Solutions · intelliverify.ai · gowrisainath@intelliverify.ai
        </p>
      </div>
    </div>
  )
}

function Field({ label, name, type = 'text', value, onChange, required, min }) {
  return (
    <div>
      <label className="block text-xs text-gray-600 mb-1">{label}</label>
      <input
        type={type}
        name={name}
        value={value}
        onChange={onChange}
        required={required}
        min={min}
        className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
      />
    </div>
  )
}
