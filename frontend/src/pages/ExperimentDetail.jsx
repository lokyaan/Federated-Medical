import { useState, useEffect, useRef } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, Activity, Shield, Database, Cpu, BarChart3, Grid } from 'lucide-react'
import { getExperiment, getProgress } from '../utils/api'
import { Badge, SectionTitle, Spinner, StatCard } from '../components/ui/Components'
import { TrainingCurveChart, ClientLossChart } from '../components/charts/TrainingCharts'
import { DataDistributionChart, ConfusionMatrix, PerClassMetricsChart } from '../components/charts/MetricCharts'

const CLASS_NAMES = ['BACKGROUND', 'OBJECTIVE', 'METHODS', 'RESULTS', 'CONCLUSIONS']

function ProgressBar({ pct, status }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-between text-[11px] font-mono text-[var(--text-muted)]">
        <span>{status === 'running' ? 'Training in progress...' : status}</span>
        <span>{pct}%</span>
      </div>
      <div className="h-2 bg-[var(--bg-secondary)] rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${
            status === 'completed' ? 'bg-emerald-400' :
            status === 'failed' ? 'bg-rose-400' :
            'bg-gradient-to-r from-cyan-500 to-cyan-400'
          }`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

function ConfigBadge({ label, value, accent }) {
  const colors = { cyan: 'text-cyan-400', emerald: 'text-emerald-400', amber: 'text-amber-400', violet: 'text-violet-400' }
  return (
    <div className="card-elevated px-3 py-2">
      <div className="text-[10px] text-[var(--text-muted)] uppercase tracking-wide">{label}</div>
      <div className={`text-[13px] font-mono mt-0.5 ${colors[accent] || 'text-[var(--text-primary)]'}`}>{value}</div>
    </div>
  )
}

export default function ExperimentDetail() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [progress, setProgress] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('training')
  const pollRef = useRef(null)

  const fetchData = async () => {
    try {
      const [detail, prog] = await Promise.all([getExperiment(id), getProgress(id)])
      setData(detail)
      setProgress(prog)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    pollRef.current = setInterval(() => {
      if (data?.experiment?.status !== 'completed' && data?.experiment?.status !== 'failed') {
        fetchData()
      }
    }, 3000)
    return () => clearInterval(pollRef.current)
  }, [id])

  useEffect(() => {
    if (data?.experiment?.status === 'completed' || data?.experiment?.status === 'failed') {
      clearInterval(pollRef.current)
    }
  }, [data?.experiment?.status])

  if (loading) return <div className="flex items-center justify-center h-64"><Spinner size={32} /></div>
  if (!data) return <div className="text-[var(--text-muted)]">Experiment not found.</div>

  const { experiment: exp, rounds, final_result, client_stats } = data
  const isRunning = exp.status === 'running' || exp.status === 'pending'

  const tabs = [
    { id: 'training', label: 'Training Curves', icon: Activity },
    { id: 'clients', label: 'Client Losses', icon: Database },
    { id: 'distribution', label: 'Data Distribution', icon: Grid },
    { id: 'metrics', label: 'Final Metrics', icon: BarChart3 },
  ]

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <Link to="/" className="btn-ghost flex items-center gap-1.5 text-[12px] mt-1">
          <ArrowLeft size={13} /> Back
        </Link>
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-1">
            <h1 className="font-display text-2xl text-[var(--text-primary)]">{exp.name}</h1>
            <Badge status={exp.status} />
          </div>
          {exp.description && <p className="text-[13px] text-[var(--text-muted)]">{exp.description}</p>}
        </div>
      </div>

      {/* Progress (if running) */}
      {isRunning && progress && (
        <div className="card p-5">
          <ProgressBar pct={progress.progress_pct} status={exp.status} />
          <div className="text-[11px] font-mono text-[var(--text-muted)] mt-2">
            Round {progress.rounds_completed} of {progress.total_rounds}
          </div>
        </div>
      )}

      {/* Config strip */}
      <div className="grid grid-cols-6 gap-3">
        <ConfigBadge label="Clients" value={exp.num_clients} accent="cyan" />
        <ConfigBadge label="Rounds" value={exp.num_rounds} accent="cyan" />
        <ConfigBadge label="Split" value={exp.data_split.toUpperCase()} accent="amber" />
        <ConfigBadge label="Model" value={exp.model_name.replace('distilbert-base-uncased', 'DistilBERT')} accent="violet" />
        <ConfigBadge label="Privacy" value={exp.privacy_enabled ? `DP ε=${exp.epsilon}` : 'None'} accent={exp.privacy_enabled ? 'emerald' : 'cyan'} />
        <ConfigBadge label="Status" value={exp.status} accent={exp.status === 'completed' ? 'emerald' : exp.status === 'failed' ? 'rose' : 'amber'} />
      </div>

      {/* Final result stats */}
      {final_result && (
        <div className="grid grid-cols-4 gap-4">
          <StatCard label="Accuracy" value={`${(final_result.accuracy * 100).toFixed(2)}%`} accent="cyan" />
          <StatCard label="F1 Macro" value={final_result.f1_macro?.toFixed(4) ?? '—'} accent="emerald" />
          <StatCard label="F1 Weighted" value={final_result.f1_weighted?.toFixed(4) ?? '—'} accent="violet" />
          <StatCard label="Train Time" value={`${(final_result.total_training_time / 60).toFixed(1)}m`} accent="amber" />
        </div>
      )}

      {/* Tabs */}
      {rounds.length > 0 && (
        <div className="card p-0 overflow-hidden">
          <div className="flex border-b border-[var(--border)]">
            {tabs.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`flex items-center gap-2 px-5 py-3 text-[12px] font-medium transition-colors ${
                  activeTab === id
                    ? 'text-cyan-400 border-b-2 border-cyan-400 bg-cyan-400/5'
                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                }`}
              >
                <Icon size={13} />
                {label}
              </button>
            ))}
          </div>

          <div className="p-6">
            {activeTab === 'training' && (
              <div className="space-y-2">
                <div className="text-[12px] text-[var(--text-muted)] mb-4">
                  Global model performance across {rounds.length} completed rounds
                </div>
                <TrainingCurveChart rounds={rounds} />
              </div>
            )}

            {activeTab === 'clients' && (
              <div className="space-y-2">
                <div className="text-[12px] text-[var(--text-muted)] mb-4">
                  Per-client (hospital) training loss per round
                </div>
                <ClientLossChart rounds={rounds} />
              </div>
            )}

            {activeTab === 'distribution' && (
              <div className="space-y-2">
                <div className="text-[12px] text-[var(--text-muted)] mb-4">
                  Class distribution across simulated hospitals ({exp.data_split})
                </div>
                <DataDistributionChart clientStats={client_stats} />
              </div>
            )}

            {activeTab === 'metrics' && final_result && (
              <div className="space-y-8">
                <div>
                  <div className="text-[12px] text-[var(--text-muted)] mb-4">Per-class Precision / Recall / F1</div>
                  <PerClassMetricsChart perClassMetrics={final_result.per_class_metrics} />
                </div>
                {final_result.confusion_matrix && (
                  <div>
                    <div className="text-[12px] text-[var(--text-muted)] mb-4">Confusion Matrix</div>
                    <ConfusionMatrix matrix={final_result.confusion_matrix} classNames={CLASS_NAMES} />
                  </div>
                )}
              </div>
            )}

            {activeTab === 'metrics' && !final_result && (
              <div className="text-[13px] text-[var(--text-muted)] py-8 text-center">
                Final metrics will appear after training completes.
              </div>
            )}
          </div>
        </div>
      )}

      {rounds.length === 0 && !isRunning && (
        <div className="card p-10 text-center text-[var(--text-muted)] text-sm">
          {exp.status === 'failed' ? 'Experiment failed. Check backend logs.' : 'Waiting for training to start...'}
        </div>
      )}
    </div>
  )
}
