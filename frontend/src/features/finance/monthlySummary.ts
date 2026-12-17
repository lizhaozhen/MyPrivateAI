import type { CategoryNames } from '@/features/billing/transactionCategories'

export type MonthSummary = {
  month: string
  currency: string | null
  spending_cents: number
  card_spending_cents: number
  manual_spending_cents: number
  fees_cents: number
  payments_cents: number
  categories: Record<string, number>
  card_categories?: Record<string, number>
  manual_categories?: Record<string, number>
  transaction_count: number
}

export type MonthlySummary = {
  months: MonthSummary[]
  undated_transactions: number
  duplicate_transactions: number
}

export type FinanceData = { summary: MonthlySummary; categories: CategoryNames }

export function monthLabel(month: string) {
  const [year, number] = month.split('-').map(Number)
  return new Date(Date.UTC(year, number - 1, 1))
    .toLocaleDateString('en-AU', { month: 'short', year: 'numeric', timeZone: 'UTC' })
}

export function averageSpending(months: MonthSummary[]) {
  if (!months.length) return 0
  return Math.round(months.reduce((total, month) => total + month.spending_cents, 0) / months.length)
}
