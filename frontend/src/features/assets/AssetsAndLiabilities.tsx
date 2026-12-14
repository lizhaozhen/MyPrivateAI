'use client'

import { useRouter } from 'next/navigation'
import { AccountSection } from './AccountSection'
import { NetWorthOverview } from './NetWorthOverview'
import type { Account, NetWorth } from './accountApi'

export type AssetsData = { accounts: Account[]; netWorth: NetWorth }

export function AssetsAndLiabilities({ data }: { data: AssetsData | null }) {
  const router = useRouter()
  if (!data) return <p role="alert" className="py-8 text-sm text-destructive">Could not load your assets and liabilities. Refresh to try again.</p>
  const refresh = () => router.refresh()
  return <div className="space-y-9 py-8">
    <div>
      <h2 className="text-2xl font-semibold tracking-tight">What you own and owe</h2>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        Record a balance whenever you check an account. Each update is kept, so you can see how your net worth changes over time.
      </p>
    </div>
    <NetWorthOverview netWorth={data.netWorth} />
    <AccountSection side="asset" accounts={data.accounts.filter((account) => account.side === 'asset')} onChanged={refresh} />
    <AccountSection side="liability" accounts={data.accounts.filter((account) => account.side === 'liability')} onChanged={refresh} />
  </div>
}
