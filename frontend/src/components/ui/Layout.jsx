import { NavLink, useLocation } from 'react-router-dom'
import { Activity, FlaskConical, BarChart3, PlusCircle, Cpu, Shield } from 'lucide-react'

const navItems = [
  { to: '/', label: 'Dashboard', icon: Activity, exact: true },
  { to: '/new', label: 'New Experiment', icon: PlusCircle },
  { to: '/compare', label: 'Compare Results', icon: BarChart3 },
]

function Logo() {
  return (
    <div className="flex items-center gap-3 px-6 py-6 border-b border-[var(--border)]">
      <div className="relative">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-cyan-400/20 to-cyan-600/20 border border-cyan-500/30 flex items-center justify-center">
          <Cpu size={18} className="text-cyan-400" />
        </div>
        <div className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-emerald-400 border-2 border-[var(--bg-secondary)]" />
      </div>
      <div>
        <div className="font-display text-[15px] text-[var(--text-primary)] leading-tight">FedMed NLP</div>
        <div className="text-[10px] text-[var(--text-muted)] uppercase tracking-widest font-mono">PubMed 200k RCT</div>
      </div>
    </div>
  )
}

export default function Layout({ children }) {
  return (
    <div className="grid-bg min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-56 flex-shrink-0 bg-[var(--bg-secondary)] border-r border-[var(--border)] flex flex-col">
        <Logo />

        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map(({ to, label, icon: Icon, exact }) => (
            <NavLink
              key={to}
              to={to}
              end={exact}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all ${
                  isActive
                    ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)] hover:bg-white/5'
                }`
              }
            >
              <Icon size={15} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Sidebar footer */}
        <div className="p-4 border-t border-[var(--border)]">
          <div className="flex items-center gap-2 px-2 py-2 rounded-lg bg-emerald-400/5 border border-emerald-400/15">
            <Shield size={13} className="text-emerald-400 flex-shrink-0" />
            <div>
              <div className="text-[11px] text-emerald-400 font-medium">DP Ready</div>
              <div className="text-[10px] text-[var(--text-muted)]">Opacus integrated</div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <div className="max-w-7xl mx-auto p-8">
          {children}
        </div>
      </main>
    </div>
  )
}
