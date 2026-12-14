import { AssistantChat } from '@/features/assistant/AssistantChat'
import { categoryLabels, type CategoryNames } from '@/features/billing/transactionCategories'
import { loadFromBackend } from '@/lib/serverApi'

export const dynamic = 'force-dynamic'

export default async function AssistantPage() {
  const settings = await loadFromBackend<{ categories: CategoryNames }>('/api/bills/categories').catch(() => null)
  return <AssistantChat categories={settings?.categories ?? categoryLabels} />
}
