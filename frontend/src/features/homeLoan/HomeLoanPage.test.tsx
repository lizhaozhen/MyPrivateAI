import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import type { Account } from '@/features/assets/accountApi'
import { HomeLoanPage } from './HomeLoanPage'

vi.mock('next/link', () => ({ default: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a> }))

const mortgage: Account = {
  id: 'loan', name: 'Home loan', side: 'liability', kind: 'mortgage', currency: 'AUD', balance_cents: 600_000_00,
  as_of: '2026-11-01', history: [{ as_of: '2026-11-01', amount_cents: 600_000_00 }],
}
const offset: Account = { ...mortgage, id: 'offset', name: 'Offset', side: 'asset', kind: 'offset', balance_cents: 50_000_00,
  history: [{ as_of: '2026-11-01', amount_cents: 50_000_00 }] }

test('shows the loan, offset and what is owed after the offset', () => {
  render(<HomeLoanPage accounts={[mortgage, offset]} />)
  expect(screen.getAllByText('Owed after offset')[0].nextElementSibling?.textContent).toBe('$550,000')
  expect(screen.getByText('Home loan', { selector: 'span' })).toBeTruthy()
})

test('explains how to add a loan when there is none', () => {
  render(<HomeLoanPage accounts={[]} />)
  expect(screen.getByRole('status').textContent).toBe('No home loan yet')
})
