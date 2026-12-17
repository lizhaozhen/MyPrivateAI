'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { Plus } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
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

  return <section className="py-7 sm:py-9" aria-labelledby="manual-expenses-title">
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 id="manual-expenses-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Manual expenses</h2>
        <p className="mt-1 text-sm text-muted-foreground">Cash, transfers and bills that are not on a credit card. Regular expenses ≈ {money(regular, 'AUD')} a month.</p>
      </div>
      {editing === null && <Button type="button" onClick={() => setEditing('new')}><Plus />Add expense</Button>}
    </div>
    <Card className="mt-4 gap-0 px-4 py-2">
      {editing === 'new' && <ExpenseForm categories={categories} onSave={save} onCancel={() => setEditing(null)} />}
      {error && <p role="alert" className="my-3 text-sm text-destructive">{error}</p>}
      {expenses.length ? <ExpenseTable expenses={expenses} categories={categories} editing={editing}
        onEdit={setEditing} onRemove={remove} onSave={save} /> : <p className="py-4 text-sm text-muted-foreground">No manual expenses yet.</p>}
    </Card>
  </section>
}

function ExpenseTable({ expenses, categories, editing, onEdit, onRemove, onSave }: {
  expenses: ManualExpense[]; categories: CategoryNames; editing: Editing
  onEdit: (id: Editing) => void; onRemove: (expense: ManualExpense) => void; onSave: (input: ExpenseInput) => Promise<void>
}) {
  return <ul className="divide-y">
    {expenses.map((expense) => <li key={expense.id} className="py-3">
      {editing === expense.id
        ? <ExpenseForm expense={expense} categories={categories} onSave={onSave} onCancel={() => onEdit(null)} />
        : <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <span className="min-w-[10rem] flex-1 font-medium">{expense.name}
            <span className="mt-1 flex flex-wrap gap-1.5 font-normal">
              <Badge variant="secondary">{categories[expense.category] ?? categories.others}</Badge>
              <Badge variant="outline">{frequencyLabels[expense.frequency]}</Badge>
            </span>
          </span>
          <span className="w-28 text-xs text-muted-foreground">{expense.frequency === 'once' ? expense.start_date : expense.next_date ? `Next ${expense.next_date}` : 'Ended'}</span>
          <span className="w-28 text-right font-medium tabular-nums">{money(expense.amount_cents, expense.currency)}
            {expense.frequency !== 'once' && <span className="block text-xs font-normal text-muted-foreground">≈ {money(expense.monthly_equivalent_cents, expense.currency)}/mo</span>}
          </span>
          <span className="flex gap-1">
            <Button type="button" variant="ghost" size="sm" onClick={() => onEdit(expense.id)} disabled={editing !== null}>Edit</Button>
            <Button type="button" variant="ghost" size="sm" className="text-destructive hover:text-destructive" onClick={() => onRemove(expense)} disabled={editing !== null}>Delete</Button>
          </span>
        </div>}
    </li>)}
  </ul>
}
