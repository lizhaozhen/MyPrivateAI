'use client'

import { useState, type FormEvent } from 'react'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { frequencyLabels, parseAmount, type ExpenseInput, type Frequency, type ManualExpense } from './expenseApi'

type Props = {
  expense?: ManualExpense
  categories: CategoryNames
  onSave: (expense: ExpenseInput) => Promise<void>
  onCancel: () => void
}

const field = 'mt-1 w-full rounded-lg border border-divider bg-white p-2 text-sm text-ink'

export function ExpenseForm({ expense, categories, onSave, onCancel }: Props) {
  const [frequency, setFrequency] = useState<Frequency>(expense?.frequency ?? 'once')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const amount = parseAmount(String(form.get('amount')))
    if (amount === null) return setError('Enter an amount greater than zero, such as 120 or 89.95.')
    const end = frequency === 'once' ? '' : String(form.get('end_date') ?? '')
    setBusy(true)
    setError('')
    try {
      await onSave({
        name: String(form.get('name')), amount_cents: amount, category: String(form.get('category')),
        frequency, start_date: String(form.get('start_date')), end_date: end || null,
      })
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not save the expense.')
      setBusy(false)
    }
  }

  return <form onSubmit={submit} aria-label={expense ? 'Edit expense' : 'Add expense'}
    className="mb-4 grid gap-3 rounded-lg border border-divider bg-[#f7f8f4] p-4 sm:grid-cols-2">
    <ExpenseFields expense={expense} categories={categories} frequency={frequency} onFrequency={setFrequency} />
    <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
      <button type="submit" disabled={busy} className="rounded bg-brand px-3 py-2 text-sm font-medium text-white disabled:opacity-50">
        {busy ? 'Saving…' : expense ? 'Save changes' : 'Add expense'}
      </button>
      <button type="button" onClick={onCancel} className="rounded border border-divider bg-white px-3 py-2 text-sm">Cancel</button>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    </div>
  </form>
}

function ExpenseFields({ expense, categories, frequency, onFrequency }: {
  expense?: ManualExpense; categories: CategoryNames; frequency: Frequency; onFrequency: (value: Frequency) => void
}) {
  const repeats = frequency !== 'once'
  return <>
    <label className="text-xs text-muted">Name
      <input name="name" required maxLength={120} defaultValue={expense?.name} placeholder="e.g. Car insurance" className={field} />
    </label>
    <label className="text-xs text-muted">Amount (AUD)
      <input name="amount" required inputMode="decimal" placeholder="0.00" className={field}
        defaultValue={expense ? (expense.amount_cents / 100).toFixed(2) : ''} />
    </label>
    <label className="text-xs text-muted">Category
      <select name="category" defaultValue={expense?.category ?? 'others'} className={field}>
        {Object.entries(categories).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
      </select>
    </label>
    <label className="text-xs text-muted">How often
      <select name="frequency" value={frequency} onChange={(event) => onFrequency(event.target.value as Frequency)} className={field}>
        {Object.entries(frequencyLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select>
    </label>
    <label className="text-xs text-muted">{repeats ? 'First payment date' : 'Date'}
      <input name="start_date" type="date" required min="2000-01-01" defaultValue={expense?.start_date} className={field} />
    </label>
    {repeats && <label className="text-xs text-muted">End date (optional)
      <input name="end_date" type="date" defaultValue={expense?.end_date ?? ''} className={field} />
    </label>}
  </>
}
