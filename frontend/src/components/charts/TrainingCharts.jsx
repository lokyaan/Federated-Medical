import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="card-elevated px-3 py-2 text-xs space-y-1">
      <div className="text-[var(--text-muted)] font-mono mb-1">Round {label}</div>
      {payload.map((p) => (
        <div key={p.dataKey} className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full" style={{ background: p.color }} />
          <span className="text-[var(--text-secondary)]">{p.name}:</span>
          <span className="font-mono text-[var(--text-primary)]">
            {typeof p.value === 'number' ? p.value.toFixed(4) : p.value}
          </span>
        </div>
      ))}
    </div>
  )
}

export function TrainingCurveChart({ rounds }) {
  const data = rounds.map((r) => ({
    round: r.round_number,
    loss: r.global_loss ? +r.global_loss.toFixed(4) : null,
    accuracy: r.global_accuracy ? +(r.global_accuracy * 100).toFixed(2) : null,
    f1: r.global_f1 ? +r.global_f1.toFixed(4) : null,
  }))

  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(61,79,110,0.3)" />
        <XAxis
          dataKey="round"
          tick={{ fontSize: 11, fill: '#6b7fa3', fontFamily: 'JetBrains Mono' }}
          label={{ value: 'Round', position: 'insideBottom', offset: -2, fill: '#6b7fa3', fontSize: 11 }}
        />
        <YAxis tick={{ fontSize: 11, fill: '#6b7fa3', fontFamily: 'JetBrains Mono' }} />
        <Tooltip content={<CustomTooltip />} />
        <Legend
          wrapperStyle={{ fontSize: 11, color: '#a8b8d4', paddingTop: 8 }}
        />
        <Line type="monotone" dataKey="loss" stroke="#fb7185" name="Global Loss" strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="accuracy" stroke="#22d3ee" name="Accuracy %" strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="f1" stroke="#34d399" name="F1 Macro" strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  )
}

export function ClientLossChart({ rounds }) {
  if (!rounds.length) return null

  const clientIds = Object.keys(rounds[0]?.client_losses || {})
  const colors = ['#22d3ee', '#34d399', '#fbbf24', '#fb7185', '#a78bfa', '#f97316', '#64748b']

  const data = rounds.map((r) => {
    const row = { round: r.round_number }
    clientIds.forEach((cid) => {
      row[`client_${cid}`] = r.client_losses?.[cid] ? +r.client_losses[cid].toFixed(4) : null
    })
    return row
  })

  return (
    <ResponsiveContainer width="100%" height={240}>
      <LineChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(61,79,110,0.3)" />
        <XAxis dataKey="round" tick={{ fontSize: 11, fill: '#6b7fa3', fontFamily: 'JetBrains Mono' }} />
        <YAxis tick={{ fontSize: 11, fill: '#6b7fa3', fontFamily: 'JetBrains Mono' }} />
        <Tooltip content={<CustomTooltip />} />
        <Legend wrapperStyle={{ fontSize: 11, color: '#a8b8d4', paddingTop: 8 }} />
        {clientIds.map((cid, i) => (
          <Line
            key={cid}
            type="monotone"
            dataKey={`client_${cid}`}
            stroke={colors[i % colors.length]}
            name={`Hospital ${parseInt(cid) + 1}`}
            strokeWidth={1.5}
            dot={false}
            strokeDasharray={i > 4 ? '4 2' : undefined}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  )
}
