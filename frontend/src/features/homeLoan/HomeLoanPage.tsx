'use client'

import dynamic from 'next/dynamic'
import Link from 'next/link'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { dollars, type Account } from '@/features/assets/accountApi'
import { sectionPaths } from '@/lib/routes'
import { homeLoanFrom, type HomeLoan } from './homeLoan'

const LoanSimulator = dynamic(() => import('./LoanSimulator').then((module) => module.LoanSimulator), { ssr: false })

const lines = [
  { key: 'loan', label: 'Loan balance', color: 'var(--chart-5)' },
  { key: 'offset', label: 'Offset', color: 'var(--chart-2)' },
  { key: 'net', label: 'Owed after offset', color: 'var(--chart-1)' },
] as const

export function HomeLoanPage({ accounts }: { accounts: Account[] | null }) {
  if (!accounts) return <p role="alert" className="py-8 text-sm text-destructive">Could not load your home loan. Refresh to try again.</p>
  const loan = homeLoanFrom(accounts)
  return <section className="space-y-6 py-7 sm:py-9" aria-labelledby="home-loan-title">
    <div>
      <h2 id="home-loan-title" className="text-2xl font-semibold tracking-tight sm:text-3xl">Home loan</h2>
      <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
        From the mortgage and offset accounts in <Link href={sectionPaths.netWorth} className="font-medium text-primary">Net worth</Link>.
        Record a new balance there whenever you check the loan.
      </p>
    </div>
    {loan.loans.length ? <LoanDetail loan={loan} /> : <Card className="gap-0 px-5">
      <p className="text-sm font-medium" role="status">No home loan yet</p>
      <p className="mt-2 text-sm text-muted-foreground">Add a liability of type Mortgage, and your offset account as an asset of type Offset account.</p>
      <Link href={sectionPaths.netWorth} className="mt-3 inline-block text-sm font-medium text-primary">Open Net worth</Link>
    </Card>}
  </section>
}

function LoanDetail({ loan }: { loan: HomeLoan }) {
  const stats = [['Loan balance', loan.loan_cents], ['Offset', loan.offset_cents], ['Owed after offset', loan.net_cents]] as const
  return <>
    <div className="grid gap-4 sm:grid-cols-3">
      {stats.map(([label, cents]) => <Card key={label} className="gap-1 px-5 py-5">
        <p className="m-0 text-sm text-muted-foreground">{label}</p>
        <strong className="block text-2xl font-semibold tabular-nums">{dollars(cents)}</strong>
      </Card>)}
    </div>
    {loan.history.length > 1 && <Card>
      <CardHeader><CardTitle>Balance over time</CardTitle>
        <CardDescription>Each balance holds until you record the next one.</CardDescription></CardHeader>
      <CardContent><LoanChart loan={loan} /></CardContent>
    </Card>}
    <Card className="gap-0 px-5 py-2">
      <ul className="divide-y text-sm">
        {[...loan.loans, ...loan.offsets].map((account) => <li key={account.id} className="flex items-center gap-4 py-3">
          <span className="flex-1 font-medium">{account.name}</span>
          <span className="text-xs text-muted-foreground">{account.kind === 'offset' ? 'Offset' : 'Mortgage'} · updated {account.as_of}</span>
          <span className="w-32 text-right font-medium tabular-nums">{dollars(account.balance_cents)}</span>
        </li>)}
      </ul>
    </Card>
    <LoanSimulator />
  </>
}

function LoanChart({ loan }: { loan: HomeLoan }) {
  const rows = loan.history.map((point) => ({
    as_of: point.as_of, loan: point.loan_cents / 100, offset: point.offset_cents / 100, net: point.net_cents / 100,
  }))
  return <div className="h-64 w-full" aria-hidden="true">
    <ResponsiveContainer>
      <LineChart data={rows} margin={{ top: 8, right: 8, left: 4, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" />
        <XAxis dataKey="as_of" tickLine={false} axisLine={false} fontSize={12} />
        <YAxis tickLine={false} axisLine={false} fontSize={12} width={72} tickFormatter={(value: number) => dollars(value * 100)} />
        <Tooltip formatter={(value, name) => [dollars(Math.round(Number(value) * 100)), lines.find((line) => line.key === name)?.label ?? name]} />
        {lines.map((line) => <Line key={line.key} dataKey={line.key} stroke={line.color} dot={false} type="stepAfter"
          strokeWidth={line.key === 'net' ? 2.5 : 1.5} />)}
      </LineChart>
    </ResponsiveContainer>
  </div>
}
