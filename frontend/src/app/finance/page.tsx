import { MonthlySpending } from '@/features/finance/MonthlySpending'
import { ManualExpenses } from '@/features/finance/ManualExpenses'
import type { FinanceData } from '@/features/finance/monthlySummary'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

async function loadFinance(): Promise<FinanceData | null> {
  try {
    const [summary, settings, expenses] = await Promise.all([
      loadFromBackend<FinanceData['summary']>('/api/finance/monthly-summary'),
      loadFromBackend<{ categories: FinanceData['categories'] }>('/api/bills/categories'),
      loadFromBackend<FinanceData['expenses']>('/api/finance/expenses'),
    ])
    return { summary, categories: settings.categories, expenses }
  } catch {
    return null
  }
}

export default async function FinancePage() {
  const data = await loadFinance()
  return <>
    <MonthlySpending initial={data} />
    {data && <ManualExpenses expenses={data.expenses} categories={data.categories} />}
  </>
}
