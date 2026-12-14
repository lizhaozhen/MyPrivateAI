import { NativeSelect } from '@/components/ui/native-select'
import { Table, TableBody, TableCaption, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { cn } from '@/lib/utils'
import { useState, type ReactNode } from 'react'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import type { AnalysisDraft } from '@/features/documents/documentAnalysis'
import type { TransactionView } from './billsData'
import { sectionPaths } from '@/lib/routes'
import { type CategoryNames, type TransactionCategory } from './transactionCategories'

type Rows = AnalysisDraft['transactions']
type Group = { key: string; label?: string; rows: Rows }
export type SaveCategory = (index: number, row: Rows[number], category: TransactionCategory) => Promise<void>

const views: { id: TransactionView; label: string }[] = [
  { id: 'time', label: 'By time' },
  { id: 'category', label: 'By category' },
]

function groupByCategory(rows: Rows, categories: CategoryNames): Group[] {
  const groups = new Map<string, Group & { label: string }>()
  for (const row of rows) {
    const category = row.category && (Object.hasOwn(categories, row.category) ? row.category : 'others')
    const activity = row.kind === 'payment' ? 'Repayments' : 'Other activity'
    const key = category ? `category:${category}` : activity
    const label = category ? categories[category] : activity
    const group = groups.get(key) ?? { key, label, rows: [] }
    group.rows.push(row)
    groups.set(key, group)
  }
  return [...groups.values()].sort((a, b) => a.label.localeCompare(b.label))
}

function TransactionViewLinks({ view, statementId }: { view: TransactionView; statementId: string }) {
  return <nav aria-label="Transaction view" className="inline-flex w-fit gap-1 rounded-lg bg-muted p-1">
    {views.map(({ id, label }) => {
      const query = new URLSearchParams({ view: id, statement: statementId })
      return <a key={id} href={`${sectionPaths.billing}?${query}#transactions-title`}
        aria-current={view === id ? 'page' : undefined}
        className={cn('rounded-md px-3 py-1.5 text-sm font-medium transition-colors', view === id ? 'bg-background text-foreground shadow-xs' : 'text-muted-foreground hover:text-foreground')}>
        {label}
      </a>
    })}
  </nav>
}

export function BillsTransactions({ transactions, currency, onSaveCategory, categories, statementId, view }: {
  statementId: string
  view: TransactionView
  transactions: Rows
  currency: string | null
  onSaveCategory: SaveCategory
  categories: CategoryNames
}) {
  const { save, pending, error } = useCategorySave(onSaveCategory)
  const renderCategory = (row: Rows[number]) => row.kind === 'purchase' || row.kind === 'refund'
    ? <CategorySelect categories={categories} row={row} busy={pending} onChange={(category) => save(transactions.indexOf(row), row, category)} />
    : undefined
  const rows = [...transactions].sort((a, b) => (b.date ?? '').localeCompare(a.date ?? ''))

  return <>
    <TransactionViewLinks view={view} statementId={statementId} />
    {error && <p className="mt-2 text-xs text-destructive" role="alert">{error}</p>}
    {rows.length > 0
      ? <StatementTransactionsTable groups={view === 'category' ? groupByCategory(rows, categories) : [{ key: 'all-transactions', rows }]}
        currency={currency} renderCategory={renderCategory} categories={categories} />
      : <p className="mt-4 text-sm text-muted-foreground">No transaction rows were extracted.</p>}
  </>
}


function StatementTransactionsTable({ groups, currency, renderCategory, categories }: {
  groups: Group[]
  currency: string | null
  renderCategory: (row: Rows[number]) => ReactNode
  categories: CategoryNames
}) {
  return <Table className="min-w-[520px]">
    <TableCaption className="sr-only">Extracted transactions</TableCaption>
    <TableHeader>
      <TableRow>
        <TableHead scope="col">Date</TableHead><TableHead scope="col">Description</TableHead>
        <TableHead scope="col">Category</TableHead><TableHead scope="col" className="text-right">Amount</TableHead>
      </TableRow>
    </TableHeader>
    {groups.map(({ key, label, rows }) => <TableBody key={key}>
      {label && <TableRow className="bg-muted/60 hover:bg-muted/60">
        <th scope="rowgroup" colSpan={4} className="px-2 py-2 text-left font-semibold">{label}</th>
      </TableRow>}
      {rows.map((row, index) => <TableRow key={index}>
        <TableCell className="text-muted-foreground">{row.date ?? '—'}</TableCell>
        <TableCell className="font-medium">{row.description}</TableCell>
        <TableCell>{renderCategory(row) ?? (row.category ? (categories[row.category] ?? categories.others) : '—')}</TableCell>
        <TableCell className="text-right tabular-nums">{money(row.amount_cents, currency)}</TableCell>
      </TableRow>)}
      {label && <TableRow className="font-semibold hover:bg-transparent">
        <th scope="row" colSpan={3} className="px-2 py-2 text-left">Total</th>
        <TableCell className="text-right tabular-nums">{money(rows.reduce((sum, row) => sum + row.amount_cents, 0), currency)}</TableCell>
      </TableRow>}
    </TableBody>)}
  </Table>
}

function useCategorySave(onSave: SaveCategory) {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  async function save(...args: Parameters<SaveCategory>) {
    setPending(true)
    setError('')
    try {
      await onSave(...args)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not save the category.')
    } finally {
      setPending(false)
    }
  }
  return { save, pending, error }
}

function CategorySelect({ row, busy, onChange, categories }: {
  row: Rows[number]
  busy: boolean
  categories: CategoryNames
  onChange: (category: TransactionCategory) => void
}) {
  return <NativeSelect aria-label={`Category for ${row.description}`} value={row.category ?? 'others'}
    disabled={busy} onChange={(event) => onChange(event.target.value as TransactionCategory)} className="h-8 max-w-48 px-2 text-xs">
    {Object.entries(categories).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
  </NativeSelect>
}
