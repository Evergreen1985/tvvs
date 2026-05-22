import { useEffect, useState } from 'react'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'
import { api } from '../api'
import StatCard from '../components/StatCard'
import Badge from '../components/Badge'

const PIE_COLORS = ['#22c55e', '#eab308', '#3b82f6', '#ef4444', '#10b981', '#f43f5e', '#6b7280']

export default function Dashboard({ onNav }) {
  const [summary, setSummary] = useState(null)
  const [leadStats, setLeadStats] = useState(null)
  const [queueStats, setQueueStats] = useState(null)
  const [confDist, setConfDist] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([api.summary(), api.leadStats(), api.queueStats(), api.confidenceDist()])
      .then(([s, l, q, c]) => { setSummary(s); setLeadStats(l); setQueueStats(q); setConfDist(c) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingScreen />

  const statusData = [
    { name: 'Auto Approved', value: summary.auto_approved },
    { name: 'Soft Flagged',  value: summary.soft_flagged },
    { name: 'Human Queue',   value: summary.human_queue },
    { name: 'Hard Blocked',  value: summary.hard_blocked },
    { name: 'Rev. Approved', value: summary.reviewed_approved },
    { name: 'Rev. Rejected', value: summary.reviewed_rejected },
  ].filter(d => d.value > 0)

  const countryData = Object.entries(summary.cases_by_country || {}).map(([k, v]) => ({ country: k, cases: v }))

  const confData = Object.entries(confDist || {}).map(([k, v]) => ({ range: k, count: v }))

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600 text-sm mt-1">Traffic Vehicle Validation System — Live Overview</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Cases" value={summary.total_cases} color="blue" sub="All validation cases" />
        <StatCard label="Auto Approved" value={summary.auto_approved} color="green"
          sub={`${summary.auto_approve_rate?.toFixed(1)}% approval rate`} />
        <StatCard label="Hard Blocked" value={summary.hard_blocked} color="red" sub="Critical alerts" />
        <StatCard label="Human Queue" value={summary.human_queue + summary.soft_flagged}
          color="yellow" sub={`${queueStats?.overdue ?? 0} overdue SLA`} />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Avg Confidence" value={`${((summary.avg_confidence ?? 0) * 100).toFixed(1)}%`} color="purple" />
        <StatCard label="Avg Processing" value={`${summary.avg_processing_time_ms?.toFixed(0)}ms`} color="gray" />
        <StatCard label="Hot Leads" value={leadStats?.hot ?? 0} color="red" sub={`${leadStats?.total ?? 0} total leads`} />
        <StatCard label="Review Queue" value={queueStats?.pending ?? 0} color="blue"
          sub={`${queueStats?.critical_priority ?? 0} critical priority`} />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Case Status Donut */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Case Status Distribution</h2>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={statusData} cx="50%" cy="50%" innerRadius={55} outerRadius={85}
                dataKey="value" nameKey="name" paddingAngle={2}>
                {statusData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-1 mt-2">
            {statusData.map((d, i) => (
              <div key={i} className="flex items-center gap-1.5 text-xs text-gray-600">
                <span className="w-2 h-2 rounded-full shrink-0" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                {d.name}: <span className="text-gray-900 font-medium">{d.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Cases by Country */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Cases by Country</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={countryData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="country" tick={{ fill: '#4b5563', fontSize: 11 }} />
              <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="cases" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Confidence Distribution */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Confidence Distribution</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={confData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="range" tick={{ fill: '#4b5563', fontSize: 11 }} />
              <YAxis tick={{ fill: '#4b5563', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Accuracy by Country */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Approval Rate by Country</h2>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
          {Object.entries(summary.accuracy_by_country || {}).map(([cc, pct]) => (
            <div key={cc} className="text-center">
              <div className="text-2xl font-bold text-gray-900">{pct}%</div>
              <div className="text-xs text-gray-500 mt-1">{cc}</div>
              <div className="mt-2 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div className="h-full bg-brand-500 rounded-full" style={{ width: `${pct}%` }} />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'View All Leads', page: 'leads', color: 'red', count: leadStats?.total },
          { label: 'Review Queue', page: 'review', color: 'yellow', count: queueStats?.pending },
          { label: 'Validation Cases', page: 'cases', color: 'blue', count: summary.total_cases },
          { label: 'Analytics', page: 'analytics', color: 'purple', count: null },
        ].map(({ label, page, color, count }) => (
          <button key={page} onClick={() => onNav(page)}
            className="bg-white border border-gray-200 hover:border-gray-300 rounded-xl p-4 text-left transition-colors group">
            <div className="text-xs text-gray-500 mb-1">{label}</div>
            {count != null && <div className="text-xl font-bold text-gray-900">{count}</div>}
            <div className="text-xs text-brand-500 group-hover:text-brand-400 mt-1">Open →</div>
          </button>
        ))}
      </div>
    </div>
  )
}

function LoadingScreen() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="text-gray-500 text-sm">Loading dashboard...</div>
    </div>
  )
}
