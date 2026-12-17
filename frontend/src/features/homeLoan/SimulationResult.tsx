'use client'

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { dollars } from '@/features/assets/accountApi'
import { monthLabel } from '@/features/finance/monthlySummary'
import type { Simulation } from './simulationApi'

const lines = [
  { key: 'loan', label: 'Loan balance', color: 'var(--chart-5)' },
  { key: 'offset', label: 'Offset', color: 'var(--chart-2)' },
] as const

/** Years and months from the first projected month to a later one, such as "3 years 2 months". */
export function timeUntil(from: string, to: string) {
  const [fromYear, fromMonth] = from.split('-').map(Number)
  const [toYear, toMonth] = to.split('-').map(Number)
  const total = (toYear - fromYear) * 12 + toMonth - fromMonth
  const years = Math.floor(total / 12)
  const parts = [years && `${years} ${years === 1 ? 'year' : 'years'}`, total % 12 && `${total % 12} ${total % 12 === 1 ? 'month' : 'months'}`]
  return parts.filter(Boolean).join(' ') || 'now'
}

export function SimulationResult({ result }: { result: Simulation }) {
  const start = result.points[0].month
  const when = (month: string | null) => (month ? `${monthLabel(month)} · in ${timeUntil(start, month)}` : 'Not within 50 years')
  const stats = [
    ['Offset covers the loan', when(result.covered_month)],
    ['Loan paid off', when(result.paid_off_month)],
    ['Interest saved by the offset', dollars(result.interest_without_offset_cents - result.total_interest_cents)],
  ] as const
  return <div className="space-y-4">
    <dl className="grid gap-4 sm:grid-cols-3">
      {stats.map(([label, value]) => <div key={label} className="rounded-lg border px-4 py-3">
        <dt className="text-sm text-muted-foreground">{label}</dt>
        <dd className="m-0 text-lg font-semibold tabular-nums">{value}</dd>
      </div>)}
    </dl>
    {result.offset_empty_month && <p role="alert" className="text-sm text-destructive">
      Spending and repayments are more than your pay: the offset runs out in {monthLabel(result.offset_empty_month)}.
    </p>}
    <p className="text-xs text-muted-foreground">
      Total interest {dollars(result.total_interest_cents)} with the offset, {dollars(result.interest_without_offset_cents)} without
      it. Interest is charged monthly on the loan less the offset; rates, pay and spending stay as entered.
    </p>
    <ProjectionChart result={result} />
  </div>
}

function ProjectionChart({ result }: { result: Simulation }) {
  const rows = result.points.map((point) => ({ month: point.month, loan: point.loan_cents / 100, offset: point.offset_cents / 100 }))
  return <div className="h-64 w-full" aria-hidden="true">
    <ResponsiveContainer>
      <LineChart data={rows} margin={{ top: 8, right: 8, left: 4, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="month" tickLine={false} axisLine={false} fontSize={12} minTickGap={32} tickFormatter={monthLabel} />
        <YAxis tickLine={false} axisLine={false} fontSize={12} width={72} tickFormatter={(value: number) => dollars(value * 100)} />
        <Tooltip labelFormatter={(month) => monthLabel(String(month))}
          formatter={(value, name) => [dollars(Math.round(Number(value) * 100)), lines.find((line) => line.key === name)?.label ?? name]} />
        {lines.map((line) => <Line key={line.key} dataKey={line.key} stroke={line.color} dot={false} strokeWidth={2} />)}
      </LineChart>
    </ResponsiveContainer>
  </div>
}
