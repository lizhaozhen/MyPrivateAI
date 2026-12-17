import { expect, test } from '@playwright/test'

test('an expense proposed in the Assistant is saved only after confirming it', async ({ page }) => {
  await page.goto('/assistant')
  // Typing before React hydrates would be lost, so wait for the page to settle.
  await page.waitForLoadState('networkidle')
  await page.getByLabel('Message').fill('I paid $35 cash for a haircut yesterday')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.getByText('Your haircut is ready to confirm.')).toBeVisible()
  const card = page.getByRole('article', { name: 'Proposed change' })
  await expect(card).toContainText('AUD 35.00')
  await expect(card).toContainText('2026-12-13')

  await card.getByRole('button', { name: 'Confirm' }).click()
  await expect(card).toContainText('Saved')
  await card.getByRole('link', { name: 'View manual expenses' }).click()
  await expect(page.getByRole('region', { name: 'Manual expenses' })).toContainText('Haircut')
})
