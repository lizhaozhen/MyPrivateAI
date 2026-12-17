import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { allSpending, type SpendingFilter, type SpendingSource } from './spendingFilter'

const ranges = [[3, 'Last 3 months'], [6, 'Last 6 months'], [12, 'Last 12 months'], [0, 'All months']] as const
const sources: [SpendingSource, string][] = [['all', 'All sources'], ['card', 'Credit cards'], ['manual', 'Manual expenses']]

export function SpendingFilters({ filter, categories, onChange }: {
  filter: SpendingFilter; categories: CategoryNames; onChange: (filter: SpendingFilter) => void
}) {
  const changed = filter.months !== allSpending.months || filter.source !== allSpending.source || filter.category !== ''
  return <div className="mb-4 flex flex-wrap items-center gap-2" role="group" aria-label="Filter spending">
    <NativeSelect aria-label="Months" value={filter.months}
      onChange={(event) => onChange({ ...filter, months: Number(event.target.value) })}>
      {ranges.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
    </NativeSelect>
    <NativeSelect aria-label="Source" value={filter.source}
      onChange={(event) => onChange({ ...filter, source: event.target.value as SpendingSource })}>
      {sources.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
    </NativeSelect>
    <NativeSelect aria-label="Category" value={filter.category}
      onChange={(event) => onChange({ ...filter, category: event.target.value })}>
      <option value="">All categories</option>
      {Object.entries(categories).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
    </NativeSelect>
    {changed && <Button type="button" variant="ghost" size="sm" onClick={() => onChange(allSpending)}>Clear filters</Button>}
  </div>
}
