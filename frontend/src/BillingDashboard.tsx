import GridLayout, { useContainerWidth, type Layout } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'
import 'react-resizable/css/styles.css'
import { useEffect, useState } from 'react'
import { CategoryManager } from './CategoryManager'
import type { CategoryNames, CategorySettings } from './transactionCategories'
import type { SaveCategory } from './BillsTransactions'
import type { SavedStatement } from './documentAnalysis'
import { StatementWidget, type WidgetId } from './StatementWidget'

const defaultLayout: Layout = [
  { i: 'statement', x: 0, y: 0, w: 7, h: 3, minW: 4, minH: 3 },
  { i: 'activity', x: 7, y: 0, w: 5, h: 3, minW: 4, minH: 3 },
  { i: 'transactions', x: 0, y: 3, w: 12, h: 4, minW: 5, minH: 3 },
]

async function loadBills<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('Could not load Bills.')
  return response.json() as Promise<T>
}

function useStatements() {
  const [statements, setStatements] = useState<SavedStatement[] | null>(null)
  const [settings, setSettings] = useState<CategorySettings | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const request = new AbortController()
    Promise.all([
      loadBills<SavedStatement[]>('/api/bills/statements', request.signal),
      loadBills<CategorySettings>('/api/bills/categories', request.signal),
    ]).then(([statements, settings]) => {
      setStatements(statements)
      setSettings(settings)
    }).catch(() => {
      if (!request.signal.aborted) setFailed(true)
    })
    return () => request.abort()
  }, [])

  function replaceStatement(saved: SavedStatement) {
    setStatements((items) => items?.map((item) => item.document_id === saved.document_id ? saved : item) ?? null)
  }

  async function applyCategories(categories: CategoryNames, moves: Record<string, string>) {
    if (!settings) return
    const response = await fetch('/api/bills/categories', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ revision: settings.revision, categories, moves }),
    })
    if (!response.ok) {
      const payload = await response.json().catch(() => null)
      throw new Error(typeof payload?.detail === 'string' ? payload.detail : 'Could not apply category changes.')
    }
    const updated = await response.json() as CategorySettings
    try {
      setStatements(await loadBills<SavedStatement[]>('/api/bills/statements'))
    } catch {
      throw new Error('Changes saved. Reopen Bills to load the new categories.')
    }
    setSettings(updated)
  }
  return { statements, settings, failed, replaceStatement, applyCategories }
}

export function BillingDashboard({ onOpenDocuments }: { onOpenDocuments: () => void }) {
  const { statements, settings, failed, replaceStatement, applyCategories } = useStatements()
  const [selectedId, setSelectedId] = useState('')
  const [managing, setManaging] = useState(false)
  const active = statements?.find((item) => item.document_id === selectedId) ?? statements?.[0]

  return <section className="py-7 sm:py-9" aria-labelledby="credit-card-title">
    <h2 id="credit-card-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Credit card statements</h2>
    {settings && <button type="button" aria-expanded={managing} onClick={() => setManaging((current) => !current)}
      className="mt-3 cursor-pointer rounded border border-divider bg-white px-3 py-1.5 text-sm text-brand">
      {managing ? 'Close category manager' : 'Manage categories'}
    </button>}
    {managing && settings && statements && <CategoryManager key={settings.revision} settings={settings} statements={statements} onApply={applyCategories} />}
    {active && settings ? <>
      <label className="my-4 flex flex-wrap items-center gap-2 text-sm text-muted">
        Statement
        <select className="max-w-full rounded-lg border border-divider bg-white p-2 text-ink"
          value={active.document_id} onChange={(event) => setSelectedId(event.target.value)}>
          {statements?.map((item) => <option value={item.document_id} key={item.document_id}>
            {item.filename}{item.analysis.summary.period_end ? ` · ${item.analysis.summary.period_end}` : ''}
          </option>)}
        </select>
      </label>
      <StatementGrid statement={active} categories={settings.categories} onStatementSaved={replaceStatement} />
    </> : <div className="mt-5 rounded-xl border border-divider bg-white p-5">
      <p className="text-sm text-muted" role="status">
        {failed ? 'Could not load saved statements.' : statements
          ? 'Analyse a credit card statement in Documents to add it here.'
          : 'Loading statements…'}
      </p>
      {statements && <button type="button" onClick={onOpenDocuments} className="mt-3 cursor-pointer text-sm font-medium text-brand">
        Open Documents
      </button>}
    </div>}
  </section>
}

function StatementGrid({ statement, categories, onStatementSaved }: {
  statement: SavedStatement
  categories: CategoryNames
  onStatementSaved: (statement: SavedStatement) => void
}) {
  const { containerRef, width, mounted } = useContainerWidth()
  const [layout, setLayout] = useState<Layout>(defaultLayout)
  const [editing, setEditing] = useState(false)
  const wide = width >= 680
  const cards = [...layout].sort((a, b) => a.y - b.y || a.x - b.x).map(({ i }) => (
    <div key={i} data-widget={i}>
      <StatementWidget id={i as WidgetId} analysis={statement.analysis} editing={wide && editing}
        categories={categories} onSaveCategory={saveCategoryFor(statement.document_id, onStatementSaved)} />
    </div>
  ))

  return <>
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
      <p className="text-sm text-muted">AI draft · Review the amounts against the original PDF.</p>
      {mounted && wide && <button type="button" aria-pressed={editing} onClick={() => setEditing(!editing)}
        className="cursor-pointer rounded-lg border border-divider bg-white px-3 py-2 text-sm font-medium text-brand">
        {editing ? 'Done editing' : 'Edit layout'}
      </button>}
    </div>
    <div ref={containerRef}>
      {mounted && wide ? <GridLayout width={width} layout={layout}
        gridConfig={{ cols: 12, rowHeight: 62, margin: [16, 16], containerPadding: [0, 0] }}
        dragConfig={{ enabled: editing, handle: '.statement-widget-handle' }}
        resizeConfig={{ enabled: editing }} onLayoutChange={setLayout}>
        {cards}
      </GridLayout> : <div className="grid gap-4">{cards}</div>}
    </div>
  </>
}


function saveCategoryFor(documentId: string, onSaved: (statement: SavedStatement) => void): SaveCategory {
  return async (index, row, category) => {
    const { date, description, amount_cents, kind } = row
    const response = await fetch(`/api/bills/statements/${documentId}/transactions/${index}/category`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category, transaction: { date, description, amount_cents, kind } }),
    })
    if (!response.ok) {
      const payload = await response.json().catch(() => null)
      throw new Error(typeof payload?.detail === 'string' ? payload.detail : 'Could not save the category.')
    }
    onSaved(await response.json() as SavedStatement)
  }
}
