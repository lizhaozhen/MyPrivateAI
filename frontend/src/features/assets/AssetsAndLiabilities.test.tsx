import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { AssetsAndLiabilities } from './AssetsAndLiabilities'
import { parseBalance, type Account, type NetWorth } from './accountApi'

const refresh = vi.fn()
vi.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }))

const offset: Account = {
  id: 'a1', name: 'Offset', side: 'asset', kind: 'offset', currency: 'AUD', balance_cents: 5_600_000, as_of: '2026-12-01',
  history: [{ as_of: '2026-10-15', amount_cents: 5_000_000 }, { as_of: '2026-12-01', amount_cents: 5_600_000 }],
}
const netWorth: NetWorth = {
  currency: 'AUD', assets_cents: 5_600_000, liabilities_cents: 0, net_worth_cents: 5_600_000,
  months: [{ month: '2026-12', assets_cents: 5_600_000, liabilities_cents: 0, net_worth_cents: 5_600_000 }],
}

afterEach(() => { vi.unstubAllGlobals(); refresh.mockClear() })

test('shows totals, accounts by side and an empty liabilities list', () => {
  render(<AssetsAndLiabilities data={{ accounts: [offset], netWorth }} />)
  const assets = screen.getByRole('region', { name: 'Assets' })
  expect(within(assets).getByText('Offset account')).toBeTruthy()
  expect(within(assets).getByText('as of 2026-12-01')).toBeTruthy()
  expect(screen.getAllByText('$56,000').length).toBeGreaterThan(1)
  expect(screen.getByText('No liabilities yet.')).toBeTruthy()
})

test('adds a mortgage with its opening balance', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(offset), { status: 201 }))
  vi.stubGlobal('fetch', fetchMock)
  render(<AssetsAndLiabilities data={{ accounts: [], netWorth }} />)
  fireEvent.click(screen.getByRole('button', { name: 'Add liability' }))
  const form = screen.getByRole('form', { name: 'Add liability' })
  fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Home loan' } })
  fireEvent.change(within(form).getByLabelText('Amount owed (AUD)'), { target: { value: '600,000' } })
  fireEvent.change(within(form).getByLabelText('As of'), { target: { value: '2026-11-01' } })
  fireEvent.submit(form)
  await waitFor(() => expect(refresh).toHaveBeenCalled())
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('/api/finance/accounts')
  expect(JSON.parse(init.body)).toEqual({
    name: 'Home loan', side: 'liability', kind: 'mortgage', balance: { as_of: '2026-11-01', amount_cents: 60_000_000 },
  })
})

test('records a new balance and lists the history newest first', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(offset), { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)
  render(<AssetsAndLiabilities data={{ accounts: [offset], netWorth }} />)
  fireEvent.click(screen.getByRole('button', { name: 'History (2)' }))
  const history = screen.getByRole('list', { name: 'Offset balance history' })
  expect(within(history).getAllByRole('listitem')[0].textContent).toContain('2026-12-01')
  fireEvent.click(screen.getByRole('button', { name: 'Update' }))
  const form = screen.getByRole('form', { name: 'Update Offset' })
  fireEvent.change(within(form).getByLabelText('New value (AUD)'), { target: { value: 'abc' } })
  fireEvent.submit(form)
  expect((await screen.findByRole('alert')).textContent).toContain('Enter an amount')
  fireEvent.change(within(form).getByLabelText('New value (AUD)'), { target: { value: '0' } })
  fireEvent.change(within(form).getByLabelText('As of'), { target: { value: '2026-12-10' } })
  fireEvent.submit(form)
  await waitFor(() => expect(refresh).toHaveBeenCalled())
  expect(fetchMock.mock.calls[0][0]).toBe('/api/finance/accounts/a1/balances')
  expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ as_of: '2026-12-10', amount_cents: 0 })
})

test('parses balances, allowing zero for a paid-off loan', () => {
  expect(parseBalance('$1,250.50')).toBe(125_050)
  expect(parseBalance('0')).toBe(0)
  expect(parseBalance('-5')).toBeNull()
})
