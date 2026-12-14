import { Card } from '@/components/ui/card'
import type { AnalysisDraft } from '@/features/documents/documentAnalysis'
import type { CategoryNames, TransactionCategory } from './transactionCategories'
import { money } from '@/features/documents/DocumentAnalysisPreview'

export function StatementOverview({ analysis, categories }: { analysis: AnalysisDraft; categories: CategoryNames }) {
  return <div className="grid gap-4 sm:grid-cols-2">
    <Card className="gap-3 px-5" role="region" aria-labelledby="statement-summary-title">
      <h3 id="statement-summary-title" className="font-semibold">Statement summary</h3>
      <StatementSummary analysis={analysis} />
    </Card>
    <Card className="gap-3 px-5" role="region" aria-labelledby="purchase-summary-title">
      <h3 id="purchase-summary-title" className="font-semibold">Purchases by category</h3>
      <ActivitySummary analysis={analysis} categories={categories} />
    </Card>
  </div>
}

function StatementSummary({ analysis }: { analysis: AnalysisDraft }) {
  const { summary, balance_difference_cents: difference } = analysis
  const amount = (cents: number | null) => cents === null ? '—' : money(cents, summary.currency)
  return <>
    <dl>
      <dt className="text-sm text-muted-foreground">Closing balance</dt>
      <dd className="mt-1 text-3xl font-semibold tabular-nums">{amount(summary.closing_balance_cents)}</dd>
      <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 border-t border-border pt-3 text-sm">
        <div><dt className="text-xs text-muted-foreground">Minimum payment</dt><dd>{amount(summary.minimum_payment_cents)}</dd></div>
        <div><dt className="text-xs text-muted-foreground">Payment due</dt><dd>{summary.due_date ?? '—'}</dd></div>
      </div>
    </dl>
    <p className={`mt-3 text-xs ${difference ? 'text-destructive' : 'text-muted-foreground'}`}>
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
  const largest = Math.max(...totals.values(), 1)
  return <dl className="space-y-3 text-sm">
    {[...totals].sort((a, b) => b[1] - a[1]).map(([category, cents]) => <div key={category} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1">
      <dt className="truncate">{categories[category] ?? categories.others}</dt>
      <dd className="font-medium tabular-nums">{money(cents, analysis.summary.currency)}</dd>
      <span className="col-span-2 h-1.5 rounded-full bg-muted" aria-hidden="true">
        <span className="block h-1.5 rounded-full bg-primary" style={{ width: `${Math.max(0, cents) / largest * 100}%` }} />
      </span>
    </div>)}
  </dl>
}
