'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { ExpenseForm } from './ExpenseForm'
import { deleteExpense, frequencyLabels, saveExpense, type ExpenseInput, type ManualExpense } from './expenseApi'

type Editing = 'new' | string | null

export function ManualExpenses({ expenses, categories }: { expenses: ManualExpense[]; categories: CategoryNames }) {
  const router = useRouter()
  const [editing, setEditing] = useState<Editing>(null)
  const [error, setError] = useState('')
  const regular = expenses.reduce((total, expense) => total + expense.monthly_equivalent_cents, 0)

  async function save(input: ExpenseInput) {
    await saveExpense(input, editing === 'new' || editing === null ? undefined : editing)
    setEditing(null)
    router.refresh()
  }

  async function remove(expense: ManualExpense) {
    if (!window.confirm(`Delete ${expense.name}? This cannot be undone.`)) return
    setError('')
    try {
      await deleteExpense(expense.id)
      router.refresh()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not delete the expense.')
    }
  }

  return <section className="pb-9" aria-labelledby="manual-expenses-title">
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 id="manual-expenses-title" className="text-xl font-semibold tracking-tight">Manual expenses</h2>
        <p className="mt-1 text-sm text-muted">Cash, transfers and bills that are not on a credit card. Regular expenses ≈ {money(regular, 'AUD')} a month.</p>
      </div>
      {editing === null && <button type="button" onClick={() => setEditing('new')}
        className="rounded bg-brand px-3 py-2 text-sm font-medium text-white">Add expense</button>}
    </div>
    <div className="mt-4 rounded-xl border border-divider bg-white p-4">
      {editing === 'new' && <ExpenseForm categories={categories} onSave={save} onCancel={() => setEditing(null)} />}
      {error && <p role="alert" className="mb-3 text-sm text-red-700">{error}</p>}
      {expenses.length ? <ExpenseTable expenses={expenses} categories={categories} editing={editing}
        onEdit={setEditing} onRemove={remove} onSave={save} /> : <p className="text-sm text-muted">No manual expenses yet.</p>}
    </div>
  </section>
}

function ExpenseTable({ expenses, categories, editing, onEdit, onRemove, onSave }: {
  expenses: ManualExpense[]; categories: CategoryNames; editing: Editing
  onEdit: (id: Editing) => void; onRemove: (expense: ManualExpense) => void; onSave: (input: ExpenseInput) => Promise<void>
}) {
  return <ul className="divide-y divide-divider">
    {expenses.map((expense) => <li key={expense.id} className="py-3">
      {editing === expense.id
        ? <ExpenseForm expense={expense} categories={categories} onSave={onSave} onCancel={() => onEdit(null)} />
        : <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
          <span className="min-w-[10rem] flex-1 font-medium">{expense.name}
            <span className="block text-xs font-normal text-muted">{categories[expense.category] ?? categories.others} · {frequencyLabels[expense.frequency]}</span>
          </span>
          <span className="w-28 text-xs text-muted">{expense.frequency === 'once' ? expense.start_date : expense.next_date ? `Next ${expense.next_date}` : 'Ended'}</span>
          <span className="w-28 text-right tabular-nums">{money(expense.amount_cents, expense.currency)}
            {expense.frequency !== 'once' && <span className="block text-xs text-muted">≈ {money(expense.monthly_equivalent_cents, expense.currency)}/mo</span>}
          </span>
          <span className="flex gap-2">
            <button type="button" onClick={() => onEdit(expense.id)} disabled={editing !== null} className="text-xs text-brand disabled:opacity-40">Edit</button>
            <button type="button" onClick={() => onRemove(expense)} disabled={editing !== null} className="text-xs text-red-700 disabled:opacity-40">Delete</button>
          </span>
        </div>}
    </li>)}
  </ul>
}
