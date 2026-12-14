import { AssetsAndLiabilities, type AssetsData } from '@/features/assets/AssetsAndLiabilities'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

async function loadAssets(): Promise<AssetsData | null> {
  try {
    const [accounts, netWorth] = await Promise.all([
      loadFromBackend<AssetsData['accounts']>('/api/finance/accounts'),
      loadFromBackend<AssetsData['netWorth']>('/api/finance/net-worth'),
    ])
    return { accounts, netWorth }
  } catch {
    return null
  }
}

export default async function AssetsPage() {
  return <AssetsAndLiabilities data={await loadAssets()} />
}
