'use client'

import Link from 'next/link'
import { useState } from 'react'
import { Tags } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { NativeSelect } from '@/components/ui/native-select'
import { apiErrorMessage } from '@/lib/apiErrors'
import { BillsTransactions, type SaveCategory } from './BillsTransactions'
import { StatementOverview } from './StatementOverview'
import { billsCategoriesPath, sectionPaths } from '@/lib/routes'
import type { BillsData, TransactionView } from './billsData'
import type { SavedStatement } from '@/features/documents/documentAnalysis'

export function BillingDashboard({ initial, view, statementId }: {
  initial: BillsData | null
  view: TransactionView
  statementId: string
}) {
  const [statements, setStatements] = useState(initial?.statements ?? [])
  const [selectedId, setSelectedId] = useState(statementId)
  const active = statements.find((item) => item.document_id === selectedId) ?? statements[0]
  const categories = initial?.settings.categories

  function replaceStatement(saved: SavedStatement) {
    setStatements((items) => items.map((item) => item.document_id === saved.document_id ? saved : item))
  }

  return <section className="py-7 sm:py-9" aria-labelledby="credit-card-title">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h2 id="credit-card-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Credit card statements</h2>
      <Button asChild variant="outline"><Link href={billsCategoriesPath} prefetch={false}><Tags />Manage categories</Link></Button>
    </div>
    {active && categories ? <>
      <label className="my-4 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        Statement
        <NativeSelect className="max-w-full"
          value={active.document_id} onChange={(event) => setSelectedId(event.target.value)}>
          {statements.map((item) => <option value={item.document_id} key={item.document_id}>
            {item.filename}{item.analysis.summary.period_end ? ` · ${item.analysis.summary.period_end}` : ''}
          </option>)}
        </NativeSelect>
      </label>
      <p className="mb-4 text-sm text-muted-foreground">AI draft · Review the amounts against the original PDF.</p>
      <StatementOverview analysis={active.analysis} categories={categories} />
      <Card className="mt-4 gap-3 px-5" role="region" aria-labelledby="transactions-title">
        <h3 id="transactions-title" className="font-semibold">Transactions</h3>
        <BillsTransactions key={active.document_id} statementId={active.document_id} view={view}
          transactions={active.analysis.transactions}
          currency={active.analysis.summary.currency} categories={categories}
          onSaveCategory={saveCategoryFor(active.document_id, replaceStatement)} />
      </Card>
    </> : <BillsStatus failed={initial === null} />}
  </section>
}

function BillsStatus({ failed }: { failed: boolean }) {
  return <Card className="mt-5 gap-0 px-5">
    <p className="text-sm font-medium" role="status">{failed ? 'Could not load saved statements.' : 'No saved statements'}</p>
    {failed
      ? <a href={sectionPaths.billing} className="mt-3 inline-block text-sm font-medium text-primary">Retry</a>
      : <>
        <p className="mt-2 text-sm text-muted-foreground">Analyse a credit card statement in Documents to add it here.</p>
        <Link href="/documents" className="mt-3 inline-block text-sm font-medium text-primary">Open Documents</Link>
      </>}
  </Card>
}

function saveCategoryFor(documentId: string, onSaved: (statement: SavedStatement) => void): SaveCategory {
  return async (index, row, category) => {
    const { date, description, amount_cents, kind } = row
    const response = await fetch(`/api/bills/statements/${documentId}/transactions/${index}/category`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category, transaction: { date, description, amount_cents, kind } }),
    })
    if (!response.ok) throw new Error(await apiErrorMessage(response, 'Could not save the category.'))
    onSaved(await response.json() as SavedStatement)
  }
}
