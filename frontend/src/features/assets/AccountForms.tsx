'use client'

import { useState, type FormEvent, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { kindLabels, parseBalance, today, type Account, type Balance, type NewAccount, type Side } from './accountApi'

const field = 'mt-1.5 font-normal text-foreground'
const sideNames: Record<Side, string> = { asset: 'asset', liability: 'liability' }

/** Shared submit handling: validate, call save, and show any error beside the buttons. */
function useSubmit(save: (form: FormData) => Promise<void> | string) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const result = save(new FormData(event.currentTarget))
    if (typeof result === 'string') return setError(result)
    setBusy(true)
    try {
      await result
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not save.')
      setBusy(false)
    }
  }
  return { error, busy, submit }
}

function FormShell({ label, busy, error, submitText, onCancel, onSubmit, children }: {
  label: string; busy: boolean; error: string; submitText: string; onCancel: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void; children: ReactNode
}) {
  return <form onSubmit={onSubmit} aria-label={label} className="my-3 grid gap-4 rounded-lg border bg-muted/50 p-4 sm:grid-cols-2">
    {children}
    <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
      <Button type="submit" disabled={busy}>{busy ? 'Saving…' : submitText}</Button>
      <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    </div>
  </form>
}

function BalanceFields({ amountLabel, balance }: { amountLabel: string; balance?: Balance }) {
  return <>
    <label className="text-sm font-medium">{amountLabel}
      <Input name="amount" required inputMode="decimal" placeholder="0.00" className={field}
        defaultValue={balance ? (balance.amount_cents / 100).toFixed(2) : ''} />
    </label>
    <label className="text-sm font-medium">As of
      <Input name="as_of" type="date" required min="2000-01-01" max={today()} defaultValue={balance?.as_of ?? today()} className={field} />
    </label>
  </>
}

function readBalance(form: FormData): Balance | string {
  const amount = parseBalance(String(form.get('amount')))
  if (amount === null) return 'Enter an amount such as 25000 or 1,250.50.'
  return { amount_cents: amount, as_of: String(form.get('as_of')) }
}

export function NewAccountForm({ side, onSave, onCancel }: {
  side: Side; onSave: (account: NewAccount) => Promise<void>; onCancel: () => void
}) {
  const { error, busy, submit } = useSubmit((form) => {
    const balance = readBalance(form)
    if (typeof balance === 'string') return balance
    return onSave({ name: String(form.get('name')), side, kind: String(form.get('kind')), balance })
  })
  return <FormShell label={`Add ${sideNames[side]}`} busy={busy} error={error} submitText={`Add ${sideNames[side]}`}
    onCancel={onCancel} onSubmit={submit}>
    <NameAndKind side={side} />
    <BalanceFields amountLabel={side === 'asset' ? 'Value (AUD)' : 'Amount owed (AUD)'} />
  </FormShell>
}

function NameAndKind({ side, account }: { side: Side; account?: Account }) {
  return <>
    <label className="text-sm font-medium">Name
      <Input name="name" required maxLength={120} defaultValue={account?.name}
        placeholder={side === 'asset' ? 'e.g. ING savings' : 'e.g. Home loan'} className={field} />
    </label>
    <label className="text-sm font-medium">Type
      <NativeSelect name="kind" defaultValue={account?.kind ?? Object.keys(kindLabels[side])[0]} className="mt-1.5 w-full font-normal">
        {Object.entries(kindLabels[side]).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
      </NativeSelect>
    </label>
  </>
}

export function EditAccountForm({ account, onSave, onCancel }: {
  account: Account; onSave: (change: { name: string; kind: string }) => Promise<void>; onCancel: () => void
}) {
  const { error, busy, submit } = useSubmit((form) => onSave({ name: String(form.get('name')), kind: String(form.get('kind')) }))
  return <FormShell label={`Edit ${account.name}`} busy={busy} error={error} submitText="Save changes" onCancel={onCancel} onSubmit={submit}>
    <NameAndKind side={account.side} account={account} />
  </FormShell>
}

export function BalanceForm({ account, onSave, onCancel }: {
  account: Account; onSave: (balance: Balance) => Promise<void>; onCancel: () => void
}) {
  const { error, busy, submit } = useSubmit((form) => {
    const balance = readBalance(form)
    return typeof balance === 'string' ? balance : onSave(balance)
  })
  return <FormShell label={`Update ${account.name}`} busy={busy} error={error} submitText="Save balance" onCancel={onCancel} onSubmit={submit}>
    <BalanceFields amountLabel={account.side === 'asset' ? 'New value (AUD)' : 'New amount owed (AUD)'} />
  </FormShell>
}
