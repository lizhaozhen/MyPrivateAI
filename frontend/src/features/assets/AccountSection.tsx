'use client'

import { useState } from 'react'
import { Plus } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { BalanceForm, EditAccountForm, NewAccountForm } from './AccountForms'
import {
  createAccount, deleteAccount, deleteBalance, dollars, kindLabels, recordBalance, renameAccount, type Account, type Side,
} from './accountApi'

type Mode = 'view' | 'balance' | 'edit' | 'history'
const titles: Record<Side, string> = { asset: 'Assets', liability: 'Liabilities' }

export function AccountSection({ side, accounts, onChanged }: { side: Side; accounts: Account[]; onChanged: () => void }) {
  const [adding, setAdding] = useState(false)
  const total = accounts.reduce((sum, account) => sum + account.balance_cents, 0)
  const titleId = `${side}-title`

  async function add(account: Parameters<typeof createAccount>[0]) {
    await createAccount(account)
    setAdding(false)
    onChanged()
  }

  return <section aria-labelledby={titleId}>
    <div className="flex items-end justify-between gap-3">
      <div>
        <h2 id={titleId} className="text-xl font-semibold tracking-tight">{titles[side]}</h2>
        <p className="mt-1 text-sm text-muted-foreground">Total {dollars(total)}</p>
      </div>
      {!adding && <Button type="button" variant="outline" onClick={() => setAdding(true)}><Plus />Add {side}</Button>}
    </div>
    <Card className="mt-4 gap-0 px-4 py-2">
      {adding && <NewAccountForm side={side} onSave={add} onCancel={() => setAdding(false)} />}
      {accounts.length
        ? <ul className="divide-y">{accounts.map((account) => <AccountRow key={account.id} account={account} onChanged={onChanged} />)}</ul>
        : !adding && <p className="py-4 text-sm text-muted-foreground">No {titles[side].toLowerCase()} yet.</p>}
    </Card>
  </section>
}

function AccountRow({ account, onChanged }: { account: Account; onChanged: () => void }) {
  const [mode, setMode] = useState<Mode>('view')
  const [error, setError] = useState('')
  const done = () => { setMode('view'); onChanged() }

  async function run(action: () => Promise<unknown>) {
    setError('')
    try {
      await action()
      onChanged()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Request failed.')
    }
  }

  function remove() {
    if (window.confirm(`Delete ${account.name} and all its balances? This cannot be undone.`)) void run(() => deleteAccount(account.id))
  }

  return <li className="py-3">
    <AccountSummary account={account} mode={mode} onMode={setMode} onRemove={remove} />
    {error && <p role="alert" className="mt-2 text-sm text-destructive">{error}</p>}
    {mode === 'balance' && <BalanceForm account={account} onCancel={() => setMode('view')}
      onSave={async (balance) => { await recordBalance(account.id, balance); done() }} />}
    {mode === 'edit' && <EditAccountForm account={account} onCancel={() => setMode('view')}
      onSave={async (change) => { await renameAccount(account.id, change); done() }} />}
    {mode === 'history' && <BalanceHistory account={account} onDelete={(asOf) => run(() => deleteBalance(account.id, asOf))} />}
  </li>
}

function AccountSummary({ account, mode, onMode, onRemove }: {
  account: Account; mode: Mode; onMode: (mode: Mode) => void; onRemove: () => void
}) {
  const toggle = (next: Mode) => onMode(mode === next ? 'view' : next)
  return <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
    <span className="min-w-[10rem] flex-1 font-medium">{account.name}
      <span className="mt-1 flex"><Badge variant="secondary">{kindLabels[account.side][account.kind] ?? account.kind}</Badge></span>
    </span>
    <span className="w-36 text-right">
      <span className="block font-medium tabular-nums">{dollars(account.balance_cents)}</span>
      <span className="text-xs text-muted-foreground">as of {account.as_of}</span>
    </span>
    <span className="flex flex-wrap gap-1">
      <Button type="button" variant="ghost" size="sm" onClick={() => toggle('balance')}>Update</Button>
      <Button type="button" variant="ghost" size="sm" onClick={() => toggle('history')} aria-expanded={mode === 'history'}>
        History ({account.history.length})
      </Button>
      <Button type="button" variant="ghost" size="sm" onClick={() => toggle('edit')}>Edit</Button>
      <Button type="button" variant="ghost" size="sm" className="text-destructive hover:text-destructive" onClick={onRemove}>Delete</Button>
    </span>
  </div>
}

function BalanceHistory({ account, onDelete }: { account: Account; onDelete: (asOf: string) => void }) {
  const only = account.history.length === 1
  return <ul aria-label={`${account.name} balance history`} className="my-3 divide-y rounded-lg border bg-muted/50 px-4 text-sm">
    {[...account.history].reverse().map((balance) => <li key={balance.as_of} className="flex items-center gap-4 py-2">
      <span className="flex-1 text-muted-foreground">{balance.as_of}</span>
      <span className="tabular-nums">{dollars(balance.amount_cents)}</span>
      <Button type="button" variant="ghost" size="sm" disabled={only} title={only ? 'An account keeps at least one balance' : undefined}
        aria-label={`Delete balance of ${balance.as_of}`} onClick={() => onDelete(balance.as_of)}>Delete</Button>
    </li>)}
  </ul>
}
