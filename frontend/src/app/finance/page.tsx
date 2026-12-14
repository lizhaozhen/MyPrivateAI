import { MonthlySpending } from '@/features/finance/MonthlySpending'
import type { FinanceData } from '@/features/finance/monthlySummary'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

async function loadFinance(): Promise<FinanceData | null> {
  try {
    const [summary, settings] = await Promise.all([
      loadFromBackend<FinanceData['summary']>('/api/bills/monthly-summary'),
      loadFromBackend<{ categories: FinanceData['categories'] }>('/api/bills/categories'),
    ])
    return { summary, categories: settings.categories }
  } catch {
    return null
  }
}

export default async function FinancePage() {
  return <MonthlySpending initial={await loadFinance()} />
}
