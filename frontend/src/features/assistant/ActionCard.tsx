'use client'

import Link from 'next/link'
import { useState } from 'react'
import { Check, X } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { money } from '@/features/documents/DocumentAnalysisPreview'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { frequencyLabels, type ExpenseInput } from '@/features/finance/expenseApi'
import { sectionPaths } from '@/lib/routes'
import { decideAction, type AssistantAction } from './assistantApi'

const statusText = { pending: 'Waiting for you', running: 'Saving…', confirmed: 'Saved', cancelled: 'Cancelled' }

export function ActionCard({ action: initial, categories, onChange }: {
  action: AssistantAction; categories: CategoryNames; onChange?: (action: AssistantAction) => void
}) {
  const [action, setAction] = useState(initial)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function decide(decision: 'confirm' | 'cancel') {
    setBusy(true)
    setError('')
    try {
      const updated = await decideAction(action.id, decision)
      setAction(updated)
      onChange?.(updated)
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not update this action.')
    } finally {
      setBusy(false)
    }
  }

  return <article className="mt-3 max-w-md rounded-lg border bg-background p-4 shadow-xs" aria-label="Proposed change">
    <div className="mb-3 flex items-center justify-between gap-2">
      <p className="text-sm font-semibold">Add manual expense</p>
      <Badge variant={action.status === 'confirmed' ? 'default' : 'outline'}>{statusText[action.status]}</Badge>
    </div>
    {action.tool === 'add_manual_expense'
      ? <ExpenseDetails expense={action.arguments as unknown as ExpenseInput} categories={categories} />
      : <p className="text-sm text-muted-foreground">{action.tool}</p>}
    {action.status === 'pending' && <div className="mt-4 flex gap-2">
      <Button size="sm" disabled={busy} onClick={() => decide('confirm')}><Check />Confirm</Button>
      <Button size="sm" variant="outline" disabled={busy} onClick={() => decide('cancel')}><X />Cancel</Button>
    </div>}
    {action.status === 'confirmed' && <Link href={sectionPaths.manual} className="mt-3 inline-block text-sm font-medium text-primary">View manual expenses</Link>}
    {error && <p role="alert" className="mt-2 text-sm text-destructive">{error}</p>}
  </article>
}

function ExpenseDetails({ expense, categories }: { expense: ExpenseInput; categories: CategoryNames }) {
  const rows: [string, string][] = [
    ['Name', expense.name],
    ['Amount', money(expense.amount_cents, 'AUD')],
    [expense.frequency === 'once' ? 'Date' : 'First payment', expense.start_date],
    ['How often', frequencyLabels[expense.frequency] ?? expense.frequency],
    ['Category', categories[expense.category] ?? expense.category],
  ]
  if (expense.end_date) rows.push(['Ends', expense.end_date])
  return <dl className="grid grid-cols-[7rem_1fr] gap-y-1.5 text-sm">
    {rows.map(([label, value]) => <div key={label} className="contents">
      <dt className="text-muted-foreground">{label}</dt><dd className="font-medium tabular-nums">{value}</dd>
    </div>)}
  </dl>
}
