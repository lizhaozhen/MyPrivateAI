'use client'

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { monthLabel } from '@/features/finance/monthlySummary'
import { dollars, type NetWorth } from './accountApi'

const series = [
  { key: 'net_worth', label: 'Net worth', color: 'var(--chart-1)' },
  { key: 'assets', label: 'Assets', color: 'var(--chart-2)' },
  { key: 'liabilities', label: 'Liabilities', color: 'var(--chart-5)' },
] as const

export function NetWorthOverview({ netWorth }: { netWorth: NetWorth }) {
  return <section aria-label="Net worth" className="space-y-4">
    <div className="grid gap-4 sm:grid-cols-3">
      <Stat label="Net worth" value={netWorth.net_worth_cents} />
      <Stat label="Assets" value={netWorth.assets_cents} />
      <Stat label="Liabilities" value={netWorth.liabilities_cents} />
    </div>
    {netWorth.months.length > 1 && <Card className="px-4 py-4">
      <p className="text-sm font-medium">Month-end trend</p>
      <NetWorthChart netWorth={netWorth} />
    </Card>}
  </section>
}

function Stat({ label, value }: { label: string; value: number }) {
  return <Card className="gap-2 py-5">
    <CardHeader className="px-5"><CardDescription>{label}</CardDescription></CardHeader>
    <CardContent className="px-5"><strong className="block truncate text-2xl font-semibold tabular-nums">{dollars(value)}</strong></CardContent>
  </Card>
}

const compact = (value: number) =>
  new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', notation: 'compact', maximumFractionDigits: 1 }).format(value)

function NetWorthChart({ netWorth }: { netWorth: NetWorth }) {
  const rows = netWorth.months.map((point) => ({
    month: point.month, net_worth: point.net_worth_cents / 100, assets: point.assets_cents / 100, liabilities: point.liabilities_cents / 100,
  }))
  return <div className="mt-3 h-64 w-full" aria-hidden="true">
    <ResponsiveContainer>
      <LineChart data={rows} margin={{ top: 8, right: 8, left: 4, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="month" tickFormatter={monthLabel} tickLine={false} axisLine={false} fontSize={12} />
        <YAxis tickLine={false} axisLine={false} fontSize={12} width={64} tickFormatter={compact} />
        <Tooltip labelFormatter={(month) => monthLabel(String(month))}
          formatter={(value, name) => [dollars(Math.round(Number(value) * 100)), series.find((line) => line.key === name)?.label ?? name]} />
        {series.map((line) => <Line key={line.key} dataKey={line.key} stroke={line.color} dot={false}
          strokeWidth={line.key === 'net_worth' ? 2.5 : 1.5} strokeOpacity={line.key === 'net_worth' ? 1 : 0.7} />)}
      </LineChart>
    </ResponsiveContainer>
  </div>
}
