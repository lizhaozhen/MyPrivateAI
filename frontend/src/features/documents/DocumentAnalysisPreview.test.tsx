import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'

import { DocumentAnalysisPreview } from './DocumentAnalysisPreview'
import type { AnalysisDraft, DocumentAnalysis } from './documentAnalysis'

type Transaction = AnalysisDraft['transactions'][number]

const grocery: Transaction = {
  date: '2026-11-03',
  description: 'Corner Grocer',
  amount_cents: 4520,
  kind: 'purchase',
  category: 'groceries',
  excerpt: '2026-11-03 Corner Grocer 45.20',
  page_number: 1,
  source_matched: true,
}

function statement(overrides: Partial<AnalysisDraft> = {}): DocumentAnalysis {
  const summary: AnalysisDraft['summary'] = {
    kind: 'credit_card_statement',
    issuer: 'Example Bank',
    currency: 'AUD',
    period_start: '2026-11-01',
    period_end: '2026-11-30',
    due_date: '2026-12-21',
    amount_due_cents: 4520,
    minimum_payment_cents: null,
    closing_balance_cents: 4520,
  }
  return {
    document: {
      id: 'doc-1',
      filename: 'statement.pdf',
      size_bytes: 1024,
      status: 'indexed',
      created_at: '2026-12-01T00:00:00Z',
      document_type: 'credit_card_statement',
    },
    analysis: { summary, transactions: [grocery], balance_difference_cents: 0, ...overrides },
    analysis_error: null,
  }
}

test('shows the statement summary and its transactions', () => {
  render(<DocumentAnalysisPreview result={statement()} />)
  const preview = screen.getByRole('region', { name: 'Document analysis' })
  expect(within(preview).getByRole('heading', { name: 'Credit card statement' })).toBeTruthy()
  expect(preview.textContent).toContain('Example Bank · statement.pdf')
  expect(preview.textContent).toContain('2026-11-01 to 2026-11-30')
  expect(preview.textContent).toContain('Extracted transactions match the statement balance.')
  expect(preview.textContent).not.toContain('Minimum payment')
  const row = within(preview).getByRole('row', { name: /Corner Grocer/ })
  expect(row.textContent).toContain('Groceries')
  expect(row.textContent).toContain('AUD 45.20')
})

test('warns when the transactions do not add up to the balance', () => {
  render(<DocumentAnalysisPreview result={statement({ balance_difference_cents: -50 })} />)
  const warning = screen.getByText('Balance difference: AUD -0.50')
  expect(warning.className).toContain('text-destructive')
})

test('flags rows whose excerpt was not found in the PDF', () => {
  const unmatched = { ...grocery, source_matched: false }
  render(<DocumentAnalysisPreview result={statement({ transactions: [unmatched] })} />)
  expect(screen.getByText('Page 1 · Check source')).toBeTruthy()
})

test('says so when no transactions were extracted', () => {
  render(<DocumentAnalysisPreview result={statement({ transactions: [] })} />)
  expect(screen.getByText('No transaction rows were extracted.')).toBeTruthy()
})

test('renders nothing when the document has no analysis', () => {
  const { container } = render(<DocumentAnalysisPreview result={{ ...statement(), analysis: null }} />)
  expect(container.innerHTML).toBe('')
})
