'use client'

import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import { monthLabel, type MonthSummary } from './monthlySummary'

export const categoryColors = [
  'var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)', 'var(--chart-5)',
  'oklch(0.7 0.1 300)', 'oklch(0.75 0.12 95)', 'oklch(0.6 0.05 220)',
]

const shortMonth = (month: string) => monthLabel(month).split(' ')[0]

/** Stacked card and manual spending per month, oldest on the left. Clicking a bar selects that month. */
export function MonthlyBarChart({ months, selected, onSelect }: {
  months: MonthSummary[]; selected: string; onSelect: (month: string) => void
}) {
  const rows = [...months].reverse().map((month) => ({
    month: month.month, card: month.card_spending_cents / 100, manual: month.manual_spending_cents / 100, currency: month.currency,
  }))
  const pick = (row: { payload?: { month?: string } }) => row.payload?.month && onSelect(row.payload.month)
  return <div className="h-64 w-full" aria-hidden="true">
    <ResponsiveContainer>
      <BarChart data={rows} margin={{ top: 8, right: 4, left: 4, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="month" tickFormatter={shortMonth} tickLine={false} axisLine={false} fontSize={12} />
        <YAxis tickLine={false} axisLine={false} fontSize={12} width={48} tickFormatter={(value: number) => `$${value}`} />
        <Tooltip cursor={{ fill: 'var(--muted)' }} labelFormatter={(month) => monthLabel(String(month))}
          formatter={(value, name, item) => [money(Math.round(Number(value) * 100), item.payload.currency), name === 'card' ? 'Credit card' : 'Manual']} />
        <Bar dataKey="card" stackId="spend" fill="var(--chart-1)" className="cursor-pointer" onClick={pick}>
          {rows.map((row) => <Cell key={row.month} fillOpacity={row.month === selected ? 1 : 0.45} />)}
        </Bar>
        <Bar dataKey="manual" stackId="spend" fill="var(--chart-3)" radius={[4, 4, 0, 0]} className="cursor-pointer" onClick={pick}>
          {rows.map((row) => <Cell key={row.month} fillOpacity={row.month === selected ? 1 : 0.45} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  </div>
}

/** A ring of category shares for one month; the legend beside it carries the numbers. */
export function CategoryDonut({ rows }: { rows: [string, number][] }) {
  const data = rows.filter(([, cents]) => cents > 0).map(([category, cents]) => ({ category, value: cents }))
  return <div className="mx-auto size-40 shrink-0" aria-hidden="true">
    <ResponsiveContainer>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="category" innerRadius="62%" outerRadius="100%" paddingAngle={data.length > 1 ? 2 : 0} stroke="none" animationDuration={400}>
          {data.map((row, index) => <Cell key={row.category} fill={categoryColors[index % categoryColors.length]} />)}
        </Pie>
      </PieChart>
    </ResponsiveContainer>
  </div>
}
