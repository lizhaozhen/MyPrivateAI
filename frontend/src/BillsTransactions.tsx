import { useState } from 'react'
import { TransactionPreview } from './DocumentAnalysisPreview'
import type { AnalysisDraft } from './documentAnalysis'
import type { TransactionView } from './billsData'
import { sectionPaths } from './routes'
import { type CategoryNames, type TransactionCategory } from './transactionCategories'

type Rows = AnalysisDraft['transactions']
export type SaveCategory = (index: number, row: Rows[number], category: TransactionCategory) => Promise<void>

const views: { id: TransactionView; label: string }[] = [
  { id: 'time', label: 'By time' },
  { id: 'category', label: 'By category' },
]

function groupByCategory(rows: Rows, categories: CategoryNames) {
  const groups = new Map<string, Rows>()
  for (const row of rows) {
    const label = row.category ? (categories[row.category] ?? categories.others)
      : row.kind === 'payment' ? 'Repayments' : 'Other activity'
    const group = groups.get(label) ?? []
    group.push(row)
    groups.set(label, group)
  }
  return [...groups].sort(([a], [b]) => a.localeCompare(b))
}

function TransactionViewLinks({ view, statementId }: { view: TransactionView; statementId: string }) {
  return <nav aria-label="Transaction view" className="flex gap-2">
    {views.map(({ id, label }) => {
      const query = new URLSearchParams({ view: id, statement: statementId })
      return <a key={id} href={`${sectionPaths.billing}?${query}#transactions-title`}
        aria-current={view === id ? 'page' : undefined}
        className={`rounded-md border border-divider px-2 py-1 text-xs ${view === id ? 'bg-paper font-semibold text-brand' : 'text-muted'}`}>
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
    {view === 'time' || !rows.length
      ? <TransactionPreview transactions={rows} currency={currency} renderCategory={renderCategory} categories={categories} />
      : groupByCategory(rows, categories).map(([label, group]) =>
        <TransactionPreview key={label} caption={label} transactions={group} currency={currency} renderCategory={renderCategory} categories={categories} />)}
  </>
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
    className="max-w-48 rounded-md border border-divider bg-white px-1 py-1 text-xs text-ink disabled:opacity-50">
    {Object.entries(categories).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
  </select>
}
