import { useState, useEffect } from 'react'
import { listExperiments, getExperiment } from '../utils/api'
import { SectionTitle, Spinner, Badge } from '../components/ui/Components'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, RadarChart, Radar, PolarGrid,
  PolarAngleAxis, PolarRadiusAxis
} from 'recharts'

const ACCENT_COLORS = ['#22d3ee', '#34d399', '#fbbf24', '#fb7185', '#a78bfa', '#f97316']

export default function Compare() {
  const [experiments, setExperiments] = useState([])
  const [selected, setSelected] = useState([])
  const [details, setDetails] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    listExperiments().then((exps) => {
      setExperiments(exps.filter((e) => e.status === 'completed'))
    })
  }, [])

  const toggleSelect = (id) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id].slice(0, 6)
    )
  }

  const loadComparison = async () => {
    if (selected.length < 2) return
    setLoading(true)
    const results = await Promise.all(selected.map((id) => getExperiment(id)))
    setDetails(results)
    setLoading(false)
  }

  // Accuracy comparison data
  const barData = details
    .filter((d) => d.final_result)
    .map((d, i) => ({
      name: d.experiment.name.slice(0, 15),
      Accuracy: +((d.final_result.accuracy || 0) * 100).toFixed(2),
      'F1 Macro': +((d.final_result.f1_macro || 0) * 100).toFixed(2),
      'F1 Weighted': +((d.final_result.f1_weighted || 0) * 100).toFixed(2),
      color: ACCENT_COLORS[i % ACCENT_COLORS.length],
      privacy: d.experiment.privacy_enabled,
      split: d.experiment.data_split,
    }))

  // Radar data
  const CLASS_NAMES = ['BACKGROUND', 'OBJECTIVE', 'METHODS', 'RESULTS', 'CONCLUSIONS']
  const radarData = CLASS_NAMES.map((cls) => {
    const row = { class: cls.slice(0, 4) }
    details.forEach((d, i) => {
      const pm = d.final_result?.per_class_metrics?.[cls]
      row[`Exp${i + 1}`] = pm ? +((pm['f1-score'] || 0) * 100).toFixed(1) : 0
    })
    return row
  })

  return (
    <div className="animate-fade-in space-y-8">
      <div>
        <div className="text-[11px] font-mono text-cyan-400 uppercase tracking-widest mb-2">Analysis</div>
        <h1 className="font-display text-3xl text-[var(--text-primary)]">Compare Experiments</h1>
        <p className="text-[13px] text-[var(--text-muted)] mt-2">
          Select up to 6 completed experiments to compare side-by-side.
        </p>
      </div>

      {/* Select experiments */}
      <div className="card p-5 space-y-4">
        <div className="text-[12px] text-[var(--text-muted)] uppercase tracking-wide">Select Experiments</div>
        {experiments.length === 0 ? (
          <div className="text-[13px] text-[var(--text-muted)]">No completed experiments yet.</div>
        ) : (
          <div className="space-y-2">
            {experiments.map((exp, i) => (
              <label
                key={exp.id}
                className={`flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-all ${
                  selected.includes(exp.id)
                    ? 'bg-cyan-500/10 border border-cyan-500/30'
                    : 'border border-[var(--border)] hover:bg-white/5'
                }`}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(exp.id)}
                  onChange={() => toggleSelect(exp.id)}
                  className="accent-cyan-400"
                />
                <span
                  className="w-2 h-2 rounded-full flex-shrink-0"
                  style={{ background: ACCENT_COLORS[selected.indexOf(exp.id) % ACCENT_COLORS.length] || '#6b7fa3' }}
                />
                <div className="flex-1">
                  <div className="text-[13px] text-[var(--text-primary)]">{exp.name}</div>
                  <div className="text-[11px] text-[var(--text-muted)] font-mono">
                    {exp.num_clients}c · {exp.num_rounds}r · {exp.data_split} · {exp.privacy_enabled ? `DP ε=${exp.epsilon}` : 'no DP'}
                  </div>
                </div>
                <Badge status={exp.status} />
              </label>
            ))}
          </div>
        )}

        <button
          className="btn-primary"
          onClick={loadComparison}
          disabled={selected.length < 2 || loading}
        >
          {loading ? <Spinner size={14} /> : 'Compare Selected'}
        </button>
      </div>

      {/* Results */}
      {details.length >= 2 && (
        <div className="space-y-6">
          {/* Summary table */}
          <div className="card p-0 overflow-hidden">
            <div className="p-4 border-b border-[var(--border)]">
              <div className="text-[12px] text-[var(--text-muted)] uppercase tracking-wide">Metrics Summary</div>
            </div>
            <table className="w-full text-[12px]">
              <thead>
                <tr className="bg-[var(--bg-secondary)] border-b border-[var(--border)]">
                  {['', 'Experiment', 'Split', 'Privacy', 'Accuracy', 'F1 Macro', 'F1 Weighted', 'Train Time'].map((h) => (
                    <th key={h} className="px-4 py-2.5 text-left text-[11px] text-[var(--text-muted)] uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {details.map((d, i) => (
                  <tr key={d.experiment.id} className="border-b border-[var(--border)]">
                    <td className="px-4 py-3">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ background: ACCENT_COLORS[i % ACCENT_COLORS.length] }} />
                    </td>
                    <td className="px-4 py-3 font-medium text-[var(--text-primary)]">{d.experiment.name}</td>
                    <td className="px-4 py-3 font-mono uppercase text-[var(--text-muted)]">{d.experiment.data_split}</td>
                    <td className="px-4 py-3">
                      {d.experiment.privacy_enabled
                        ? <span className="text-emerald-400">ε={d.experiment.epsilon}</span>
                        : <span className="text-[var(--text-muted)]">—</span>}
                    </td>
                    <td className="px-4 py-3 font-mono text-cyan-400">
                      {d.final_result ? `${(d.final_result.accuracy * 100).toFixed(2)}%` : '—'}
                    </td>
                    <td className="px-4 py-3 font-mono text-emerald-400">
                      {d.final_result ? d.final_result.f1_macro?.toFixed(4) : '—'}
                    </td>
                    <td className="px-4 py-3 font-mono text-violet-400">
                      {d.final_result ? d.final_result.f1_weighted?.toFixed(4) : '—'}
                    </td>
                    <td className="px-4 py-3 font-mono text-[var(--text-muted)]">
                      {d.final_result ? `${(d.final_result.total_training_time / 60).toFixed(1)}m` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Bar comparison */}
          <div className="card p-5">
            <div className="text-[12px] text-[var(--text-muted)] uppercase tracking-wide mb-5">Accuracy & F1 Comparison</div>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={barData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(61,79,110,0.3)" />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#6b7fa3' }} />
                <YAxis tick={{ fontSize: 10, fill: '#6b7fa3' }} domain={[0, 100]} />
                <Tooltip contentStyle={{ background: '#1e2a3d', border: '1px solid rgba(61,79,110,0.5)', borderRadius: 8, fontSize: 11 }} />
                <Legend wrapperStyle={{ fontSize: 11, color: '#a8b8d4' }} />
                <Bar dataKey="Accuracy" fill="#22d3ee" />
                <Bar dataKey="F1 Macro" fill="#34d399" />
                <Bar dataKey="F1 Weighted" fill="#a78bfa" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Radar chart for per-class F1 */}
          <div className="card p-5">
            <div className="text-[12px] text-[var(--text-muted)] uppercase tracking-wide mb-5">Per-Class F1 Radar</div>
            <ResponsiveContainer width="100%" height={300}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="rgba(61,79,110,0.4)" />
                <PolarAngleAxis dataKey="class" tick={{ fontSize: 11, fill: '#a8b8d4' }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10, fill: '#6b7fa3' }} />
                {details.map((d, i) => (
                  <Radar
                    key={d.experiment.id}
                    name={d.experiment.name.slice(0, 12)}
                    dataKey={`Exp${i + 1}`}
                    stroke={ACCENT_COLORS[i % ACCENT_COLORS.length]}
                    fill={ACCENT_COLORS[i % ACCENT_COLORS.length]}
                    fillOpacity={0.1}
                  />
                ))}
                <Legend wrapperStyle={{ fontSize: 11, color: '#a8b8d4' }} />
                <Tooltip contentStyle={{ background: '#1e2a3d', border: '1px solid rgba(61,79,110,0.5)', borderRadius: 8, fontSize: 11 }} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  )
}
