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
  return <section className="min-w-0 rounded-lg border border-divider bg-paper p-3"
    onDragOver={(event) => { if (id !== null) event.preventDefault() }}
    onDrop={(event) => {
      const key = event.dataTransfer.getData('text/plain')
      if (id !== null && key) {
        event.preventDefault()
        onMove(key, id)
      }
    }}>
    <div className="flex items-center gap-2">
      {onRename ? <input aria-label={`Category name: ${name}`} maxLength={80}
        className="min-w-0 flex-1 rounded border border-divider bg-white px-2 py-1 text-sm"
        value={name} onChange={(event) => onRename(event.target.value)} /> : <h4 className="text-sm font-medium">{name}</h4>}
      {onRemove && <button type="button" className="text-xs text-red-700" aria-label={`Delete ${name}`} onClick={onRemove}>Delete</button>}
    </div>
    <ul className="mt-2 max-h-64 space-y-1 overflow-y-auto">
      {items.map(({ key, description }) => <li key={key} draggable
        onDragStart={(event) => event.dataTransfer.setData('text/plain', key)}
        className="flex cursor-grab items-center gap-1 rounded bg-white p-1.5 text-xs">
        <span className="min-w-0 flex-1 break-words">{description}</span>
        <select value={id ?? ''} aria-label={`Move ${description}`}
          onChange={(event) => onMove(key, event.target.value)}
          className="max-w-28 rounded border border-divider bg-white px-1 py-0.5">
          {id === null && <option value="" disabled>Move to…</option>}
          {Object.entries(categories).map(([target, label]) => <option key={target} value={target}>{label}</option>)}
        </select>
      </li>)}
    </ul>
  </section>
}
