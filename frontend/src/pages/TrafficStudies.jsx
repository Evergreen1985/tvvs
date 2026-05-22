import { useEffect, useState } from 'react'
import { api } from '../api'

// ── Service descriptions (matching accuratetrafficdata.com) ──────────────────
const SERVICES = {
  tmc: {
    label: 'Turning Movement Counts',
    icon: '⟳',
    color: 'brand',
    headline: 'Vehicle counts by classification at intersections across specified time intervals',
    description: `Turning Movement Counts (TMC) capture the volume and classification of vehicles at intersections, recording every movement — left turn, through movement, right turn and U-turn — by approach direction (N/S/E/W). Vehicles are classified into Cars, Light Goods Vehicles (LGVs), Heavy Goods Vehicles / Trucks (HGVs), Buses, Motorcycles and Cyclists. Data is collected in 15-minute intervals across AM peak (07:00–09:00) and PM peak (16:00–18:00) periods, or as full-day surveys where required. Results are used for intersection capacity analysis, signal optimisation, traffic impact assessments and transport modelling input.`,
    fields: ['Vehicle classification (Car, LGV, HGV, Bus, Motorcycle, Cyclist)', 'Movement direction (L / T / R / U-turn) per approach', '15-minute interval counts', 'Peak hour factors and total daily volumes', 'Directional split analysis'],
  },
  queue: {
    label: 'Queue Length Studies',
    icon: '⇥',
    color: 'yellow',
    headline: 'Maximum queue length per cycle per approach and average lengths by time interval',
    description: `Queue Length Studies measure the formation and dissipation of vehicle queues at signalised intersections, roundabouts and give-way junctions. For each approach and each signal cycle, surveyors record the maximum queue length (in metres and vehicle counts) and the average queue length over consecutive 15-minute intervals. Data is collected across AM and PM peak periods and, where congestion is severe, inter-peak and weekend periods. Outputs inform signal timing adjustments, road widening feasibility studies, traffic management schemes and level-of-service assessments under current and future growth scenarios.`,
    fields: ['Maximum queue length per cycle per approach (metres)', 'Average queue length per 15-minute interval', 'Maximum and average vehicle queue counts', 'Number of signal cycles observed', 'Approach-by-approach breakdown'],
  },
  pedestrian: {
    label: 'Pedestrian & Cyclist Counts',
    icon: '⚇',
    color: 'green',
    headline: 'Pedestrian counts by crossing point and direction, with optional user classification',
    description: `Pedestrian and Cyclist Count surveys capture active transportation demand at crossings, junctions, footpaths, shared paths and desire lines. Each crossing point and direction is counted separately in 15-minute intervals throughout the survey period (typically 07:00–19:00 or full 24-hour for high-activity sites). Users are classified as Adults, Children, Wheelchair Users or Cyclists. Optional extended classification covers e-scooter riders, cargo bike users and mobility-aid users. Data supports pedestrian priority schemes, school travel plans, active travel infrastructure design, accessibility audits and VISSIM/VISSIM pedestrian micro-simulation models.`,
    fields: ['Pedestrian counts by crossing point and direction', 'Cyclist movements (directional)', 'Optional user classification (adult, child, wheelchair, cyclist)', '15-minute interval data with peak-hour summaries', 'Desire-line and crossing compliance observations'],
  },
  anpr_od: {
    label: 'ANPR / Number Plate Surveys',
    icon: '⬡',
    color: 'purple',
    headline: 'Registration plate extraction from video for origin–destination analysis and journey time measurement',
    description: `Automatic Number Plate Recognition (ANPR) surveys deploy cameras at multiple cordon points or screenlines to capture every vehicle registration plate with a precise timestamp. Plates are matched between sites to produce origin–destination (OD) matrices showing where vehicles travel between, and journey times between pairs of points. Vehicle classification is extracted from the video footage at the same time. Results are used for strategic transport model calibration, trip generation validation, junction impact assessments, travel time reliability reporting and route-choice modelling. All data is processed in compliance with GDPR / privacy legislation — plates are pseudonymised after matching and raw plates are not retained beyond the project period.`,
    fields: ['Plate capture with timestamp per site per lane', 'Origin–destination matrix (matched pairs)', 'Journey time (average, minimum, maximum) between site pairs', 'Vehicle classification per capture', 'Match rate and capture efficiency reporting'],
  },
  parking: {
    label: 'Parking Studies',
    icon: '⊡',
    color: 'orange',
    headline: 'Space-by-space parking inventory with occupancy rates, duration analysis and compliance tracking',
    description: `Parking Studies provide a comprehensive picture of how parking supply is used across a defined area over a multi-day survey period (typically 3–5 days). Surveyors record every parking space at regular intervals (every 30 or 60 minutes), noting whether it is occupied, the vehicle registration, a vehicle description and the estimated duration of stay. Spaces are categorised by type (standard, disabled, loading bay, motorcycle, permit, time-limited). Analysis covers peak and off-peak occupancy rates by zone and space type, average and maximum stay durations, turnover, compliance with time restrictions and consistency of vehicle identification across observation rounds. Outputs support parking policy development, development impact assessments, town centre vitality studies and enforcement prioritisation.`,
    fields: ['Space-by-space parking inventory (every 30 or 60 minutes)', 'Vehicle description and registration for consistent identification', 'Occupancy rates by zone, space type and time of day', 'Duration analysis and turnover rates', 'Compliance with time restrictions and permit conditions'],
  },
}

