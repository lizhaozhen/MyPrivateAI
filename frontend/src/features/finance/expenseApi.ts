import { apiErrorMessage } from '@/lib/apiErrors'

export type Frequency = 'once' | 'weekly' | 'fortnightly' | 'monthly' | 'quarterly' | 'half_yearly' | 'yearly'

export const frequencyLabels: Record<Frequency, string> = {
  once: 'One time only',
  weekly: 'Weekly',
  fortnightly: 'Every two weeks',
  monthly: 'Monthly',
  quarterly: 'Quarterly',
  half_yearly: 'Twice a year',
  yearly: 'Yearly',
}

export type ExpenseInput = {
  name: string
  amount_cents: number
  category: string
  frequency: Frequency
  start_date: string
  end_date: string | null
}

export type ManualExpense = ExpenseInput & {
  id: string
  currency: string
  monthly_equivalent_cents: number
  next_date: string | null
}

export async function saveExpense(expense: ExpenseInput, id?: string): Promise<ManualExpense> {
  const response = await fetch(id ? `/api/finance/expenses/${id}` : '/api/finance/expenses', {
    method: id ? 'PUT' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(expense),
  })
  if (!response.ok) throw new Error(await apiErrorMessage(response, 'Could not save the expense.'))
  return response.json() as Promise<ManualExpense>
}

export async function deleteExpense(id: string): Promise<void> {
  const response = await fetch(`/api/finance/expenses/${id}`, { method: 'DELETE' })
  if (!response.ok) throw new Error(await apiErrorMessage(response, 'Could not delete the expense.'))
}

/** Parse a dollar amount such as "1,200.50" into cents, or null when it is not a positive amount. */
export function parseAmount(value: string): number | null {
  const cleaned = value.replace(/[$,\s]/g, '')
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null
  const cents = Math.round(Number(cleaned) * 100)
  return cents > 0 ? cents : null
}
