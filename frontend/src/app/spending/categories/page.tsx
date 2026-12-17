import { CategorySettingsPage } from '@/features/billing/CategorySettingsPage'
import { loadBills } from '../loadBills'

export const dynamic = 'force-dynamic'

export default async function BillsCategoriesPage() {
  return <CategorySettingsPage initial={await loadBills()} />
}
