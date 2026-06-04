export default function StatCard({ icon, label, value, sub, color = 'text-pink-400', trend }) {
  return (
    <div className="card flex flex-col gap-2 min-h-[110px]">
      <div className="flex items-center gap-2">
        <span className={`text-xl ${color}`}>{icon}</span>
        <span className="stat-label">{label}</span>
      </div>
      <div className="stat-value">{value ?? '—'}</div>
      {sub && <div className="text-xs text-gray-500">{sub}</div>}
      {trend !== undefined && (
        <div className={`text-xs font-medium ${trend >= 0 ? 'text-green-400' : 'text-red-400'}`}>
          {trend >= 0 ? '▲' : '▼'} {Math.abs(trend)}%
        </div>
      )}
    </div>
  )
}
