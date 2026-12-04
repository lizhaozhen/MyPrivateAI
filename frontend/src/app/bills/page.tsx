import { BillingDashboard } from '../../BillingDashboard'
import type { SavedStatement } from '../../documentAnalysis'
import type { CategorySettings } from '../../transactionCategories'

import { loadFromBackend } from '../../serverApi'

export const dynamic = 'force-dynamic'

export default async function BillsPage() {
  try {
    const [statements, settings] = await Promise.all([
      loadFromBackend<SavedStatement[]>('/api/bills/statements'),
      loadFromBackend<CategorySettings>('/api/bills/categories'),
    ])
    return <BillingDashboard initial={{ statements, settings }} />
  } catch {
    return <BillingDashboard initial={null} />
  }
}
