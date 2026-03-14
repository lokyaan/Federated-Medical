import { clsx } from 'clsx'

export function Card({ children, className, ...props }) {
  return (
    <div className={clsx('card p-5', className)} {...props}>
      {children}
    </div>
  )
}

export function StatCard({ label, value, sub, accent = 'cyan', icon: Icon }) {
  const colors = {
    cyan: 'text-cyan-400',
    emerald: 'text-emerald-400',
    amber: 'text-amber-400',
    rose: 'text-rose-400',
    violet: 'text-violet-400',
  }
  return (
    <div className="card p-5 flex items-start gap-4">
      {Icon && (
        <div className={clsx('p-2 rounded-lg bg-white/5 mt-0.5', colors[accent])}>
          <Icon size={18} />
        </div>
      )}
      <div>
        <div className="text-[12px] text-[var(--text-muted)] uppercase tracking-wide font-mono mb-1">{label}</div>
        <div className={clsx('text-2xl font-display', colors[accent])}>{value}</div>
        {sub && <div className="text-[11px] text-[var(--text-muted)] mt-1">{sub}</div>}
      </div>
    </div>
  )
}

export function Badge({ status }) {
  return (
    <span className={clsx('badge-' + status, 'text-[11px] font-mono px-2 py-0.5 rounded-md uppercase tracking-wide')}>
      {status === 'running' && <span className="inline-block w-1.5 h-1.5 rounded-full bg-cyan-400 mr-1.5 pulse-running" />}
      {status}
    </span>
  )
}

export function SectionTitle({ children, sub }) {
  return (
    <div className="mb-6">
      <h2 className="font-display text-xl text-[var(--text-primary)]">{children}</h2>
      {sub && <p className="text-[13px] text-[var(--text-muted)] mt-1">{sub}</p>}
    </div>
  )
}

export function EmptyState({ message, sub }) {
  return (
    <div className="card p-12 text-center">
      <div className="text-[var(--text-muted)] text-sm">{message}</div>
      {sub && <div className="text-[var(--text-muted)] text-xs mt-2 opacity-60">{sub}</div>}
    </div>
  )
}

export function Spinner({ size = 20 }) {
  return (
    <div
      style={{ width: size, height: size }}
      className="border-2 border-[var(--border)] border-t-cyan-400 rounded-full animate-spin"
    />
  )
}

export function FormField({ label, hint, children }) {
  return (
    <div className="space-y-1.5">
      <label className="block text-[12px] font-medium text-[var(--text-secondary)] uppercase tracking-wide">
        {label}
      </label>
      {children}
      {hint && <p className="text-[11px] text-[var(--text-muted)]">{hint}</p>}
    </div>
  )
}

export function Toggle({ checked, onChange, label }) {
  return (
    <label className="flex items-center gap-3 cursor-pointer">
      <div
        onClick={() => onChange(!checked)}
        className={clsx(
          'relative w-10 h-5 rounded-full transition-colors cursor-pointer',
          checked ? 'bg-cyan-500' : 'bg-[var(--border)]'
        )}
      >
        <div className={clsx(
          'absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform',
          checked ? 'translate-x-5' : 'translate-x-0.5'
        )} />
      </div>
      <span className="text-[13px] text-[var(--text-secondary)]">{label}</span>
    </label>
  )
}
