'use client'

import Link from 'next/link'
import { useState } from 'react'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import { sectionPaths } from '@/lib/routes'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { CategoryDonut, MonthlyBarChart, categoryColors } from './SpendingCharts'
import { averageSpending, monthLabel, type FinanceData, type MonthSummary } from './monthlySummary'
import { SpendingFilters } from './SpendingFilters'
import { allSpending, filterMonths, isFiltered } from './spendingFilter'

export function MonthlySpending({ initial }: { initial: FinanceData | null }) {
  const [filter, setFilter] = useState(allSpending)
  const months = filterMonths([...(initial?.summary.months ?? [])].reverse(), filter)
  const [selected, setSelected] = useState(months[0]?.month ?? '')
  const active = months.find((month) => month.month === selected) ?? months[0]
  return <section className="py-7 sm:py-9" aria-labelledby="monthly-spending-title">
    <h2 id="monthly-spending-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Monthly spending</h2>
    <p className="mb-5 mt-2 text-sm text-muted-foreground">Credit card statements plus manual expenses, using your categories and rules.</p>
    {active && initial ? <>
      <SpendingFilters filter={filter} categories={initial.categories} onChange={setFilter} />
      <SpendingStats months={months} />
      <div className="mt-4 grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3" aria-labelledby="months-title">
          <CardHeader><CardTitle id="months-title">Spending by month</CardTitle>
            <CardDescription>Credit card and manual expenses. Pick a month to see its categories.</CardDescription></CardHeader>
          <CardContent>
            <MonthlyBarChart months={months} selected={active.month} onSelect={setSelected} />
            <MonthPicker months={months} selected={active.month} onSelect={setSelected} />
          </CardContent>
        </Card>
        <MonthDetail month={active} categories={initial.categories} filtered={isFiltered(filter)} />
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
  return <div className="grid gap-4 sm:grid-cols-3">
    {stats.map(([label, value, note]) => <Card key={label} className="gap-1 px-5 py-5">
      <p className="m-0 text-sm text-muted-foreground">{label}</p>
      <strong className="block text-2xl font-semibold tabular-nums">{value}</strong>
      <span className="text-xs text-muted-foreground">{note}</span>
    </Card>)}
  </div>
}

function MonthPicker({ months, selected, onSelect }: { months: MonthSummary[]; selected: string; onSelect: (month: string) => void }) {
  return <div className="mt-4 flex flex-wrap gap-2">
    {months.map((month) => <Button key={`${month.month}-${month.currency}`} size="sm" variant={month.month === selected ? 'default' : 'outline'}
      aria-pressed={month.month === selected} onClick={() => onSelect(month.month)}>
      {monthLabel(month.month)}<span className="tabular-nums opacity-80">{money(month.spending_cents, month.currency)}</span>
    </Button>)}
  </div>
}

function MonthDetail({ month, categories, filtered }: { month: MonthSummary; categories: CategoryNames; filtered: boolean }) {
  const rows = Object.entries(month.categories).sort((a, b) => b[1] - a[1])
  const total = rows.reduce((sum, [, cents]) => sum + Math.max(0, cents), 0) || 1
  return <Card className="lg:col-span-2" role="region" aria-labelledby="month-detail-title">
    <CardHeader><CardTitle id="month-detail-title">{monthLabel(month.month)} by category</CardTitle>
      <CardDescription>{money(month.spending_cents, month.currency)}{filtered ? ' matching the filters'
        : ` across ${month.transaction_count} ${month.transaction_count === 1 ? 'payment' : 'payments'}`}</CardDescription></CardHeader>
    <CardContent className="flex-1">
      {rows.length ? <><CategoryDonut rows={rows} /><dl className="mt-5 space-y-2.5 text-sm">
        {rows.map(([category, cents], index) => <div key={category} className="flex items-center gap-2">
          <span className="size-2.5 shrink-0 rounded-full" style={{ background: categoryColors[index % categoryColors.length] }} />
          <dt className="flex-1 truncate">{categories[category] ?? categories.others ?? category}</dt>
          <span className="text-xs text-muted-foreground tabular-nums">{Math.round(Math.max(0, cents) / total * 100)}%</span>
          <dd className="w-24 text-right font-medium tabular-nums">{money(cents, month.currency)}</dd>
        </div>)}
      </dl></> : <p className="text-sm text-muted-foreground">No matching spending this month.</p>}
    </CardContent>
    <CardFooter className="block border-t text-xs text-muted-foreground">
      Credit card {money(month.card_spending_cents, month.currency)} · Manual {money(month.manual_spending_cents, month.currency)}
      <br />Card fees and interest {money(month.fees_cents, month.currency)} · Card repayments {money(month.payments_cents, month.currency)}
    </CardFooter>
  </Card>
}

function DataNotes({ undated, duplicates }: { undated: number; duplicates: number }) {
  if (!undated && !duplicates) return null
  return <p className="mt-3 text-xs text-muted-foreground" role="note">
    {undated ? `${undated} transaction${undated === 1 ? ' has' : 's have'} no date and ${undated === 1 ? 'is' : 'are'} not counted. ` : ''}
    {duplicates ? `${duplicates} transaction${duplicates === 1 ? '' : 's'} repeated across overlapping statements counted once.` : ''}
  </p>
}

function EmptyState({ failed }: { failed: boolean }) {
  return <Card className="gap-0 px-5">
    <p className="text-sm font-medium" role="status">{failed ? 'Could not load monthly spending.' : 'No spending yet'}</p>
    {failed
      ? <a href={sectionPaths.spending} className="mt-3 inline-block text-sm font-medium text-primary">Retry</a>
      : <>
        <p className="mt-2 text-sm text-muted-foreground">Analyse a credit card statement in Documents, or add a manual expense, to see monthly totals here.</p>
        <span className="mt-3 flex gap-4 text-sm font-medium">
          <Link href={sectionPaths.documents} className="text-primary">Open Documents</Link>
          <Link href={sectionPaths.manual} className="text-primary">Add a manual expense</Link>
        </span>
      </>}
  </Card>
}
