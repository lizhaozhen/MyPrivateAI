import type { MonthSummary } from './monthlySummary'

export type SpendingSource = 'all' | 'card' | 'manual'

/** Months is how many of the latest months to show (0 for all); category is a category ID, or empty for all. */
export type SpendingFilter = { months: number; source: SpendingSource; category: string }

export const allSpending: SpendingFilter = { months: 0, source: 'all', category: '' }

export const isFiltered = (filter: SpendingFilter) => filter.source !== 'all' || filter.category !== ''

function pick(categories: Record<string, number> | undefined, category: string) {
  const rows = Object.entries(categories ?? {})
  return Object.fromEntries(category ? rows.filter(([id]) => id === category) : rows)
}

const total = (categories: Record<string, number>) => Object.values(categories).reduce((sum, cents) => sum + cents, 0)

function filterMonth(month: MonthSummary, filter: SpendingFilter): MonthSummary {
  const card = filter.source === 'manual' ? {} : pick(month.card_categories, filter.category)
  const manual = filter.source === 'card' ? {} : pick(month.manual_categories, filter.category)
  const categories = { ...card }
  for (const [id, cents] of Object.entries(manual)) categories[id] = (categories[id] ?? 0) + cents
  return {
    ...month, categories, card_categories: card, manual_categories: manual,
    card_spending_cents: total(card), manual_spending_cents: total(manual), spending_cents: total(categories),
  }
}

/** Keep the latest months and narrow each month's totals to one source and category; months are newest first. */
export function filterMonths(months: MonthSummary[], filter: SpendingFilter): MonthSummary[] {
  const kept = filter.months ? new Set([...new Set(months.map((month) => month.month))].slice(0, filter.months)) : null
  const inRange = kept ? months.filter((month) => kept.has(month.month)) : months
  return isFiltered(filter) ? inRange.map((month) => filterMonth(month, filter)) : inRange
}
