'use client'

import Link from 'next/link'
import { useState } from 'react'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import { sectionPaths } from '@/lib/routes'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { averageSpending, monthLabel, type FinanceData, type MonthSummary } from './monthlySummary'

export function MonthlySpending({ initial }: { initial: FinanceData | null }) {
  const months = [...(initial?.summary.months ?? [])].reverse()
  const [selected, setSelected] = useState(0)
  const active = months[selected] ?? months[0]
  return <section className="py-7 sm:py-9" aria-labelledby="monthly-spending-title">
    <h2 id="monthly-spending-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Monthly spending</h2>
    <p className="mb-5 mt-2 text-sm text-muted">Credit card statements plus the manual expenses below, using your categories and rules.</p>
    {active && initial ? <>
      <SpendingStats months={months} />
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <MonthList months={months} selected={months.indexOf(active)} onSelect={setSelected} />
        <MonthDetail month={active} categories={initial.categories} />
      </div>
      <DataNotes undated={initial.summary.undated_transactions} duplicates={initial.summary.duplicate_transactions} />
    </> : <EmptyState failed={initial === null} />}
  </section>
}

function SpendingStats({ months }: { months: MonthSummary[] }) {
  const currency = months[0].currency
  const stats = [
    ['Latest month', money(months[0].spending_cents, currency), monthLabel(months[0].month)],
    ['Monthly average', money(averageSpending(months), currency), `Across ${months.length} month${months.length === 1 ? '' : 's'}`],
    ['Fees and interest', money(months.reduce((total, month) => total + month.fees_cents, 0), currency), 'All months shown'],
  ]
  return <div className="grid gap-3 sm:grid-cols-3">
    {stats.map(([label, value, note]) => <article key={label} className="rounded-xl border border-divider bg-white p-4">
      <p className="m-0 text-xs text-muted">{label}</p>
      <strong className="my-2 block text-xl font-semibold tabular-nums">{value}</strong>
      <span className="text-[11px] text-muted">{note}</span>
    </article>)}
  </div>
}

function MonthList({ months, selected, onSelect }: {
  months: MonthSummary[]; selected: number; onSelect: (index: number) => void
}) {
  const largest = Math.max(...months.map((month) => month.spending_cents), 1)
  return <section className="rounded-xl border border-divider bg-white p-4" aria-labelledby="months-title">
    <h3 id="months-title" className="mb-3 text-sm font-semibold">Spending by month</h3>
    <ul className="space-y-1">
      {months.map((month, index) => <li key={`${month.month}-${month.currency}`}>
        <button type="button" aria-pressed={index === selected} onClick={() => onSelect(index)}
          className={`grid w-full grid-cols-[5.5rem_1fr_auto] items-center gap-3 rounded-lg px-2 py-2 text-left text-sm ${index === selected ? 'bg-[#eff4ed]' : 'hover:bg-[#f7f8f4]'}`}>
          <span>{monthLabel(month.month)}</span>
          <span className="h-2 rounded-full bg-[#e4ebe2]">
            <span className="block h-2 rounded-full bg-brand" style={{ width: `${Math.max(0, month.spending_cents) / largest * 100}%` }} />
          </span>
          <span className="font-medium tabular-nums">{money(month.spending_cents, month.currency)}</span>
        </button>
      </li>)}
    </ul>
  </section>
}

function MonthDetail({ month, categories }: { month: MonthSummary; categories: CategoryNames }) {
  const rows = Object.entries(month.categories).sort((a, b) => b[1] - a[1])
  return <section className="rounded-xl border border-divider bg-white p-4" aria-labelledby="month-detail-title">
    <h3 id="month-detail-title" className="mb-3 text-sm font-semibold">{monthLabel(month.month)} by category</h3>
    {rows.length ? <dl className="space-y-3 text-sm">
      {rows.map(([category, cents]) => <div key={category} className="flex justify-between gap-2">
        <dt>{categories[category] ?? categories.others ?? category}</dt>
        <dd className="font-medium tabular-nums">{money(cents, month.currency)}</dd>
      </div>)}
    </dl> : <p className="text-sm text-muted">No purchases this month.</p>}
    <p className="mt-4 border-t border-divider pt-3 text-xs text-muted">
      Credit card {money(month.card_spending_cents, month.currency)} · Manual {money(month.manual_spending_cents, month.currency)} · {month.transaction_count} {month.transaction_count === 1 ? 'payment' : 'payments'}
      <br />Card fees and interest {money(month.fees_cents, month.currency)} · Card repayments {money(month.payments_cents, month.currency)}
    </p>
  </section>
}

function DataNotes({ undated, duplicates }: { undated: number; duplicates: number }) {
  if (!undated && !duplicates) return null
  return <p className="mt-3 text-xs text-muted" role="note">
    {undated ? `${undated} transaction${undated === 1 ? ' has' : 's have'} no date and ${undated === 1 ? 'is' : 'are'} not counted. ` : ''}
    {duplicates ? `${duplicates} transaction${duplicates === 1 ? '' : 's'} repeated across overlapping statements counted once.` : ''}
  </p>
}

function EmptyState({ failed }: { failed: boolean }) {
  return <div className="rounded-xl border border-divider bg-white p-5">
    <p className="text-sm font-medium" role="status">{failed ? 'Could not load monthly spending.' : 'No spending yet'}</p>
    {failed
      ? <a href={sectionPaths.finance} className="mt-3 inline-block text-sm font-medium text-brand">Retry</a>
      : <>
        <p className="mt-2 text-sm text-muted">Analyse a credit card statement in Documents, or add a manual expense below, to see monthly totals here.</p>
        <Link href="/documents" className="mt-3 inline-block text-sm font-medium text-brand">Open Documents</Link>
      </>}
  </div>
}
