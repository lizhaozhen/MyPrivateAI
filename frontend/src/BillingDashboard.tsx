import GridLayout, { useContainerWidth, type Layout } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'
import 'react-resizable/css/styles.css'
import { useEffect, useState } from 'react'
import type { SavedStatement } from './documentAnalysis'
import { StatementWidget, type WidgetId } from './StatementWidget'

const defaultLayout: Layout = [
  { i: 'statement', x: 0, y: 0, w: 7, h: 3, minW: 4, minH: 3 },
  { i: 'activity', x: 7, y: 0, w: 5, h: 3, minW: 4, minH: 3 },
  { i: 'transactions', x: 0, y: 3, w: 12, h: 4, minW: 5, minH: 3 },
]

function useStatements() {
  const [statements, setStatements] = useState<SavedStatement[] | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const request = new AbortController()
    fetch('/api/bills/statements', { signal: request.signal })
      .then((response) => {
        if (!response.ok) throw new Error('Could not load statements.')
        return response.json() as Promise<SavedStatement[]>
      })
      .then(setStatements)
      .catch(() => {
        if (!request.signal.aborted) setFailed(true)
      })
    return () => request.abort()
  }, [])
  return { statements, failed }
}

export function BillingDashboard({ onOpenDocuments }: { onOpenDocuments: () => void }) {
  const { statements, failed } = useStatements()
  const [selectedId, setSelectedId] = useState('')
  const active = statements?.find((item) => item.document_id === selectedId) ?? statements?.[0]

  return <section className="py-7 sm:py-9" aria-labelledby="credit-card-title">
    <h2 id="credit-card-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Credit card statements</h2>
    {active ? <>
      <label className="my-4 flex flex-wrap items-center gap-2 text-sm text-muted">
        Statement
        <select className="max-w-full rounded-lg border border-divider bg-white p-2 text-ink"
          value={active.document_id} onChange={(event) => setSelectedId(event.target.value)}>
          {statements?.map((item) => <option value={item.document_id} key={item.document_id}>
            {item.filename}{item.analysis.summary.period_end ? ` · ${item.analysis.summary.period_end}` : ''}
          </option>)}
        </select>
      </label>
      <StatementGrid statement={active} />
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

function StatementGrid({ statement }: { statement: SavedStatement }) {
  const { containerRef, width, mounted } = useContainerWidth()
  const [layout, setLayout] = useState<Layout>(defaultLayout)
  const [editing, setEditing] = useState(false)
  const wide = width >= 680
  const cards = [...layout].sort((a, b) => a.y - b.y || a.x - b.x).map(({ i }) => (
    <div key={i} data-widget={i}>
      <StatementWidget id={i as WidgetId} analysis={statement.analysis} editing={wide && editing} />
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
