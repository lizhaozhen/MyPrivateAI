import type { BillsData } from '@/features/billing/billsData'
import { loadFromBackend } from '@/lib/serverApi'

export async function loadBills(): Promise<BillsData | null> {
  try {
    const [statements, settings] = await Promise.all([
      loadFromBackend<BillsData['statements']>('/api/bills/statements'),
      loadFromBackend<BillsData['settings']>('/api/bills/categories'),
    ])
    return { statements, settings }
  } catch {
    return null
  }
}
