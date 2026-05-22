import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell, Legend, LabelList,
} from 'recharts'
import { api } from '../api'

const PIE_COLORS = ['#22c55e', '#eab308', '#3b82f6', '#ef4444', '#10b981', '#f43f5e']

export default function Analytics() {
  const [summary, setSummary]       = useState(null)
  const [trend, setTrend]           = useState([])
  const [confDist, setConfDist]     = useState(null)
  const [monthly, setMonthly]       = useState([])
  const [sla, setSla]               = useState(null)
  const [studyStats, setStudyStats] = useState(null)
  const [days, setDays]             = useState(7)
  const [loading, setLoading]       = useState(true)

  const load = () => {
    Promise.all([
      api.summary(), api.trend(days), api.confidenceDist(),
      api.monthlyCases(), api.slaPerformance(), api.studyStats(),
    ]).then(([s, t, c, m, sl, ss]) => {
      setSummary(s); setTrend(t); setConfDist(c)
      setMonthly(m); setSla(sl); setStudyStats(ss)
    }).finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [days])

  if (loading) return <div className="flex items-center justify-center h-64 text-gray-500 text-sm">Loading analytics...</div>

  const statusData = [
    { name: 'Auto Approved', value: summary.auto_approved },
    { name: 'Soft Flagged',  value: summary.soft_flagged },
    { name: 'Human Queue',   value: summary.human_queue },
    { name: 'Hard Blocked',  value: summary.hard_blocked },
    { name: 'Rev. Approved', value: summary.reviewed_approved },
    { name: 'Rev. Rejected', value: summary.reviewed_rejected },
  ].filter(d => d.value > 0)

  const countryData = Object.entries(summary.cases_by_country || {}).map(([k, v]) => ({ country: k, cases: v }))
  const typeData = Object.entries(summary.cases_by_input_type || {}).map(([k, v]) => ({ type: k, cases: v }))
  const confData = Object.entries(confDist || {}).map(([k, v]) => ({ range: k, count: v }))
  const accuracyData = Object.entries(summary.accuracy_by_country || {}).map(([k, v]) => ({ country: k, rate: v }))

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
          <p className="text-gray-600 text-sm mt-1">System performance metrics and trends</p>
        </div>
        <div className="flex gap-2">
          {[7, 14, 30].map(d => (
            <button key={d} onClick={() => setDays(d)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                days === d ? 'bg-brand-600 border-brand-500 text-white' : 'bg-gray-100 border-gray-300 text-gray-600 hover:border-gray-400'
              }`}>{d}d</button>
          ))}
        </div>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Cases', value: summary.total_cases, color: '#3b82f6' },
          { label: 'Auto-Approve Rate', value: `${summary.auto_approve_rate?.toFixed(1)}%`, color: '#22c55e' },
          { label: 'Avg Confidence', value: `${((summary.avg_confidence ?? 0) * 100).toFixed(1)}%`, color: '#8b5cf6' },
          { label: 'Avg Processing', value: `${summary.avg_processing_time_ms?.toFixed(0)}ms`, color: '#f59e0b' },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide mb-2">{label}</div>
            <div className="text-2xl font-bold" style={{ color }}>{value}</div>
          </div>
        ))}
      </div>

      {/* Trend chart */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Validation Volume — Last {days} Days</h2>
        {trend.every(t => t.total === 0) ? (
          <div className="text-center py-10 text-gray-600 text-sm">
            All cases were seeded today — trend shows today's data only.<br />
            Submit new cases to see the trend grow over time.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={trend} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="date" tick={{ fill: '#4b5563', fontSize: 11 }}
                tickFormatter={d => d.slice(5)} />
              <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="total" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} name="Total" />
              <Line type="monotone" dataKey="approved" stroke="#22c55e" strokeWidth={2} dot={{ r: 3 }} name="Approved" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Status pie */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Decision Distribution</h2>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie data={statusData} cx="40%" cy="50%" innerRadius={60} outerRadius={95}
                dataKey="value" nameKey="name" paddingAngle={2}>
                {statusData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
              </Pie>
              <Legend iconSize={8} wrapperStyle={{ fontSize: 11, color: '#374151' }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Accuracy by country */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Approval Rate by Country (%)</h2>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={accuracyData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="country" tick={{ fill: '#4b5563', fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="rate" fill="#22c55e" radius={[4, 4, 0, 0]} name="Approval %" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Row 3 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Confidence dist */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Confidence Score Distribution</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={confData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="range" tick={{ fill: '#4b5563', fontSize: 11 }} />
              <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} name="Cases" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Input type breakdown */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Cases by Input Type</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={typeData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="type" tick={{ fill: '#4b5563', fontSize: 11 }} />
              <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="cases" fill="#f59e0b" radius={[4, 4, 0, 0]} name="Cases" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ── Monthly case volume ─────────────────────────────────────────── */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Monthly Case Volume — Last 12 Months</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={monthly} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="month" tick={{ fill: '#4b5563', fontSize: 10 }} interval={0} angle={-30} textAnchor="end" height={45} />
            <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
            <Legend iconSize={8} wrapperStyle={{ fontSize: 11, color: '#374151' }} />
            <Bar dataKey="total"    fill="#6366f1" radius={[3,3,0,0]} name="Total" />
            <Bar dataKey="approved" fill="#22c55e" radius={[3,3,0,0]} name="Approved" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* ── SLA Performance + Study Stats ──────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* SLA Performance */}
        {sla && (
          <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
            <h2 className="text-sm font-semibold text-gray-700">SLA Performance</h2>
            <div className="grid grid-cols-2 gap-3">
              {[
                { label: 'Total Queued',    value: sla.total_queued,      color: '#6366f1' },
                { label: 'Resolved',        value: sla.total_resolved,    color: '#22c55e' },
                { label: 'SLA Pass Rate',   value: `${sla.sla_resolution_rate_pct}%`, color: '#10b981' },
                { label: 'Breach Rate',     value: `${sla.breach_rate_pct}%`,         color: sla.breach_rate_pct > 10 ? '#ef4444' : '#f59e0b' },
              ].map(({ label, value, color }) => (
                <div key={label} className="bg-gray-100 rounded-lg p-3">
                  <div className="text-xs text-gray-500 mb-1">{label}</div>
                  <div className="text-xl font-bold" style={{ color }}>{value}</div>
                </div>
              ))}
            </div>
            {sla.by_priority?.length > 0 && (
              <>
                <div className="text-xs text-gray-500 uppercase tracking-wide font-medium">By Priority</div>
                <ResponsiveContainer width="100%" height={140}>
                  <BarChart data={sla.by_priority} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="priority" tick={{ fill: '#4b5563', fontSize: 11 }} tickFormatter={v => `P${v}`} />
                    <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }}
                      labelFormatter={v => `Priority ${v}`} />
                    <Bar dataKey="total"    fill="#6366f1" radius={[3,3,0,0]} name="Total" />
                    <Bar dataKey="resolved" fill="#22c55e" radius={[3,3,0,0]} name="Resolved" />
                  </BarChart>
                </ResponsiveContainer>
              </>
            )}
          </div>
        )}

        {/* Traffic Study Stats */}
        {studyStats && (
          <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
            <h2 className="text-sm font-semibold text-gray-700">Traffic Studies Overview</h2>
            <div className="flex items-center gap-2">
              <div className="text-3xl font-bold text-brand-400">{studyStats.total}</div>
              <div className="text-xs text-gray-500">total studies</div>
            </div>
            <div>
              <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-2">By Study Type</div>
              <ResponsiveContainer width="100%" height={150}>
                <BarChart
                  data={Object.entries(studyStats.by_type || {}).map(([k,v]) => ({ type: k.replace('_',' ').toUpperCase(), count: v }))}
                  margin={{ top: 0, right: 0, left: -20, bottom: 30 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="type" tick={{ fill: '#4b5563', fontSize: 9 }} angle={-20} textAnchor="end" interval={0} />
                  <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
                  <Bar dataKey="count" radius={[3,3,0,0]} name="Studies">
                    {Object.keys(studyStats.by_type || {}).map((k, i) => (
                      <Cell key={k} fill={['#6366f1','#eab308','#22c55e','#8b5cf6','#f97316'][i % 5]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(studyStats.by_status || {}).filter(([,v]) => v > 0).map(([k,v]) => (
                <div key={k} className="flex justify-between text-xs bg-gray-100 rounded px-2 py-1">
                  <span className="text-gray-600 capitalize">{k.replace('_',' ')}</span>
                  <span className="text-gray-900 font-semibold">{v}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
