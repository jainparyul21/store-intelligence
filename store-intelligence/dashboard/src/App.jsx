import { useState } from 'react'
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, FunnelChart, Funnel, LabelList,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import { useApi } from './hooks/useApi'
import StatCard from './components/StatCard'

const PINK = '#ec4899'
const PURPLE = '#a855f7'
const CYAN = '#06b6d4'
const GREEN = '#22c55e'
const ORANGE = '#f97316'
const RED = '#ef4444'

const DEPT_COLORS = {
  makeup: PINK, skin: PURPLE, 'bath-and-body': CYAN,
  hair: GREEN, 'personal-care': ORANGE, fragrance: '#f59e0b'
}

function Spinner() {
  return (
    <div className="flex items-center justify-center h-32">
      <div className="w-8 h-8 border-2 border-pink-500 border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

function SectionTitle({ children }) {
  return (
    <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-widest mb-3 mt-6">
      {children}
    </h2>
  )
}

// ── Overview Tab ──────────────────────────────────────────────────────────────
function Overview({ metrics, hourly }) {
  if (!metrics) return <Spinner />
  const { footfall, dwell, sales, conversion, top_departments, hourly_transactions } = metrics

  const deptData = Object.entries(top_departments || {}).map(([name, gmv]) => ({
    name: name.replace('-', ' '),
    gmv,
    fill: DEPT_COLORS[name] || '#6366f1',
  }))

  const hourlyData = (hourly?.hourly || []).map(h => ({
    ...h,
    name: h.hour_label,
  }))

  return (
    <div>
      {/* KPI Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard icon="👥" label="Total Footfall" value={footfall?.total_entries || 0} sub="Unique entries today" color="text-pink-400" />
        <StatCard icon="🛍️" label="Conversions" value={`${conversion?.rate_percent ?? 0}%`} sub={conversion?.label} color="text-green-400" />
        <StatCard icon="⏱️" label="Avg Dwell" value={`${dwell?.avg_dwell_minutes ?? 0}m`} sub="Per visitor" color="text-cyan-400" />
        <StatCard icon="💰" label="Total GMV" value={`₹${(sales?.total_gmv_inr || 0).toLocaleString()}`} sub={`${sales?.total_transactions || 0} transactions`} color="text-purple-400" />
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
        <StatCard icon="🧾" label="Avg Basket" value={`₹${sales?.avg_basket_value_inr ?? 0}`} color="text-orange-400" />
        <StatCard icon="📦" label="Items Sold" value={sales?.total_items_sold ?? 0} color="text-yellow-400" />
        <StatCard icon="🏷️" label="In Store Now" value={footfall?.currently_in_store ?? 0} color="text-blue-400" />
        <StatCard icon="👔" label="Staff on Floor" value={footfall?.staff_on_floor ?? 0} color="text-gray-400" />
      </div>

      {/* Hourly footfall + sales */}
      <SectionTitle>Hourly Footfall & Transactions</SectionTitle>
      <div className="card">
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={hourlyData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
            <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <YAxis yAxisId="left" tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <YAxis yAxisId="right" orientation="right" tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', borderRadius: 8 }} />
            <Line yAxisId="left" type="monotone" dataKey="footfall" stroke={PINK} strokeWidth={2} dot={false} name="Footfall" />
            <Line yAxisId="right" type="monotone" dataKey="transactions" stroke={GREEN} strokeWidth={2} dot={false} name="Transactions" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Dept GMV */}
      <SectionTitle>Revenue by Department</SectionTitle>
      <div className="card">
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={deptData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
            <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', borderRadius: 8 }} formatter={v => [`₹${v}`, 'GMV']} />
            <Bar dataKey="gmv" radius={[6, 6, 0, 0]}>
              {deptData.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

// ── Funnel Tab ─────────────────────────────────────────────────────────────────
function FunnelView({ data }) {
  if (!data) return <Spinner />
  const { funnel, department_funnel, overall_conversion_rate, insight } = data

  const STAGE_COLORS = [PINK, PURPLE, CYAN, GREEN]

  return (
    <div>
      <div className="card mb-4">
        <div className="text-lg font-semibold text-white mb-1">Customer Journey</div>
        <div className="text-sm text-gray-400 mb-4">{insight}</div>
        <div className="flex flex-col gap-2">
          {(funnel || []).map((stage, i) => (
            <div key={i} className="flex items-center gap-3">
              <div className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold"
                style={{ background: STAGE_COLORS[i], color: '#fff' }}>
                {stage.stage}
              </div>
              <div className="flex-1">
                <div className="flex justify-between text-sm">
                  <span className="text-white">{stage.name}</span>
                  <span className="text-gray-300 font-semibold">{stage.count.toLocaleString()}</span>
                </div>
                <div className="h-2 bg-gray-800 rounded-full mt-1 overflow-hidden">
                  <div className="h-full rounded-full transition-all duration-700"
                    style={{ width: `${stage.conversion_from_start}%`, background: STAGE_COLORS[i] }} />
                </div>
                <div className="flex justify-between text-xs text-gray-500 mt-0.5">
                  <span>{stage.conversion_from_start}% of total</span>
                  {stage.drop_off_from_prev > 0 && (
                    <span className="text-red-400">-{stage.drop_off_from_prev}% drop</span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="mt-4 pt-3 border-t border-gray-800 text-sm">
          <span className="text-gray-400">Overall conversion: </span>
          <span className="text-green-400 font-bold text-lg">{overall_conversion_rate}%</span>
        </div>
      </div>

      <SectionTitle>Department Conversion</SectionTitle>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {(department_funnel || []).map((d, i) => (
          <div key={i} className="card flex items-center gap-4">
            <div className="w-3 h-12 rounded-full" style={{ background: DEPT_COLORS[d.dep_name] || PINK }} />
            <div className="flex-1">
              <div className="text-white font-medium capitalize">{d.dep_name?.replace('-', ' ')}</div>
              <div className="text-xs text-gray-400">{d.transactions} txns · {d.items_sold} items</div>
            </div>
            <div className="text-right">
              <div className="text-white font-bold">₹{d.gmv?.toLocaleString()}</div>
              <div className="text-xs text-gray-500">{d.unique_customers} buyers</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Anomalies Tab ─────────────────────────────────────────────────────────────
function AnomaliesView({ data }) {
  if (!data) return <Spinner />
  const { anomalies, total, high, medium, low } = data

  return (
    <div>
      <div className="grid grid-cols-3 gap-4 mb-4">
        <StatCard icon="🔴" label="High" value={high} color="text-red-400" />
        <StatCard icon="🟡" label="Medium" value={medium} color="text-yellow-400" />
        <StatCard icon="🔵" label="Low" value={low} color="text-blue-400" />
      </div>
      {total === 0 && (
        <div className="card text-center text-gray-500 py-8">No anomalies detected ✅</div>
      )}
      <div className="flex flex-col gap-3">
        {(anomalies || []).map((a, i) => (
          <div key={i} className="card flex items-start gap-3">
            <div className="mt-0.5">
              {a.severity === 'high' && <span className="badge-high">{a.severity}</span>}
              {a.severity === 'medium' && <span className="badge-medium">{a.severity}</span>}
              {a.severity === 'low' && <span className="badge-low">{a.severity}</span>}
            </div>
            <div className="flex-1">
              <div className="text-white text-sm font-medium">{a.message}</div>
              <div className="text-xs text-gray-500 mt-1">
                {a.type} · {a.timestamp}
                {a.anomaly_score !== undefined && ` · score: ${a.anomaly_score}`}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Events Tab ────────────────────────────────────────────────────────────────
function EventsView({ data }) {
  if (!data) return <Spinner />
  const { events, total } = data
  const TYPE_COLOR = {
    entry: 'text-green-400', exit: 'text-red-400',
    dwell_start: 'text-cyan-400', zone_transition: 'text-purple-400',
    anomaly: 'text-yellow-400',
  }
  return (
    <div>
      <div className="text-xs text-gray-500 mb-3">{total} total events</div>
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-500 border-b border-gray-800">
              <th className="pb-2 pr-4">Time</th>
              <th className="pb-2 pr-4">Type</th>
              <th className="pb-2 pr-4">Person</th>
              <th className="pb-2 pr-4">Zone</th>
              <th className="pb-2">Camera</th>
            </tr>
          </thead>
          <tbody>
            {(events || []).map((e, i) => (
              <tr key={i} className="border-b border-gray-900 hover:bg-gray-800/50">
                <td className="py-2 pr-4 text-gray-400 text-xs">{e.timestamp?.slice(11, 19)}</td>
                <td className={`py-2 pr-4 font-medium ${TYPE_COLOR[e.event_type] || 'text-white'}`}>{e.event_type}</td>
                <td className="py-2 pr-4 text-gray-300 font-mono text-xs">{e.person_id?.slice(0, 10)}</td>
                <td className="py-2 pr-4 text-gray-400 text-xs">{e.zone_name || '—'}</td>
                <td className="py-2 text-gray-500 text-xs">{e.camera_id}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {(!events || events.length === 0) && (
          <div className="text-center text-gray-600 py-8">No events yet — run the pipeline</div>
        )}
      </div>
    </div>
  )
}

// ── Root App ──────────────────────────────────────────────────────────────────
const TABS = ['Overview', 'Funnel', 'Anomalies', 'Events']

export default function App() {
  const [tab, setTab] = useState('Overview')

  const { data: metrics, loading: m1 } = useApi('/metrics', 15000)
  const { data: hourly } = useApi('/metrics/hourly', 30000)
  const { data: funnel } = useApi('/funnel', 30000)
  const { data: anomalies } = useApi('/anomalies', 20000)
  const { data: events } = useApi('/events?limit=50', 10000)

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      {/* Header */}
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-pink-500 to-purple-600 flex items-center justify-center text-sm font-bold">P</div>
            <div>
              <div className="text-sm font-bold text-white">Store Intelligence</div>
              <div className="text-xs text-gray-500">Brigade Road, Bangalore · 10 Apr 2026</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
            <span className="text-xs text-gray-400">Live</span>
          </div>
        </div>
        <div className="max-w-6xl mx-auto px-4 flex gap-1 pb-0">
          {TABS.map(t => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-colors ${
                tab === t
                  ? 'bg-gray-950 text-pink-400 border-t border-l border-r border-gray-800'
                  : 'text-gray-500 hover:text-gray-300'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </header>

      {/* Content */}
      <main className="max-w-6xl mx-auto px-4 py-6">
        {tab === 'Overview' && <Overview metrics={metrics} hourly={hourly} />}
        {tab === 'Funnel' && <FunnelView data={funnel} />}
        {tab === 'Anomalies' && <AnomaliesView data={anomalies} />}
        {tab === 'Events' && <EventsView data={events} />}
      </main>

      {/* Footer */}
      <footer className="text-center text-xs text-gray-700 py-4 border-t border-gray-900">
        Store Intelligence System · Purplle Tech Challenge 2026 · Paryul Jain
      </footer>
    </div>
  )
}
