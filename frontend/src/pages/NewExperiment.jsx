import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FlaskConical, Shield, Database, Cpu, ChevronRight } from 'lucide-react'
import { createExperiment } from '../utils/api'
import { FormField, Toggle, SectionTitle, Spinner } from '../components/ui/Components'

const DEFAULTS = {
  name: '',
  description: '',
  num_clients: 5,
  num_rounds: 10,
  data_split: 'iid',
  privacy_enabled: false,
  epsilon: 10.0,
  noise_multiplier: 1.1,
  max_grad_norm: 1.0,
  delta: 1e-5,
  model_name: 'distilbert-base-uncased',
  learning_rate: 2e-5,
  batch_size: 16,
  local_epochs: 1,
  max_train_samples: 3000,
}

function Section({ icon: Icon, title, children }) {
  return (
    <div className="card p-6 space-y-5">
      <div className="flex items-center gap-2 mb-1">
        <Icon size={15} className="text-cyan-400" />
        <span className="text-[12px] font-medium text-[var(--text-secondary)] uppercase tracking-wide">{title}</span>
      </div>
      {children}
    </div>
  )
}

export default function NewExperiment() {
  const navigate = useNavigate()
  const [form, setForm] = useState(DEFAULTS)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.type === 'number' ? +e.target.value : e.target.value }))
  const setVal = (k) => (v) => setForm((f) => ({ ...f, [k]: v }))

  const handleSubmit = async () => {
    if (!form.name.trim()) { setError('Experiment name is required.'); return }
    setLoading(true)
    setError(null)
    try {
      const exp = await createExperiment(form)
      navigate(`/experiments/${exp.id}`)
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to create experiment.')
      setLoading(false)
    }
  }

  return (
    <div className="animate-fade-in max-w-2xl space-y-8">
      <div>
        <div className="text-[11px] font-mono text-cyan-400 uppercase tracking-widest mb-2">Configure</div>
        <h1 className="font-display text-3xl text-[var(--text-primary)]">New FL Experiment</h1>
        <p className="text-[13px] text-[var(--text-muted)] mt-2">
          Each experiment simulates federated training across multiple hospital clients on PubMed 200k RCT.
        </p>
      </div>

      {/* Basic */}
      <Section icon={FlaskConical} title="Basic Info">
        <FormField label="Experiment Name" hint="A descriptive name for this run">
          <input className="input-field" placeholder="e.g. FL-5clients-NonIID-NoDp" value={form.name} onChange={set('name')} />
        </FormField>
        <FormField label="Description">
          <textarea className="input-field" rows={2} placeholder="Optional notes..." value={form.description} onChange={set('description')} />
        </FormField>
      </Section>

      {/* Federated config */}
      <Section icon={Database} title="Federated Learning Config">
        <div className="grid grid-cols-2 gap-4">
          <FormField label="Number of Clients" hint="Simulated hospitals (2–20)">
            <input className="input-field" type="number" min={2} max={20} value={form.num_clients} onChange={set('num_clients')} />
          </FormField>
          <FormField label="FL Rounds" hint="Global aggregation rounds (1–50)">
            <input className="input-field" type="number" min={1} max={50} value={form.num_rounds} onChange={set('num_rounds')} />
          </FormField>
        </div>

        <FormField label="Data Split Strategy">
          <div className="flex gap-3">
            {['iid', 'non_iid'].map((v) => (
              <button
                key={v}
                type="button"
                onClick={() => setForm((f) => ({ ...f, data_split: v }))}
                className={`flex-1 py-2 rounded-lg text-[12px] font-medium border transition-all ${
                  form.data_split === v
                    ? 'bg-cyan-500/10 border-cyan-500/40 text-cyan-400'
                    : 'border-[var(--border)] text-[var(--text-muted)] hover:border-[var(--text-muted)]'
                }`}
              >
                {v === 'iid' ? 'IID (Uniform)' : 'Non-IID (Dirichlet)'}
              </button>
            ))}
          </div>
          <p className="text-[11px] text-[var(--text-muted)] mt-1.5">
            {form.data_split === 'iid'
              ? 'Each hospital gets an equal, random distribution of all classes.'
              : 'Each hospital specializes in certain classes (α=0.5 Dirichlet). More realistic.'}
          </p>
        </FormField>

        <FormField label="Training Samples per Experiment" hint="Total samples split across clients">
          <input className="input-field" type="number" min={500} max={20000} step={500} value={form.max_train_samples} onChange={set('max_train_samples')} />
        </FormField>
      </Section>

      {/* Model config */}
      <Section icon={Cpu} title="Model & Training">
        <FormField label="Base Model">
          <select className="input-field" value={form.model_name} onChange={set('model_name')}>
            <option value="distilbert-base-uncased">DistilBERT (fast, recommended)</option>
            <option value="bert-base-uncased">BERT Base</option>
          </select>
        </FormField>
        <div className="grid grid-cols-3 gap-4">
          <FormField label="Learning Rate">
            <input className="input-field" type="number" step="0.00001" min="1e-6" max="1e-3" value={form.learning_rate} onChange={set('learning_rate')} />
          </FormField>
          <FormField label="Batch Size">
            <input className="input-field" type="number" min={4} max={64} value={form.batch_size} onChange={set('batch_size')} />
          </FormField>
          <FormField label="Local Epochs">
            <input className="input-field" type="number" min={1} max={5} value={form.local_epochs} onChange={set('local_epochs')} />
          </FormField>
        </div>
      </Section>

      {/* DP config */}
      <Section icon={Shield} title="Differential Privacy">
        <Toggle
          checked={form.privacy_enabled}
          onChange={setVal('privacy_enabled')}
          label="Enable Differential Privacy (Opacus)"
        />

        {form.privacy_enabled && (
          <div className="space-y-4 pt-2 border-t border-[var(--border)] mt-2">
            <div className="text-[11px] text-emerald-400/80 bg-emerald-400/5 border border-emerald-400/15 rounded-lg px-3 py-2">
              DP adds calibrated Gaussian noise to client gradients. Lower ε = stronger privacy but lower accuracy.
            </div>
            <div className="grid grid-cols-3 gap-4">
              <FormField label="ε (epsilon)" hint="Privacy budget (0.1–100)">
                <input className="input-field" type="number" step="0.1" min="0.1" max="100" value={form.epsilon} onChange={set('epsilon')} />
              </FormField>
              <FormField label="Noise Multiplier σ" hint="Gaussian noise scale">
                <input className="input-field" type="number" step="0.1" min="0.1" value={form.noise_multiplier} onChange={set('noise_multiplier')} />
              </FormField>
              <FormField label="Max Grad Norm C" hint="Gradient clipping threshold">
                <input className="input-field" type="number" step="0.1" min="0.1" value={form.max_grad_norm} onChange={set('max_grad_norm')} />
              </FormField>
            </div>
          </div>
        )}
      </Section>

      {/* Submit */}
      {error && (
        <div className="text-rose-400 text-[12px] bg-rose-400/10 border border-rose-400/20 rounded-lg px-4 py-3">
          {error}
        </div>
      )}

      <div className="flex gap-3">
        <button className="btn-primary flex items-center gap-2" onClick={handleSubmit} disabled={loading}>
          {loading ? <Spinner size={14} /> : <ChevronRight size={14} />}
          {loading ? 'Starting experiment...' : 'Launch Experiment'}
        </button>
        <button className="btn-ghost" onClick={() => navigate('/')}>Cancel</button>
      </div>
    </div>
  )
}
