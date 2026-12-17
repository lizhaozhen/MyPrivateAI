'use client'

import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { dollars } from '@/features/assets/accountApi'
import { SimulationResult } from './SimulationResult'
import {
  loadTerms, parseTerms, saveTerms, simulateHomeLoan, type Simulation, type TermsForm,
} from './simulationApi'

const fields = [
  { key: 'rate', label: 'Interest rate (% a year)', placeholder: 'e.g. 6.1' },
  { key: 'repayment', label: 'Monthly repayment (AUD)', placeholder: 'e.g. 3800' },
  { key: 'income', label: 'Monthly take-home pay (AUD)', placeholder: 'e.g. 9000' },
  { key: 'spending', label: 'Monthly spending (AUD, optional)', placeholder: 'Average from Spending' },
] as const

/** Reads saved inputs from localStorage, so render it in the browser only. */
export function LoanSimulator() {
  const [form, setForm] = useState<TermsForm>(loadTerms)
  const [result, setResult] = useState<Simulation | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const terms = parseTerms(form)
    if (typeof terms === 'string') return setError(terms)
    setBusy(true)
    setError('')
    saveTerms(form)
    try {
      setResult(await simulateHomeLoan(terms))
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not run the simulation.')
    } finally {
      setBusy(false)
    }
  }

  return <Card>
    <CardHeader><CardTitle>Payoff simulation</CardTitle>
      <CardDescription>
        Pay goes into the offset; spending and the repayment come out of it. Leave spending blank to use your average
        from Spending.
      </CardDescription></CardHeader>
    <CardContent className="space-y-6">
      <form onSubmit={submit} aria-label="Simulation inputs" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {fields.map(({ key, label, placeholder }) => <label key={key} className="text-sm font-medium">{label}
          <Input name={key} inputMode="decimal" value={form[key]} placeholder={placeholder} className="mt-1.5 font-normal"
            onChange={(event) => setForm({ ...form, [key]: event.target.value })} />
        </label>)}
        <div className="flex flex-wrap items-center gap-3 sm:col-span-2 lg:col-span-4">
          <Button type="submit" disabled={busy}>{busy ? 'Simulating…' : 'Simulate'}</Button>
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
          {result && !form.spending.trim() && <p className="text-sm text-muted-foreground">{spendingNote(result)}</p>}
        </div>
      </form>
      {result && <SimulationResult result={result} />}
    </CardContent>
  </Card>
}

function spendingNote(result: Simulation) {
  if (!result.spending_months) return 'No spending recorded yet, so spending counts as $0.'
  const months = result.spending_months === 1 ? 'month' : 'months'
  return `Spending: ${dollars(result.monthly_spending_cents)} a month, the average of the last ${result.spending_months} complete ${months}.`
}
