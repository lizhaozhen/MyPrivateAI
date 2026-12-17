'use client'

import { useState } from 'react'
import { apiErrorMessage } from '@/lib/apiErrors'
import { CategoryManager } from './CategoryManager'
import { sectionPaths } from '@/lib/routes'
import type { BillsData } from './billsData'
import type { CategoryNames, CategorySettings } from './transactionCategories'

async function applyCategoryChanges(initial: BillsData, categories: CategoryNames, moves: Record<string, string>) {
  const response = await fetch('/api/bills/categories', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ revision: initial.settings.revision, categories, moves }),
  })
  if (!response.ok) throw new Error(await apiErrorMessage(response, 'Could not apply category changes.'))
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
    <h2 id="categories-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Categories</h2>
    <p className="mt-2 text-sm text-muted-foreground">Shared by credit card transactions and manual expenses. Rules move bank descriptions to a category across statements.</p>
    {notice && <p role="status" className="mt-3 text-sm text-muted-foreground">{notice}</p>}
    {data ? <CategoryManager key={data.settings.revision}
      settings={data.settings} statements={data.statements} onApply={apply} />
      : <p className="mt-4 text-sm text-muted-foreground">
        Could not load categories. <a href={sectionPaths.categories} className="font-medium text-primary">Reload</a>
      </p>}
  </section>
}
