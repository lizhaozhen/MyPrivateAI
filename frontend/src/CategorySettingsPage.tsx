'use client'

import { useState } from 'react'
import { CategoryManager } from './CategoryManager'
import { billsCategoriesPath, sectionPaths } from './routes'
import type { BillsData } from './billsData'
import type { CategoryNames, CategorySettings } from './transactionCategories'

async function applyCategoryChanges(initial: BillsData, categories: CategoryNames, moves: Record<string, string>) {
  const response = await fetch('/api/bills/categories', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ revision: initial.settings.revision, categories, moves }),
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : 'Could not apply category changes.')
  }
  return response.json() as Promise<CategorySettings>
}

export function CategorySettingsPage({ initial }: { initial: BillsData | null }) {
  const [data, setData] = useState(initial)
  const [notice, setNotice] = useState('')
  async function apply(categories: CategoryNames, moves: Record<string, string>) {
    if (!data) return
    const settings = await applyCategoryChanges(data, categories, moves)
    try {
      const response = await fetch('/api/bills/statements', { cache: 'no-store', signal: AbortSignal.timeout(10_000) })
      if (!response.ok) throw new Error()
      const statements: BillsData['statements'] = await response.json()
      setData({ settings, statements })
      setNotice('Category changes saved.')
    } catch {
      setData(null)
      setNotice('Category changes saved. Reload to see the updated transactions.')
    }
  }
  return <section className="py-7 sm:py-9" aria-labelledby="categories-title">
    <a href={sectionPaths.billing} className="text-sm font-medium text-brand">← Back to statements</a>
    <h2 id="categories-title" className="mt-3 text-2xl font-semibold tracking-tight">Manage categories</h2>
    {notice && <p role="status" className="mt-3 text-sm text-muted">{notice}</p>}
    {data ? <CategoryManager key={data.settings.revision}
      settings={data.settings} statements={data.statements} onApply={apply} />
      : <p className="mt-4 text-sm text-muted">
        Could not load categories. <a href={billsCategoriesPath} className="font-medium text-brand">Reload</a>
      </p>}
  </section>
}
