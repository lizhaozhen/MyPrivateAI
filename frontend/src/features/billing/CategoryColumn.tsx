import { Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import type { CategoryNames } from './transactionCategories'

type Props = {
  id: string | null
  name: string
  items: { key: string; description: string }[]
  categories: CategoryNames
  onMove: (key: string, id: string) => void
  onRename?: (name: string) => void
  onRemove?: () => void
}

export function CategoryColumn({ id, name, items, categories, onMove, onRename, onRemove }: Props) {
  return <section className="min-w-0 rounded-lg border bg-muted/50 p-3"
    onDragOver={(event) => { if (id !== null) event.preventDefault() }}
    onDrop={(event) => {
      const key = event.dataTransfer.getData('text/plain')
      if (id !== null && key) {
        event.preventDefault()
        onMove(key, id)
      }
    }}>
    <div className="flex items-center gap-2">
      {onRename ? <Input aria-label={`Category name: ${name}`} maxLength={80}
        className="h-8 min-w-0 flex-1 bg-background"
        value={name} onChange={(event) => onRename(event.target.value)} /> : <h4 className="text-sm font-medium">{name}</h4>}
      {onRemove && <Button type="button" variant="ghost" size="icon" className="size-8 text-muted-foreground hover:text-destructive" aria-label={`Delete ${name}`} onClick={onRemove}><Trash2 /></Button>}
    </div>
    <ul className="mt-2 max-h-64 space-y-1 overflow-y-auto">
      {items.map(({ key, description }) => <li key={key} draggable
        onDragStart={(event) => event.dataTransfer.setData('text/plain', key)}
        className="flex cursor-grab items-center gap-1 rounded-md border bg-background p-1.5 text-xs shadow-xs">
        <span className="min-w-0 flex-1 break-words">{description}</span>
        <NativeSelect value={id ?? ''} aria-label={`Move ${description}`}
          onChange={(event) => onMove(key, event.target.value)} className="h-7 max-w-28 px-1.5 text-xs">
          {id === null && <option value="" disabled>Move to…</option>}
          {Object.entries(categories).map(([target, label]) => <option key={target} value={target}>{label}</option>)}
        </NativeSelect>
      </li>)}
    </ul>
  </section>
}
