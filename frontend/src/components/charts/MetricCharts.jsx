import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, Cell, PieChart, Pie
} from 'recharts'

const CLASS_COLORS = {
  BACKGROUND: '#22d3ee',
  OBJECTIVE: '#34d399',
  METHODS: '#fbbf24',
  RESULTS: '#a78bfa',
  CONCLUSIONS: '#fb7185',
}

export function DataDistributionChart({ clientStats }) {
  if (!clientStats?.length) return <div className="text-sm text-[var(--text-muted)] py-8 text-center">No client data stats available.</div>

  const classes = ['BACKGROUND', 'OBJECTIVE', 'METHODS', 'RESULTS', 'CONCLUSIONS']
  const data = clientStats.map((s) => ({
    name: `H${s.client_id + 1}`,
    ...s.class_distribution,
    total: s.total_samples,
  }))

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(61,79,110,0.3)" />
        <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#6b7fa3' }} />
        <YAxis tick={{ fontSize: 11, fill: '#6b7fa3' }} />
        <Tooltip
          contentStyle={{ background: '#1e2a3d', border: '1px solid rgba(61,79,110,0.5)', borderRadius: 8, fontSize: 11 }}
          labelStyle={{ color: '#a8b8d4' }}
        />
        <Legend wrapperStyle={{ fontSize: 11, color: '#a8b8d4' }} />
        {classes.map((cls) => (
          <Bar key={cls} dataKey={cls} stackId="a" fill={CLASS_COLORS[cls]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  )
}

export function ConfusionMatrix({ matrix, classNames }) {
  if (!matrix?.length) return <div className="text-sm text-[var(--text-muted)] py-8 text-center">No confusion matrix available.</div>

  const maxVal = Math.max(...matrix.flat())

  return (
    <div className="overflow-auto">
      <table className="text-xs font-mono">
        <thead>
          <tr>
            <th className="p-1 text-[var(--text-muted)] text-left">Pred →</th>
            {classNames.map((c) => (
              <th key={c} className="p-1.5 text-[var(--text-muted)] text-center w-20" title={c}>
                {c.slice(0, 4)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={i}>
              <td className="p-1 text-[var(--text-muted)] text-right pr-3 whitespace-nowrap">
                {classNames[i].slice(0, 4)}
              </td>
              {row.map((val, j) => {
                const intensity = maxVal > 0 ? val / maxVal : 0
                const bg = i === j
                  ? `rgba(34,211,238,${0.1 + intensity * 0.7})`
                  : `rgba(251,113,133,${intensity * 0.5})`
                const textColor = intensity > 0.5 ? '#d4dff0' : '#6b7fa3'
                return (
                  <td
                    key={j}
                    className="p-1.5 text-center rounded"
                    style={{ background: bg, color: textColor }}
                  >
                    {val}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function PerClassMetricsChart({ perClassMetrics }) {
  if (!perClassMetrics) return null
  const classes = ['BACKGROUND', 'OBJECTIVE', 'METHODS', 'RESULTS', 'CONCLUSIONS']
  const data = classes.map((cls) => ({
    name: cls.slice(0, 4),
    precision: perClassMetrics[cls]?.precision ? +(perClassMetrics[cls].precision * 100).toFixed(1) : 0,
    recall: perClassMetrics[cls]?.recall ? +(perClassMetrics[cls].recall * 100).toFixed(1) : 0,
    f1: perClassMetrics[cls]?.['f1-score'] ? +(perClassMetrics[cls]['f1-score'] * 100).toFixed(1) : 0,
  }))

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(61,79,110,0.3)" />
        <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#6b7fa3' }} />
        <YAxis tick={{ fontSize: 11, fill: '#6b7fa3' }} domain={[0, 100]} />
        <Tooltip
          contentStyle={{ background: '#1e2a3d', border: '1px solid rgba(61,79,110,0.5)', borderRadius: 8, fontSize: 11 }}
        />
        <Legend wrapperStyle={{ fontSize: 11, color: '#a8b8d4' }} />
        <Bar dataKey="precision" fill="#22d3ee" name="Precision %" />
        <Bar dataKey="recall" fill="#34d399" name="Recall %" />
        <Bar dataKey="f1" fill="#a78bfa" name="F1 %" />
      </BarChart>
    </ResponsiveContainer>
  )
}
