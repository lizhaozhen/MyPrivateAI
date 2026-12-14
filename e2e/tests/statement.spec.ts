import path from 'node:path'

import { expect, test } from '@playwright/test'

const statementPdf = path.join(__dirname, '..', 'fixtures', 'statement.pdf')

test('an uploaded credit card statement is analysed and shown in Credit Cards', async ({ page }) => {
  await page.goto('/documents')
  // A file chosen before React hydrates fires no change handler, so wait for the page to settle.
  await page.waitForLoadState('networkidle')
  await page.locator('input[type="file"]').setInputFiles(statementPdf)

  const analysis = page.getByRole('region', { name: 'Document analysis' })
  await expect(analysis.getByRole('heading', { name: 'Credit card statement' })).toBeVisible()
  await expect(analysis).toContainText('Example Bank · statement.pdf')
  await expect(analysis).toContainText('AUD 157.70')
  await expect(analysis).toContainText('Extracted transactions match the statement balance.')
  for (const description of ['Corner Grocer', 'City Transit', 'Payment received']) {
    await expect(analysis.getByRole('cell', { name: description })).toBeVisible()
  }

  await page.getByRole('link', { name: 'Credit Cards' }).click()
  await expect(page.getByRole('heading', { name: 'Credit card statements' })).toBeVisible()

  const summary = page.getByRole('region', { name: 'Statement summary' })
  await expect(summary).toContainText('AUD 157.70')
  const purchases = page.getByRole('region', { name: 'Purchases by category' })
  await expect(purchases).toContainText('Groceries')
  await expect(purchases).toContainText('AUD 45.20')
  await expect(purchases).toContainText('Transport & Vehicles')
  await expect(purchases).toContainText('AUD 12.50')

  const transactions = page.getByRole('region', { name: 'Transactions' })
  await expect(transactions.getByRole('row', { name: /Corner Grocer.*AUD 45\.20/ })).toBeVisible()
  await expect(transactions.getByRole('row', { name: /City Transit.*AUD 12\.50/ })).toBeVisible()
  await expect(transactions.getByRole('row', { name: /Payment received.*AUD -200\.00/ })).toBeVisible()
  await expect(transactions.getByLabel('Category for Corner Grocer')).toHaveValue('groceries')
})
