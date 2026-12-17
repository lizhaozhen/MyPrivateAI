import { BillingDashboard } from '@/features/billing/BillingDashboard'
import { loadBills } from '../loadBills'

export const dynamic = 'force-dynamic'

type Props = { searchParams: Promise<{ view?: string | string[]; statement?: string | string[] }> }

export default async function BillsPage({ searchParams }: Props) {
  const [initial, { view, statement }] = await Promise.all([loadBills(), searchParams])
  return <BillingDashboard initial={initial} view={view === 'category' ? 'category' : 'time'}
    statementId={typeof statement === 'string' ? statement : ''} />
}
