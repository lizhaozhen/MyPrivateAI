import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { ManualExpenses } from './ManualExpenses'
import { parseAmount, type ManualExpense } from './expenseApi'

const refresh = vi.fn()
vi.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }))

const categories = { transport: 'Transport & Vehicles', others: 'Others' }
const insurance: ManualExpense = {
  id: 'e1', name: 'Car insurance', amount_cents: 120000, currency: 'AUD', category: 'transport',
  frequency: 'yearly', start_date: '2026-07-01', end_date: null, monthly_equivalent_cents: 10000, next_date: '2027-07-01',
}

afterEach(() => { vi.unstubAllGlobals(); refresh.mockClear() })

test('lists expenses with their schedule and monthly equivalent', () => {
  render(<ManualExpenses expenses={[insurance]} categories={categories} />)
  expect(screen.getByText('Car insurance')).toBeTruthy()
  expect(screen.getByText('Transport & Vehicles')).toBeTruthy()
  expect(screen.getByText('Yearly')).toBeTruthy()
  expect(screen.getByText('Next 2027-07-01')).toBeTruthy()
  expect(screen.getByText('≈ AUD 100.00/mo')).toBeTruthy()
})

test('adds a one-off cash expense and refreshes the page data', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(insurance), { status: 201 }))
  vi.stubGlobal('fetch', fetchMock)
  render(<ManualExpenses expenses={[]} categories={categories} />)
  fireEvent.click(screen.getByRole('button', { name: 'Add expense' }))
  expect(screen.queryByLabelText('End date (optional)')).toBeNull()
  fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Haircut' } })
  fireEvent.change(screen.getByLabelText('Amount (AUD)'), { target: { value: '35.50' } })
  fireEvent.change(screen.getByLabelText('Date'), { target: { value: '2026-11-20' } })
  fireEvent.submit(screen.getByRole('form', { name: 'Add expense' }))
  await waitFor(() => expect(refresh).toHaveBeenCalled())
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('/api/finance/expenses')
  expect(JSON.parse(init.body)).toEqual({
    name: 'Haircut', amount_cents: 3550, category: 'others', frequency: 'once', start_date: '2026-11-20', end_date: null,
  })
})

test('repeating expenses ask for a first payment date and optional end date', () => {
  render(<ManualExpenses expenses={[]} categories={categories} />)
  fireEvent.click(screen.getByRole('button', { name: 'Add expense' }))
  fireEvent.change(screen.getByLabelText('How often'), { target: { value: 'half_yearly' } })
  expect(screen.getByLabelText('First payment date')).toBeTruthy()
  expect(screen.getByLabelText('End date (optional)')).toBeTruthy()
})

test('parses dollar amounts into cents', () => {
  expect(parseAmount('1,200.50')).toBe(120050)
  expect(parseAmount('$89.9')).toBe(8990)
  expect(parseAmount('0')).toBeNull()
  expect(parseAmount('12.345')).toBeNull()
})
