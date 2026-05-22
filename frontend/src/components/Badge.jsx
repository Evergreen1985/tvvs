const STATUS_STYLES = {
  auto_approved:     'bg-green-100 text-green-700 border-green-200',
  soft_flagged:      'bg-yellow-100 text-yellow-700 border-yellow-200',
  human_queue:       'bg-blue-100 text-blue-700 border-blue-200',
  hard_blocked:      'bg-red-100 text-red-700 border-red-200',
  reviewed_approved: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  reviewed_rejected: 'bg-rose-100 text-rose-700 border-rose-200',
  pending:           'bg-gray-100 text-gray-600 border-gray-300',
  processing:        'bg-indigo-100 text-indigo-700 border-indigo-200',
  hot:               'bg-red-100 text-red-700 border-red-200',
  warm:              'bg-orange-100 text-orange-700 border-orange-200',
  cold:              'bg-sky-100 text-sky-700 border-sky-200',
  new:               'bg-gray-100 text-gray-600 border-gray-300',
  contacted:         'bg-blue-100 text-blue-700 border-blue-200',
  qualified:         'bg-purple-100 text-purple-700 border-purple-200',
  closed:            'bg-green-100 text-green-700 border-green-200',
}

export default function Badge({ value }) {
  const cls = STATUS_STYLES[value] ?? 'bg-gray-100 text-gray-600 border-gray-300'
  const label = value?.replace(/_/g, ' ')
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {label}
    </span>
  )
}
