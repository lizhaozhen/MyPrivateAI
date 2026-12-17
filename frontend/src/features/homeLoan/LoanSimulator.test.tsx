import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { LoanSimulator } from './LoanSimulator'
import { timeUntil } from './SimulationResult'
import { parseTerms, type Simulation } from './simulationApi'

const simulation: Simulation = {
  points: [{ month: '2026-12', loan_cents: 600_000_00, offset_cents: 50_000_00 }],
  covered_month: '2039-03', paid_off_month: '2041-12', offset_empty_month: null,
  total_interest_cents: 250_000_00, interest_without_offset_cents: 400_000_00,
  loan_cents: 600_000_00, offset_cents: 50_000_00, monthly_spending_cents: 3_200_00, spending_months: 6,
}

afterEach(() => {
  vi.unstubAllGlobals()
  window.localStorage.clear()
})

test('parses the typed terms and leaves blank spending to the average', () => {
  expect(parseTerms({ rate: '6.1%', repayment: '$3,800', income: '9000', spending: '' })).toEqual({
    annual_rate_percent: 6.1, monthly_repayment_cents: 380_000, monthly_income_cents: 900_000, monthly_spending_cents: null,
  })
  expect(parseTerms({ rate: '6', repayment: '3800', income: '0', spending: '0' })).toMatchObject({ monthly_spending_cents: 0 })
  expect(parseTerms({ rate: '40', repayment: '3800', income: '0', spending: '' })).toMatch(/interest rate/)
  expect(parseTerms({ rate: '6', repayment: '0', income: '0', spending: '' })).toMatch(/repayment/)
})

test('counts the years and months until a projected month', () => {
  expect(timeUntil('2026-12', '2039-03')).toBe('12 years 3 months')
  expect(timeUntil('2026-12', '2027-01')).toBe('1 month')
  expect(timeUntil('2026-12', '2026-12')).toBe('now')
})

test('runs the simulation, remembers the inputs and shows the payoff', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(simulation), { status: 200 }))
  vi.stubGlobal('fetch', fetch)
  render(<LoanSimulator />)
  fireEvent.change(screen.getByLabelText('Interest rate (% a year)'), { target: { value: '6.1' } })
  fireEvent.change(screen.getByLabelText('Monthly repayment (AUD)'), { target: { value: '3800' } })
  fireEvent.change(screen.getByLabelText('Monthly take-home pay (AUD)'), { target: { value: '9000' } })
  fireEvent.click(screen.getByRole('button', { name: 'Simulate' }))
  expect((await screen.findByText('Loan paid off')).nextElementSibling?.textContent).toBe('Dec 2041 · in 15 years')
  expect(screen.getByText('Interest saved by the offset').nextElementSibling?.textContent).toBe('$150,000')
  expect(screen.getByText(/average of the last 6 complete months/)).toBeTruthy()
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toMatchObject({ monthly_repayment_cents: 380_000, monthly_spending_cents: null })
  expect(JSON.parse(window.localStorage.getItem('myprivateai.homeLoanTerms') ?? '{}').rate).toBe('6.1')
})

test('shows why the inputs cannot be simulated', () => {
  render(<LoanSimulator />)
  fireEvent.click(screen.getByRole('button', { name: 'Simulate' }))
  expect(screen.getByRole('alert').textContent).toMatch(/interest rate/)
})
