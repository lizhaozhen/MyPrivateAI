import type { ReactNode } from 'react'
import { Badge } from '@/components/ui/badge'
import { Card } from '@/components/ui/card'
import { Table, TableBody, TableCaption, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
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
  return <Card className="mt-5 gap-0 px-5" role="region" aria-label="Document analysis">
    <div className="flex flex-wrap items-center gap-2"><h2 className="text-lg font-semibold">{documentTypeLabels[kind]}</h2><Badge variant="secondary">AI draft</Badge></div>
    <p className="mt-1 break-all text-sm text-muted-foreground">{issuer ? `${issuer} · ` : ''}{result.document.filename}</p>
    {(kind === 'bill' || kind === 'credit_card_statement' || kind === 'invoice') && <BillDetails analysis={analysis} categories={result.category_names ?? categoryLabels} />}
  </Card>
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
    <p className="my-4 text-sm text-muted-foreground">Compare the amounts with your PDF before using them.</p>
    <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {fields.map(([label, value]) => value && <div key={label} className="rounded-lg border bg-muted/40 px-3 py-2.5">
        <dt className="text-xs text-muted-foreground">{label}</dt><dd className="mt-0.5 font-semibold tabular-nums">{value}</dd>
      </div>)}
    </dl>
    {difference !== null && <p className={`mt-4 text-sm ${difference ? 'text-destructive' : 'text-muted-foreground'}`}>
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
  return <Table className="mt-5 min-w-[600px]">
    <TableCaption className="mb-2 mt-0 caption-top text-left text-sm font-semibold text-foreground">{caption}</TableCaption>
    <TableHeader>
      <TableRow>{['Date', 'Description', 'Type', 'Category', 'Amount', 'Source'].map((label) => <TableHead key={label} scope="col" className={label === 'Amount' ? 'text-right' : ''}>{label}</TableHead>)}</TableRow>
    </TableHeader>
    <TableBody>
      {transactions.map((row, index) => <TableRow key={index}>
        <TableCell className="text-muted-foreground">{row.date ?? '—'}</TableCell>
        <TableCell className="font-medium">{row.description}</TableCell>
        <TableCell className="capitalize">{row.kind}</TableCell>
        <TableCell>{renderCategory?.(row) ?? (row.category ? (categories[row.category] ?? categories.others) : '—')}</TableCell>
        <TableCell className="text-right tabular-nums">{money(row.amount_cents, currency)}</TableCell>
        <TableCell><details>
          <summary className={row.source_matched ? 'cursor-pointer text-muted-foreground' : 'cursor-pointer text-destructive'}>
            Page {row.page_number}{row.source_matched ? '' : ' · Check source'}
          </summary>
          <p className="mt-1 max-w-64 whitespace-normal text-xs text-muted-foreground">{row.excerpt}</p>
        </details></TableCell>
      </TableRow>)}
    </TableBody>
  </Table>
}
