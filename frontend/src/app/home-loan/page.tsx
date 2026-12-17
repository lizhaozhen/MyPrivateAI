import type { Account } from '@/features/assets/accountApi'
import { HomeLoanPage } from '@/features/homeLoan/HomeLoanPage'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

export default async function HomeLoanRoute() {
  const accounts = await loadFromBackend<Account[]>('/api/finance/accounts').catch(() => null)
  return <HomeLoanPage accounts={accounts} />
}
