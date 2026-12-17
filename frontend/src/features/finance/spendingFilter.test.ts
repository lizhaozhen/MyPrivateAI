import { expect, test } from 'vitest'

import type { MonthSummary } from './monthlySummary'
import { allSpending, filterMonths } from './spendingFilter'

function month(name: string): MonthSummary {
  return {
    month: name, currency: 'AUD', spending_cents: 9000, card_spending_cents: 6000, manual_spending_cents: 3000,
    fees_cents: 0, payments_cents: 0, transaction_count: 3,
    categories: { groceries: 5000, transport: 4000 },
    card_categories: { groceries: 5000, transport: 1000 }, manual_categories: { transport: 3000 },
  }
}

const months = [month('2026-12'), month('2026-11'), month('2026-10')]

test('without filters the months are unchanged', () => {
  expect(filterMonths(months, allSpending)).toBe(months)
})

test('keeps only the latest months', () => {
  expect(filterMonths(months, { ...allSpending, months: 2 }).map((item) => item.month)).toEqual(['2026-12', '2026-11'])
})

test('narrows totals to one source and category', () => {
  const [manualOnly] = filterMonths(months, { ...allSpending, source: 'manual' })
  expect(manualOnly.spending_cents).toBe(3000)
  expect(manualOnly.card_spending_cents).toBe(0)
  const [transport] = filterMonths(months, { ...allSpending, category: 'transport' })
  expect(transport.categories).toEqual({ transport: 4000 })
  expect([transport.card_spending_cents, transport.manual_spending_cents]).toEqual([1000, 3000])
})
