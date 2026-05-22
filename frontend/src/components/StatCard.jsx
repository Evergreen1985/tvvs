export default function StatCard({ label, value, sub, color = 'blue', trend }) {
  const colors = {
    blue:   'from-blue-50 border-blue-200 text-blue-600',
    green:  'from-green-50 border-green-200 text-green-600',
    yellow: 'from-yellow-50 border-yellow-200 text-yellow-600',
    red:    'from-red-50 border-red-200 text-red-600',
    purple: 'from-purple-50 border-purple-200 text-purple-600',
    gray:   'from-gray-50 border-gray-200 text-gray-600',
  }
  return (
    <div className={`bg-gradient-to-br ${colors[color]} border rounded-xl p-4`}>
      <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-2">{label}</div>
      <div className={`text-3xl font-bold ${colors[color].split(' ')[2]}`}>{value}</div>
      {sub && <div className="text-xs text-gray-500 mt-1">{sub}</div>}
      {trend !== undefined && (
        <div className={`text-xs mt-1 ${trend >= 0 ? 'text-green-400' : 'text-red-400'}`}>
          {trend >= 0 ? '↑' : '↓'} {Math.abs(trend)}%
        </div>
      )}
    </div>
  )
}
