import { Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { useState } from 'react'
import type { SavedStatement } from '@/features/documents/documentAnalysis'
import type { CategoryNames, CategorySettings } from './transactionCategories'
import { CategoryColumn } from './CategoryColumn'

type Item = { key: string; description: string; category: string | null }
type Props = {
  settings: CategorySettings
  statements: SavedStatement[]
  onApply: (categories: CategoryNames, moves: Record<string, string>) => Promise<void>
}

function collectDescriptions(statements: SavedStatement[]) {
  const items = new Map<string, Item>()
  for (const statement of statements) {
    for (const row of statement.analysis.transactions) {
      if (row.kind !== 'purchase' && row.kind !== 'refund') continue
      const key = row.description.trim().replace(/\s+/g, ' ').toLowerCase()
      const previous = items.get(key)
      const category = row.category ?? 'others'
      items.set(key, { key, description: previous?.description ?? row.description,
        category: previous && previous.category !== category ? null : category })
    }
  }
  return [...items.values()].sort((a, b) => a.description.localeCompare(b.description))
}

export function CategoryManager({ settings, statements, onApply }: Props) {
  const manager = useCategoryDraft(settings, statements, onApply)
  return <Card className="my-5 gap-4 px-5">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div>
        <p className="text-sm text-muted-foreground">Move descriptions, then apply to all matching current and future transactions.</p>
      </div>
      <Button type="button" variant="outline" onClick={manager.add} disabled={manager.busy}><Plus />Add category</Button>
    </div>
    <fieldset disabled={manager.busy} className="grid min-w-0 gap-3 sm:grid-cols-2">
      {Object.entries(manager.categories).map(([id, name]) => <CategoryColumn
        key={id} id={id} name={name} items={manager.inCategory(id)} categories={manager.categories}
        onMove={manager.move} onRename={(value) => manager.rename(id, value)}
        onRemove={id === 'others' ? undefined : () => manager.remove(id)}
      />)}
      {manager.inCategory(null).length > 0 && <CategoryColumn
        id={null} name="Mixed categories" items={manager.inCategory(null)} categories={manager.categories} onMove={manager.move}
      />}
    </fieldset>
    <Button type="button" className="w-fit" onClick={manager.apply} disabled={manager.busy}>
      {manager.busy ? 'Applying…' : 'Apply changes'}
    </Button>
    {manager.error && <p role="alert" className="text-sm text-destructive">{manager.error}</p>}
  </Card>
}

function useCategoryDraft(settings: CategorySettings, statements: SavedStatement[], onApply: Props['onApply']) {
  const [categories, setCategories] = useState(settings.categories)
  const [moves, setMoves] = useState(() => new Map<string, string>())
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const items = collectDescriptions(statements)

  const destination = (item: Item) => moves.get(item.key) ?? item.category
  const inCategory = (id: string | null) => items.filter((item) => destination(item) === id)
  const move = (key: string, id: string) => setMoves((current) => new Map(current).set(key, id))
  const rename = (id: string, name: string) => setCategories((current) => ({ ...current, [id]: name }))
  const add = () => rename('category_' + crypto.randomUUID().replace(/-/g, ''), 'New category')
  function remove(id: string) {
    setMoves((current) => new Map([...current, ...inCategory(id).map((item) => [item.key, 'others'] as const)]))
    setCategories((current) => Object.fromEntries(Object.entries(current).filter(([key]) => key !== id)))
  }
  async function apply() {
    setBusy(true)
    setError('')
    try {
      const changes = Object.fromEntries(items.flatMap((item) => {
        const target = moves.get(item.key)
        return target === undefined ? [] : [[item.description, target]]
      }))
      await onApply(categories, changes)
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Could not apply category changes.')
    } finally {
      setBusy(false)
    }
  }
  return { categories, inCategory, move, rename, add, remove, apply, busy, error }
}