const COLOR_CLASSES = {
  brand:  { bg: 'bg-brand-600/20',  border: 'border-brand-700',  text: 'text-brand-400',  badge: 'bg-brand-600' },
  yellow: { bg: 'bg-yellow-600/10', border: 'border-yellow-700', text: 'text-yellow-400', badge: 'bg-yellow-600' },
  green:  { bg: 'bg-green-600/10',  border: 'border-green-700',  text: 'text-green-400',  badge: 'bg-green-600' },
  purple: { bg: 'bg-purple-600/10', border: 'border-purple-700', text: 'text-purple-400', badge: 'bg-purple-600' },
  orange: { bg: 'bg-orange-600/10', border: 'border-orange-700', text: 'text-orange-400', badge: 'bg-orange-600' },
}

const STATUS_BADGE = {
  complete:    'bg-green-800/50 text-green-300',
  in_progress: 'bg-yellow-100 text-yellow-700',
  planned:     'bg-gray-200 text-gray-600',
  archived:    'bg-gray-100 text-gray-500',
}

export default function TrafficStudies() {
  const [activeTab, setActiveTab]     = useState('tmc')
  const [studies, setStudies]         = useState([])
  const [selected, setSelected]       = useState(null)
  const [summary, setSummary]         = useState(null)
  const [loading, setLoading]         = useState(false)
  const [summaryLoading, setSummaryLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    setSelected(null)
    setSummary(null)
    api.getStudies(activeTab).then(setStudies).finally(() => setLoading(false))
  }, [activeTab])

  const openStudy = async (s) => {
    if (selected?.id === s.id) { setSelected(null); setSummary(null); return }
    setSelected(s)
    setSummary(null)
    setSummaryLoading(true)
    try {
      const sum = await api.studySummary(s.id, activeTab)
      setSummary(sum)
    } catch (e) { setSummary({ error: e.message }) }
    finally { setSummaryLoading(false) }
  }

  const svc = SERVICES[activeTab]
  const col = COLOR_CLASSES[svc.color]

  return (
    <div className="p-6 space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Traffic Studies</h1>
        <p className="text-gray-600 text-sm mt-1">
          Field survey services — data collection, analysis and reporting for transport planning
        </p>
      </div>

      {/* Service tabs */}
      <div className="flex gap-1 bg-white border border-gray-200 rounded-xl p-1">
        {Object.entries(SERVICES).map(([key, svc]) => {
          const c = COLOR_CLASSES[svc.color]
          return (
            <button key={key} onClick={() => setActiveTab(key)}
              className={`flex-1 flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg text-xs font-semibold transition-colors ${
                activeTab === key
                  ? `${c.bg} ${c.text} border ${c.border}`
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
              }`}>
              <span>{svc.icon}</span>
              <span className="hidden lg:inline">{svc.label}</span>
              <span className="lg:hidden">{key.toUpperCase()}</span>
            </button>
          )
        })}
      </div>

      {/* Service description card */}
      <div className={`rounded-xl border ${col.border} ${col.bg} p-5 space-y-3`}>
        <div className="flex items-start gap-3">
          <span className={`text-2xl ${col.text}`}>{svc.icon}</span>
          <div className="flex-1">
            <div className={`text-xs font-bold uppercase tracking-widest ${col.text} mb-1`}>{svc.label}</div>
            <div className="text-sm font-semibold text-gray-900 leading-snug">{svc.headline}</div>
          </div>
        </div>
        <p className="text-xs text-gray-700 leading-relaxed">{svc.description}</p>
        <div>
          <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">Data Captured</div>
          <ul className="space-y-1">
            {svc.fields.map((f, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-gray-700">
                <span className={`${col.text} mt-0.5 shrink-0`}>▸</span>{f}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="flex gap-5">
        {/* Studies table */}
        <div className={`flex-1 bg-white border border-gray-200 rounded-xl overflow-hidden ${selected ? 'max-w-[55%]' : ''}`}>
          <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
            <div className="text-sm font-semibold text-gray-900">{studies.length} Survey{studies.length !== 1 ? 's' : ''}</div>
            <button onClick={() => exportStudiesCSV(studies, activeTab)}
              className="text-xs text-gray-500 hover:text-green-400 transition-colors">
              ↓ Export CSV
            </button>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                <th className="text-left px-4 py-3">Ref</th>
                <th className="text-left px-4 py-3">Site</th>
                <th className="text-left px-4 py-3">City</th>
                <th className="text-left px-4 py-3">Date</th>
                <th className="text-left px-4 py-3">Records</th>
                <th className="text-left px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6} className="text-center py-10 text-gray-600">Loading…</td></tr>
              ) : studies.length === 0 ? (
                <tr><td colSpan={6} className="text-center py-10 text-gray-600">No studies found</td></tr>
              ) : studies.map(s => (
                <tr key={s.id} onClick={() => openStudy(s)}
                  className={`border-b border-gray-200/50 hover:bg-gray-200/50 cursor-pointer transition-colors ${selected?.id === s.id ? 'bg-gray-100' : ''}`}>
                  <td className="px-4 py-3 font-mono text-xs text-gray-500">{s.study_ref}</td>
                  <td className="px-4 py-3 text-xs text-gray-900 max-w-[200px] truncate" title={s.site_name}>{s.site_name}</td>
                  <td className="px-4 py-3 text-xs text-gray-600">{s.city}</td>
                  <td className="px-4 py-3 text-xs text-gray-600">{s.survey_date}</td>
                  <td className="px-4 py-3 text-xs text-gray-700 font-mono">{s.record_count.toLocaleString()}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded font-medium capitalize ${STATUS_BADGE[s.status] ?? 'bg-gray-200 text-gray-600'}`}>
                      {s.status?.replace('_', ' ')}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Detail panel */}
        {selected && (
          <div className="w-80 shrink-0 bg-white border border-gray-200 rounded-xl overflow-y-auto max-h-[70vh]">
            <div className="p-4 border-b border-gray-200">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-mono text-xs text-gray-500">{selected.study_ref}</div>
                  <div className="text-sm font-bold text-gray-900 mt-1 leading-snug">{selected.site_name}</div>
                  <div className="text-xs text-gray-600 mt-0.5">{selected.city} · {selected.country_code}</div>
                </div>
                <button onClick={() => { setSelected(null); setSummary(null) }}
                  className="text-gray-600 hover:text-gray-900 text-lg shrink-0">×</button>
              </div>
              <div className="flex gap-2 mt-3 text-xs text-gray-500">
                <span>{selected.survey_date}{selected.survey_end ? ` → ${selected.survey_end}` : ''}</span>
              </div>
              {selected.client && (
                <div className="mt-1 text-xs text-gray-500">Client: <span className="text-gray-700">{selected.client}</span></div>
              )}
              {selected.notes && (
                <div className="mt-2 text-xs text-gray-500 leading-relaxed">{selected.notes}</div>
              )}
            </div>

            <div className="p-4 space-y-4">
              {summaryLoading ? (
                <div className="text-center py-6 text-xs text-gray-600">Loading summary…</div>
              ) : summary?.error ? (
                <div className="text-xs text-red-400">{summary.error}</div>
              ) : summary ? (
                <SummaryPanel type={activeTab} summary={summary} col={col} />
              ) : null}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function SummaryPanel({ type, summary, col }) {
  if (type === 'tmc') return (
    <div className="space-y-4">
      <StatRow label="Total Vehicles" value={summary.grand_total?.toLocaleString()} col={col} />
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">By Vehicle Class</div>
        {Object.entries(summary.by_vehicle_class ?? {}).sort((a,b)=>b[1]-a[1]).map(([cls,cnt]) => (
          <MiniBar key={cls} label={cls} value={cnt} max={Math.max(...Object.values(summary.by_vehicle_class))} col={col} />
        ))}
      </div>
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">By Approach</div>
        {Object.entries(summary.by_approach ?? {}).map(([ap,cnt]) => (
          <MiniBar key={ap} label={`${ap} Approach`} value={cnt} max={Math.max(...Object.values(summary.by_approach))} col={col} />
        ))}
      </div>
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">By Movement</div>
        {Object.entries(summary.by_movement ?? {}).map(([mv,cnt]) => {
          const labels = {L:'Left Turn',T:'Through',R:'Right Turn',U:'U-Turn'}
          return <MiniBar key={mv} label={labels[mv]??mv} value={cnt} max={Math.max(...Object.values(summary.by_movement))} col={col} />
        })}
      </div>
    </div>
  )

  if (type === 'queue') return (
    <div className="space-y-4">
      <StatRow label="Intervals Surveyed" value={summary.total_intervals} col={col} />
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">Queue by Approach</div>
        {Object.entries(summary.by_approach ?? {}).map(([ap, d]) => (
          <div key={ap} className="mb-2">
            <div className="flex justify-between text-xs mb-0.5">
              <span className="text-gray-600">{ap}</span>
              <span className="text-gray-700">{d.max_queue_m}m max · {d.max_vehicles} veh</span>
            </div>
            <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
              <div className={`h-full ${col.badge} rounded-full`} style={{width: `${Math.min(100, d.max_queue_m / 2.5)}%`}} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )

  if (type === 'pedestrian') return (
    <div className="space-y-3">
      <StatRow label="Total Pedestrians" value={summary.total_pedestrians?.toLocaleString()} col={col} />
      <StatRow label="Total Cyclists"    value={summary.total_cyclists?.toLocaleString()} col={col} />
      <StatRow label="Total Active Users" value={summary.total_active_users?.toLocaleString()} col={col} />
      {summary.peak_interval && (
        <div className="bg-gray-100 rounded-lg p-3">
          <div className="text-xs text-gray-500 mb-1">Peak 15-min Interval</div>
          <div className="text-xs text-gray-900 font-mono">{summary.peak_interval?.slice(11,16)}</div>
          <div className="text-xs text-gray-700">{summary.peak_count} users</div>
        </div>
      )}
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">By Crossing</div>
        {Object.entries(summary.by_crossing ?? {}).map(([cp, d]) => (
          <div key={cp} className="flex justify-between text-xs py-1 border-b border-gray-200/50">
            <span className="text-gray-600 truncate max-w-[55%]">{cp}</span>
            <span className="text-gray-700">{(d.pedestrians+d.cyclists).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </div>
  )

  if (type === 'anpr_od') return (
    <div className="space-y-3">
      <StatRow label="Total Captures"  value={summary.total_captures?.toLocaleString()} col={col} />
      <StatRow label="Matched Pairs"   value={summary.total_matched?.toLocaleString()} col={col} />
      <StatRow label="Match Rate"      value={`${summary.match_rate_pct}%`} col={col} />
      {summary.journey_time?.avg_minutes && (
        <StatRow label="Avg Journey Time" value={`${summary.journey_time.avg_minutes} min`} col={col} />
      )}
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">Top OD Pairs</div>
        {Object.entries(summary.od_matrix ?? {}).slice(0,5).map(([pair, cnt]) => (
          <div key={pair} className="text-xs py-1 border-b border-gray-200/50">
            <div className="text-gray-700 leading-snug">{pair}</div>
            <div className={`${col.text} font-mono`}>{cnt} matches</div>
          </div>
        ))}
      </div>
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">By Vehicle Class</div>
        {Object.entries(summary.by_vehicle_class ?? {}).sort((a,b)=>b[1]-a[1]).map(([cls,cnt]) => (
          <MiniBar key={cls} label={cls} value={cnt} max={Math.max(...Object.values(summary.by_vehicle_class))} col={col} />
        ))}
      </div>
    </div>
  )

  if (type === 'parking') return (
    <div className="space-y-3">
      <StatRow label="Total Spaces"     value={summary.total_spaces} col={col} />
      <StatRow label="Avg Occupancy"    value={`${summary.avg_occupancy_rate_pct}%`} col={col} />
      <StatRow label="Compliance Rate"  value={`${summary.compliance_rate_pct}%`} col={col} />
      <StatRow label="Non-Compliant"    value={summary.non_compliant_count} col={col} />
      {summary.avg_duration_minutes && (
        <StatRow label="Avg Stay Duration" value={`${summary.avg_duration_minutes} min`} col={col} />
      )}
      <div>
        <div className="text-xs text-gray-500 font-medium uppercase tracking-wide mb-2">Occupancy by Zone</div>
        {Object.entries(summary.by_zone ?? {}).map(([zone, d]) => (
          <div key={zone} className="mb-2">
            <div className="flex justify-between text-xs mb-0.5">
              <span className="text-gray-600 truncate max-w-[60%]">{zone}</span>
              <span className="text-gray-700">{d.occupancy_pct}%</span>
            </div>
            <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
              <div className={`h-full ${col.badge} rounded-full`} style={{width:`${d.occupancy_pct}%`}} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )

  return null
}

function StatRow({ label, value, col }) {
  return (
    <div className="flex justify-between items-center">
      <span className="text-xs text-gray-500">{label}</span>
      <span className={`text-sm font-bold ${col.text}`}>{value ?? '—'}</span>
    </div>
  )
}

function MiniBar({ label, value, max, col }) {
  const pct = max > 0 ? (value / max) * 100 : 0
  return (
    <div className="flex items-center gap-2 mb-1.5">
      <div className="text-xs text-gray-600 w-24 capitalize shrink-0">{label}</div>
      <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full ${col.badge} rounded-full`} style={{width:`${pct}%`}} />
      </div>
      <div className="text-xs text-gray-700 w-14 text-right font-mono">{value?.toLocaleString()}</div>
    </div>
  )
}

function exportStudiesCSV(studies, type) {
  const cols = ['study_ref','site_name','city','country_code','survey_date','client','status','record_count']
  const esc  = v => `"${String(v ?? '').replace(/"/g,'""')}"`
  const rows = [cols.join(','), ...studies.map(s => cols.map(c => esc(s[c])).join(','))]
  const blob = new Blob([rows.join('\n')], {type:'text/csv'})
  const url  = URL.createObjectURL(blob)
  const a    = document.createElement('a')
  a.href = url; a.download = `tvvs-${type}-studies-${new Date().toISOString().slice(0,10)}.csv`
  a.click(); URL.revokeObjectURL(url)
}
