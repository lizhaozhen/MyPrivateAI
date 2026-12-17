import Link from 'next/link'
import {
  ArrowUpRight, Bot, ChartPie, CreditCard, FileText, Home, Landmark, ReceiptText, Tags, type LucideIcon,
} from 'lucide-react'
import { sectionPaths, type SectionId } from '@/lib/routes'

type Feature = { id: SectionId; title: string; icon: LucideIcon; description: string }

const groups: { title: string; features: Feature[] }[] = [
  { title: 'Spending', features: [
    { id: 'spending', title: 'Summary', icon: ChartPie, description: 'Monthly spending by category from card statements and manual expenses, filtered by months, source and category.' },
    { id: 'cards', title: 'Credit cards', icon: CreditCard, description: 'Review AI-extracted statements against the PDF and change the category of any transaction.' },
    { id: 'manual', title: 'Manual expenses', icon: ReceiptText, description: 'Record cash, transfers and direct debits, once or on a repeating schedule.' },
    { id: 'categories', title: 'Categories', icon: Tags, description: 'Edit your categories and move a bank description to one, across every statement.' },
  ] },
  { title: 'Home & wealth', features: [
    { id: 'homeLoan', title: 'Home loan', icon: Home, description: 'See the mortgage and offset over time, and simulate when the loan is paid off.' },
    { id: 'netWorth', title: 'Net worth', icon: Landmark, description: 'Record what you own and owe as dated balances and watch net worth change.' },
  ] },
  { title: 'Tools', features: [
    { id: 'assistant', title: 'Assistant', icon: Bot, description: 'Chat to record expenses and ask about your spending and documents. Changes wait for your confirmation.' },
    { id: 'documents', title: 'Documents', icon: FileText, description: 'Upload PDFs, detect credit card statements and index documents for cited answers.' },
  ] },
]

const steps = [
  'Upload a credit card statement in Documents.',
  'Check the draft in Credit cards and fix any category.',
  'Add spending that is not on a card in Manual expenses.',
  'Read the totals in Spending, and keep balances current in Net worth.',
]

export function Overview() {
  return <div className="space-y-8 py-7 sm:py-9">
    <section>
      <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">Your household money, in one private place.</h2>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
        MyPrivateAI turns bank PDF statements into spending you can review, adds the expenses that never reach a card,
        and keeps track of the home loan and net worth. AI reads the statements; every result is a draft for you to check.
      </p>
    </section>
    <section aria-labelledby="getting-started-title" className="rounded-xl border bg-card p-5">
      <h3 id="getting-started-title" className="text-sm font-semibold">Getting started</h3>
      <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-sm text-muted-foreground">
        {steps.map((step) => <li key={step}>{step}</li>)}
      </ol>
    </section>
    {groups.map((group) => <section key={group.title} aria-label={group.title}>
      <h3 className="mb-3 text-sm font-semibold">{group.title}</h3>
      <div className="grid gap-4 sm:grid-cols-2">
        {group.features.map((feature) => <FeatureCard key={feature.id} {...feature} />)}
      </div>
    </section>)}
  </div>
}

function FeatureCard({ id, title, icon: Icon, description }: Feature) {
  return <Link href={sectionPaths[id]} className="group rounded-xl border bg-card p-5 no-underline shadow-xs transition hover:border-primary/40 hover:shadow-sm">
    <span className="flex items-center justify-between">
      <span className="grid size-9 place-items-center rounded-lg bg-accent text-accent-foreground"><Icon className="size-4" /></span>
      <ArrowUpRight className="size-4 text-muted-foreground transition group-hover:text-primary" />
    </span>
    <strong className="mb-1 mt-4 block text-sm text-foreground">{title}</strong>
    <span className="text-sm text-muted-foreground">{description}</span>
  </Link>
}
