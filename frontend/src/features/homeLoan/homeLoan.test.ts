import { expect, test } from 'vitest'

import type { Account } from '@/features/assets/accountApi'
import { homeLoanFrom } from './homeLoan'

function account(id: string, side: Account['side'], kind: string, history: [string, number][]): Account {
  const balances = history.map(([as_of, amount_cents]) => ({ as_of, amount_cents }))
  const latest = balances[balances.length - 1]
  return { id, name: id, side, kind, currency: 'AUD', balance_cents: latest.amount_cents, as_of: latest.as_of, history: balances }
}

const mortgage = account('loan', 'liability', 'mortgage', [['2026-09-01', 600_000_00], ['2026-11-01', 590_000_00]])
const offset = account('offset', 'asset', 'offset', [['2026-10-01', 50_000_00]])
const savings = account('savings', 'asset', 'cash', [['2026-10-01', 10_000_00]])

test('takes the offset balance off the loan, ignoring other accounts', () => {
  const loan = homeLoanFrom([mortgage, offset, savings])
  expect([loan.loan_cents, loan.offset_cents, loan.net_cents]).toEqual([590_000_00, 50_000_00, 540_000_00])
  expect(loan.loans).toEqual([mortgage])
})

test('history carries each balance forward to the next update', () => {
  const { history } = homeLoanFrom([mortgage, offset])
  expect(history.map((point) => [point.as_of, point.net_cents])).toEqual([
    ['2026-09-01', 600_000_00], ['2026-10-01', 550_000_00], ['2026-11-01', 540_000_00],
  ])
})

test('the net amount never goes below zero', () => {
  const big = account('offset', 'asset', 'offset', [['2026-11-01', 700_000_00]])
  expect(homeLoanFrom([mortgage, big]).net_cents).toBe(0)
})
