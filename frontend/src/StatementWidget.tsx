import type { ReactNode } from 'react'
import type { AnalysisDraft } from './documentAnalysis'
import { money } from './DocumentAnalysisPreview'
import { BillsTransactions, type SaveCategory } from './BillsTransactions'
import { type CategoryNames, type TransactionCategory } from './transactionCategories'

const titles = {
  statement: 'Statement summary',
  activity: 'Purchases by category',
  transactions: 'Transactions',
}
export type WidgetId = keyof typeof titles

export function StatementWidget({ id, analysis, editing, onSaveCategory, categories }: {
  id: WidgetId; analysis: AnalysisDraft; editing: boolean; onSaveCategory: SaveCategory; categories: CategoryNames
}) {
  const contents: Record<WidgetId, ReactNode> = {
    statement: <StatementSummary analysis={analysis} />,
    activity: <ActivitySummary analysis={analysis} categories={categories} />,
    transactions: <BillsTransactions transactions={analysis.transactions} currency={analysis.summary.currency} onSaveCategory={onSaveCategory} categories={categories} />,
  }
  return <article className="flex h-full min-h-0 flex-col overflow-hidden rounded-xl border border-divider bg-white">
    <h3 className={`flex shrink-0 items-center justify-between border-b border-divider px-4 py-3 text-sm font-semibold ${editing ? 'statement-widget-handle cursor-grab touch-none select-none bg-paper active:cursor-grabbing' : ''}`}>
      {titles[id]}
      {editing && <span aria-hidden="true" className="text-muted">⠿</span>}
    </h3>
    <div className="min-h-0 flex-1 overflow-auto p-4">{contents[id]}</div>
  </article>
}

function StatementSummary({ analysis }: { analysis: AnalysisDraft }) {
  const { summary, balance_difference_cents: difference } = analysis
  const amount = (cents: number | null) => cents === null ? '—' : money(cents, summary.currency)
  return <>
    <dl>
      <dt className="text-xs text-muted">Closing balance</dt>
      <dd className="mt-1 text-3xl font-semibold tabular-nums">{amount(summary.closing_balance_cents)}</dd>
      <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 border-t border-divider pt-3 text-sm">
        <div><dt className="text-xs text-muted">Minimum payment</dt><dd>{amount(summary.minimum_payment_cents)}</dd></div>
        <div><dt className="text-xs text-muted">Payment due</dt><dd>{summary.due_date ?? '—'}</dd></div>
      </div>
    </dl>
    <p className={`mt-3 text-xs ${difference ? 'text-red-700' : 'text-muted'}`}>
      {difference === null ? 'Balance check unavailable' : difference === 0
        ? 'Extracted totals match the statement balance' : `Balance difference: ${amount(difference)}`}
    </p>
  </>
}

function ActivitySummary({ analysis, categories }: { analysis: AnalysisDraft; categories: CategoryNames }) {
  const totals = new Map<TransactionCategory, number>()
  for (const transaction of analysis.transactions) {
    if (transaction.kind !== 'purchase') continue
    const category = transaction.category ?? 'others'
    totals.set(category, (totals.get(category) ?? 0) + transaction.amount_cents)
  }
  if (!totals.size) return <p className="text-sm text-muted">No purchases in this statement.</p>
  return <dl className="space-y-3 text-sm">
    {[...totals].sort((a, b) => b[1] - a[1]).map(([category, cents]) => <div key={category} className="flex justify-between gap-2">
      <dt>{categories[category] ?? categories.others}</dt>
      <dd className="font-medium tabular-nums">{money(cents, analysis.summary.currency)}</dd>
    </div>)}
  </dl>
}
