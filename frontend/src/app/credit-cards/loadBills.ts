import type { BillsData } from '../../billsData'
import { loadFromBackend } from '../../serverApi'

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
