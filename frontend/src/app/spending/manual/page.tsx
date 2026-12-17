import { ManualExpenses } from '@/features/finance/ManualExpenses'
import type { ManualExpense } from '@/features/finance/expenseApi'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

async function loadExpenses() {
  try {
    const [expenses, settings] = await Promise.all([
      loadFromBackend<ManualExpense[]>('/api/finance/expenses'),
      loadFromBackend<{ categories: CategoryNames }>('/api/bills/categories'),
    ])
    return { expenses, categories: settings.categories }
  } catch {
    return null
  }
}

export default async function ManualExpensesPage() {
  const data = await loadExpenses()
  if (!data) return <p role="alert" className="py-8 text-sm text-destructive">Could not load manual expenses. Refresh to try again.</p>
  return <ManualExpenses expenses={data.expenses} categories={data.categories} />
}
