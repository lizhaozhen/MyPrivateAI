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
  return <nav aria-label="Transaction view" className="flex gap-2">
    {views.map(({ id, label }) => {
      const query = new URLSearchParams({ view: id, statement: statementId })
      return <a key={id} href={`${sectionPaths.billing}?${query}#transactions-title`}
        aria-current={view === id ? 'page' : undefined}
        className={`rounded-md border border-border px-2 py-1 text-xs ${view === id ? 'bg-muted font-semibold text-primary' : 'text-muted-foreground'}`}>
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
    {error && <p className="mt-2 text-xs text-red-700" role="alert">{error}</p>}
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
  return <div className="mt-4 overflow-x-auto">
    <table className="w-full min-w-[520px] text-left text-xs">
      <caption className="sr-only">Extracted transactions</caption>
      <thead className="text-muted-foreground">
        <tr>
          <th scope="col" className="py-2 pr-3">Date</th>
          <th scope="col" className="pr-3">Description</th>
          <th scope="col" className="pr-3">Category</th>
          <th scope="col" className="text-right">Amount</th>
        </tr>
      </thead>
      {groups.map(({ key, label, rows }) => <tbody key={key}>
        {label && <tr className="border-t border-border bg-muted">
          <th scope="rowgroup" colSpan={4} className="px-2 py-2 font-semibold">{label}</th>
        </tr>}
        {rows.map((row, index) => <tr key={index} className="border-t border-border">
          <td className="whitespace-nowrap py-2 pr-3">{row.date ?? '—'}</td>
          <td className="pr-3">{row.description}</td>
          <td className="pr-3">{renderCategory(row) ?? (row.category ? (categories[row.category] ?? categories.others) : '—')}</td>
          <td className="whitespace-nowrap text-right tabular-nums">{money(row.amount_cents, currency)}</td>
        </tr>)}
        {label && <tr className="border-t border-border bg-muted font-semibold">
          <th scope="row" colSpan={3} className="px-2 py-2">Total</th>
          <td className="whitespace-nowrap text-right tabular-nums">
            {money(rows.reduce((sum, row) => sum + row.amount_cents, 0), currency)}
          </td>
        </tr>}
      </tbody>)}
    </table>
  </div>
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
  return <select aria-label={`Category for ${row.description}`} value={row.category ?? 'others'}
    disabled={busy} onChange={(event) => onChange(event.target.value as TransactionCategory)}
    className="max-w-48 rounded-md border border-border bg-white px-1 py-1 text-xs text-foreground disabled:opacity-50">
    {Object.entries(categories).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
  </select>
}
