import { fireEvent, render, screen, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { MonthlySpending } from './MonthlySpending'
import type { FinanceData, MonthSummary } from './monthlySummary'

vi.mock('next/link', () => ({ default: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a> }))

function month(overrides: Partial<MonthSummary>): MonthSummary {
  return {
    month: '2026-11', currency: 'AUD', spending_cents: 5770, card_spending_cents: 5770, manual_spending_cents: 0, fees_cents: 0, payments_cents: 20000,
    categories: { groceries: 4520, transport: 1250 }, card_categories: { groceries: 4520, transport: 1250 }, manual_categories: {},
    transaction_count: 3, ...overrides,
  }
}

const data: FinanceData = {
  summary: {
    months: [month({ month: '2026-10', spending_cents: 3000, categories: { eating_out: 3000 }, card_categories: { eating_out: 3000 } }), month({})],
    undated_transactions: 1, duplicate_transactions: 0,
  },
  categories: { groceries: 'Groceries', transport: 'Transport & Vehicles', eating_out: 'Eating Out', others: 'Others' },
}

test('shows the latest month first with its categories and the average', () => {
  render(<MonthlySpending initial={data} />)
  expect(screen.getByText('Latest month').nextElementSibling).toHaveProperty('textContent', 'AUD 57.70')
  expect(screen.getByText('Monthly average').nextElementSibling).toHaveProperty('textContent', 'AUD 43.85')
  const detail = screen.getByRole('region', { name: /by category/ })
  expect(within(detail).getByText('Groceries')).toBeTruthy()
  expect(screen.getByRole('note').textContent).toContain('1 transaction has no date')
})

test('selecting another month shows its categories', () => {
  render(<MonthlySpending initial={data} />)
  fireEvent.click(screen.getByRole('button', { name: /Oct 2026/ }))
  const detail = screen.getByRole('region', { name: /by category/ })
  expect(within(detail).getByText('Eating Out')).toBeTruthy()
  expect(within(detail).queryByText('Groceries')).toBeNull()
})

test('filtering by category narrows the month totals', () => {
  render(<MonthlySpending initial={data} />)
  fireEvent.change(screen.getByLabelText('Category'), { target: { value: 'transport' } })
  expect(screen.getByText('Latest month').nextElementSibling).toHaveProperty('textContent', 'AUD 12.50')
  const detail = screen.getByRole('region', { name: /by category/ })
  expect(within(detail).queryByText('Groceries')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(screen.getByText('Latest month').nextElementSibling).toHaveProperty('textContent', 'AUD 57.70')
})

test('explains how to add data when there are no statements', () => {
  render(<MonthlySpending initial={{ ...data, summary: { months: [], undated_transactions: 0, duplicate_transactions: 0 } }} />)
  expect(screen.getByRole('status').textContent).toBe('No spending yet')
})
