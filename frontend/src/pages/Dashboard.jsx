import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Activity, FlaskConical, CheckCircle2, XCircle, Zap, ChevronRight, Trash2, Clock } from 'lucide-react'
import { listExperiments, getSummaryStats, deleteExperiment } from '../utils/api'
import { StatCard, Badge, SectionTitle, EmptyState, Spinner } from '../components/ui/Components'

function ExperimentRow({ exp, onDelete }) {
  const navigate = useNavigate()
  return (
    <tr
      className="border-b border-[var(--border)] hover:bg-white/3 cursor-pointer transition-colors"
      onClick={() => navigate(`/experiments/${exp.id}`)}
    >
      <td className="px-4 py-3">
        <div className="text-[13px] font-medium text-[var(--text-primary)]">{exp.name}</div>
        <div className="text-[11px] text-[var(--text-muted)] font-mono">{exp.model_name}</div>
      </td>
      <td className="px-4 py-3">
        <Badge status={exp.status} />
      </td>
      <td className="px-4 py-3 text-[12px] font-mono text-[var(--text-secondary)]">
        {exp.num_clients}c × {exp.num_rounds}r
      </td>
      <td className="px-4 py-3 text-[12px] font-mono text-[var(--text-secondary)] uppercase">
        {exp.data_split}
      </td>
      <td className="px-4 py-3 text-[12px]">
        {exp.privacy_enabled
          ? <span className="text-emerald-400 font-mono">DP ε={exp.epsilon ?? '?'}</span>
          : <span className="text-[var(--text-muted)]">—</span>
        }
      </td>
      <td className="px-4 py-3 text-[11px] text-[var(--text-muted)] font-mono">
        {new Date(exp.created_at).toLocaleDateString()}
      </td>
      <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
        <button
          className="btn-danger"
          onClick={() => onDelete(exp.id)}
        >
          <Trash2 size={12} />
        </button>
      </td>
    </tr>
  )
}

export default function Dashboard() {
  const [experiments, setExperiments] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  const fetchData = async () => {
    try {
      const [exps, summary] = await Promise.all([listExperiments(), getSummaryStats()])
      setExperiments(exps)
      setStats(summary)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 5000) // poll every 5s for live updates
    return () => clearInterval(interval)
  }, [])

  const handleDelete = async (id) => {
    if (!confirm('Delete this experiment?')) return
    await deleteExperiment(id)
    fetchData()
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size={32} />
      </div>
    )
  }

  return (
    <div className="animate-fade-in space-y-8">
      {/* Header */}
      <div className="flex items-end justify-between">
        <div>
          <div className="text-[11px] font-mono text-cyan-400 uppercase tracking-widest mb-2">Research Platform</div>
          <h1 className="font-display text-3xl text-[var(--text-primary)]">
            Federated Medical NLP
          </h1>
          <p className="text-[13px] text-[var(--text-muted)] mt-2 max-w-lg">
            Privacy-preserving federated fine-tuning of language models on PubMed 200k RCT dataset.
          </p>
        </div>
        <Link to="/new" className="btn-primary flex items-center gap-2">
          <Zap size={14} />
          New Experiment
        </Link>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="Total Experiments" value={stats?.total_experiments ?? 0} icon={FlaskConical} accent="cyan" />
        <StatCard label="Completed" value={stats?.completed ?? 0} icon={CheckCircle2} accent="emerald" />
        <StatCard label="Running" value={stats?.running ?? 0} icon={Activity} accent="amber" />
        <StatCard
          label="Best Accuracy"
          value={stats?.best_accuracy ? `${(stats.best_accuracy * 100).toFixed(1)}%` : '—'}
          icon={Zap}
          accent="violet"
          sub={stats?.best_experiment_id ? `Exp #${stats.best_experiment_id}` : null}
        />
      </div>

      {/* Experiments table */}
      <div>
        <SectionTitle sub="Click any row to view details and training curves">
          All Experiments
        </SectionTitle>

        {experiments.length === 0 ? (
          <EmptyState
            message="No experiments yet"
            sub="Start your first federated learning run to see results here"
          />
        ) : (
          <div className="card overflow-hidden p-0">
            <table className="w-full">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg-secondary)]">
                  {['Experiment', 'Status', 'Config', 'Split', 'Privacy', 'Created', ''].map((h) => (
                    <th key={h} className="px-4 py-2.5 text-left text-[11px] uppercase tracking-wide text-[var(--text-muted)] font-medium">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {experiments.map((exp) => (
                  <ExperimentRow key={exp.id} exp={exp} onDelete={handleDelete} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Quick start guide */}
      {experiments.length === 0 && (
        <div className="card p-6 border-dashed border-cyan-500/20">
          <h3 className="font-display text-base text-[var(--text-primary)] mb-4">Quick Start</h3>
          <div className="grid grid-cols-3 gap-4">
            {[
              { step: '01', title: 'Configure', desc: 'Set number of hospitals (clients), rounds, IID/Non-IID split' },
              { step: '02', title: 'Privacy', desc: 'Optionally enable Differential Privacy with ε budget via Opacus' },
              { step: '03', title: 'Analyze', desc: 'Compare FL vs local vs centralized with per-class metrics' },
            ].map(({ step, title, desc }) => (
              <div key={step} className="flex gap-3">
                <div className="font-mono text-[10px] text-cyan-400/50 mt-0.5 w-6">{step}</div>
                <div>
                  <div className="text-[13px] font-medium text-[var(--text-secondary)] mb-1">{title}</div>
                  <div className="text-[12px] text-[var(--text-muted)]">{desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
