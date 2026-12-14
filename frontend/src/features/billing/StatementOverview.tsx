import type { AnalysisDraft } from '@/features/documents/documentAnalysis'
import type { CategoryNames, TransactionCategory } from './transactionCategories'
import { money } from '@/features/documents/DocumentAnalysisPreview'

export function StatementOverview({ analysis, categories }: { analysis: AnalysisDraft; categories: CategoryNames }) {
  return <div className="grid gap-4 sm:grid-cols-2">
    <section className="rounded-xl border border-border bg-white p-4" aria-labelledby="statement-summary-title">
      <h3 id="statement-summary-title" className="mb-3 text-sm font-semibold">Statement summary</h3>
      <StatementSummary analysis={analysis} />
    </section>
    <section className="rounded-xl border border-border bg-white p-4" aria-labelledby="purchase-summary-title">
      <h3 id="purchase-summary-title" className="mb-3 text-sm font-semibold">Purchases by category</h3>
      <ActivitySummary analysis={analysis} categories={categories} />
    </section>
  </div>
}

function StatementSummary({ analysis }: { analysis: AnalysisDraft }) {
  const { summary, balance_difference_cents: difference } = analysis
  const amount = (cents: number | null) => cents === null ? '—' : money(cents, summary.currency)
  return <>
    <dl>
      <dt className="text-xs text-muted-foreground">Closing balance</dt>
      <dd className="mt-1 text-3xl font-semibold tabular-nums">{amount(summary.closing_balance_cents)}</dd>
      <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 border-t border-border pt-3 text-sm">
        <div><dt className="text-xs text-muted-foreground">Minimum payment</dt><dd>{amount(summary.minimum_payment_cents)}</dd></div>
        <div><dt className="text-xs text-muted-foreground">Payment due</dt><dd>{summary.due_date ?? '—'}</dd></div>
      </div>
    </dl>
    <p className={`mt-3 text-xs ${difference ? 'text-red-700' : 'text-muted-foreground'}`}>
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
  if (!totals.size) return <p className="text-sm text-muted-foreground">No purchases in this statement.</p>
  return <dl className="space-y-3 text-sm">
    {[...totals].sort((a, b) => b[1] - a[1]).map(([category, cents]) => <div key={category} className="flex justify-between gap-2">
      <dt>{categories[category] ?? categories.others}</dt>
      <dd className="font-medium tabular-nums">{money(cents, analysis.summary.currency)}</dd>
    </div>)}
  </dl>
}
