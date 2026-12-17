import { MonthlySpending } from '@/features/finance/MonthlySpending'
import type { FinanceData } from '@/features/finance/monthlySummary'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

async function loadSpending(): Promise<FinanceData | null> {
  try {
    const [summary, settings] = await Promise.all([
      loadFromBackend<FinanceData['summary']>('/api/finance/monthly-summary'),
      loadFromBackend<{ categories: FinanceData['categories'] }>('/api/bills/categories'),
    ])
    return { summary, categories: settings.categories }
  } catch {
    return null
  }
}

export default async function SpendingPage() {
  return <MonthlySpending initial={await loadSpending()} />
}
