import { CategorySettingsPage } from '@/features/billing/CategorySettingsPage'
import { loadBills } from '@/app/credit-cards/loadBills'

export const dynamic = 'force-dynamic'

export default async function BillsCategoriesPage() {
  return <CategorySettingsPage initial={await loadBills()} />
}
