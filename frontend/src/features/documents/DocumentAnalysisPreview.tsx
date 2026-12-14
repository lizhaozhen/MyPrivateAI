import type { ReactNode } from 'react'
import { documentTypeLabels, type AnalysisDraft, type DocumentAnalysis } from './documentAnalysis'

import { categoryLabels, type CategoryNames } from '@/features/billing/transactionCategories'

export function money(cents: number, currency: string | null) {
  const value = (cents / 100).toFixed(2)
  return currency ? `${currency} ${value}` : value
}

export function DocumentAnalysisPreview({ result }: { result: DocumentAnalysis }) {
  const { analysis } = result
  if (!analysis) return null
  const { kind, issuer } = analysis.summary
  return <section className="mt-5 rounded-xl border border-border bg-white p-5" aria-label="Document analysis">
    <h2 className="text-base font-semibold">{documentTypeLabels[kind]}</h2>
    <p className="mt-1 break-all text-xs text-muted-foreground">{issuer ? `${issuer} · ` : ''}{result.document.filename}</p>
    {(kind === 'bill' || kind === 'credit_card_statement' || kind === 'invoice') && <BillDetails analysis={analysis} categories={result.category_names ?? categoryLabels} />}
  </section>
}

function BillDetails({ analysis, categories }: { analysis: AnalysisDraft; categories: CategoryNames }) {
  const { summary, transactions, balance_difference_cents: difference } = analysis
  const { currency } = summary
  const fields = [
    ['Period', [summary.period_start, summary.period_end].filter(Boolean).join(' to ')],
    ['Due date', summary.due_date],
    ['Amount due', summary.amount_due_cents === null ? null : money(summary.amount_due_cents, currency)],
    ['Closing balance', summary.closing_balance_cents === null ? null : money(summary.closing_balance_cents, currency)],
    ['Minimum payment', summary.minimum_payment_cents === null ? null : money(summary.minimum_payment_cents, currency)],
  ]

  return <>
    <p className="my-3 text-sm text-muted-foreground">AI draft. Compare the amounts with your PDF before using them.</p>
    <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {fields.map(([label, value]) => value && <div key={label}>
        <dt className="text-xs text-muted-foreground">{label}</dt><dd className="text-sm font-medium">{value}</dd>
      </div>)}
    </dl>
    {difference !== null && <p className={`mt-4 text-sm ${difference ? 'text-red-700' : 'text-muted-foreground'}`}>
      {difference ? `Balance difference: ${money(difference, currency)}` : 'Extracted transactions match the statement balance.'}
    </p>}
    <TransactionPreview transactions={transactions} currency={currency} categories={categories} />
  </>
}

export function TransactionPreview({ transactions, currency, caption = 'Extracted transactions', renderCategory, categories = categoryLabels }: {
  transactions: AnalysisDraft['transactions']
  currency: string | null
  caption?: string
  categories?: CategoryNames
  renderCategory?: (row: AnalysisDraft['transactions'][number]) => ReactNode
}) {
  if (!transactions.length) return <p className="mt-4 text-sm text-muted-foreground">No transaction rows were extracted.</p>
  return <div className="mt-4 overflow-x-auto">
    <table className="w-full min-w-[600px] text-left text-xs">
      <caption className="mb-2 text-left text-sm font-semibold">{caption}</caption>
      <thead className="text-muted-foreground">
        <tr>{['Date', 'Description', 'Type', 'Category', 'Amount', 'Source'].map((label) => <th key={label} scope="col">{label}</th>)}</tr>
      </thead>
      <tbody>
        {transactions.map((row, index) => <tr key={index} className="border-t border-border">
          <td className="py-2 pr-2">{row.date ?? '—'}</td>
          <td className="pr-2">{row.description}</td>
          <td className="pr-2 capitalize">{row.kind}</td>
          <td className="pr-2">{renderCategory?.(row) ?? (row.category ? (categories[row.category] ?? categories.others) : '—')}</td>
          <td className="pr-2 tabular-nums">{money(row.amount_cents, currency)}</td>
          <td><details>
            <summary className={row.source_matched ? 'cursor-pointer' : 'cursor-pointer text-red-700'}>
              Page {row.page_number}{row.source_matched ? '' : ' · Check source'}
            </summary>
            <p className="mt-1 max-w-64 text-muted-foreground">{row.excerpt}</p>
          </details></td>
        </tr>)}
      </tbody>
    </table>
  </div>
}
