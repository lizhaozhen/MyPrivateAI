import Link from 'next/link'
import type { ReactNode } from 'react'
import {
  Bot, ChartPie, CreditCard, FileText, Home, Landmark, LayoutDashboard, ReceiptText, Sparkles, Tags, type LucideIcon,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { sectionPaths, type SectionId } from '@/lib/routes'
import type { CustomerSession } from '@/lib/customerSession'
import { AccountControls, AccountFeedback, HostedNotice } from './AccountControls'
import { providerName, type Health } from './workspace'

type Props = { active: SectionId; health: Health | null; session: CustomerSession | null; children: ReactNode }
type NavItem = { id: SectionId; label: string; icon: LucideIcon }

const groups: { title: string; items: NavItem[] }[] = [
  { title: '', items: [{ id: 'overview', label: 'Overview', icon: LayoutDashboard }] },
  { title: 'Spending', items: [
    { id: 'spending', label: 'Summary', icon: ChartPie }, { id: 'cards', label: 'Credit cards', icon: CreditCard },
    { id: 'manual', label: 'Manual expenses', icon: ReceiptText }, { id: 'categories', label: 'Categories', icon: Tags },
  ] },
  { title: 'Home & wealth', items: [
    { id: 'homeLoan', label: 'Home loan', icon: Home }, { id: 'netWorth', label: 'Net worth', icon: Landmark },
  ] },
  { title: 'Tools', items: [
    { id: 'assistant', label: 'Assistant', icon: Bot }, { id: 'documents', label: 'Documents', icon: FileText },
  ] },
]

const pageTitles: Partial<Record<SectionId, string>> = { spending: 'Spending', cards: 'Spending · Credit cards',
  manual: 'Spending · Manual expenses', categories: 'Spending · Categories' }

export function WorkspaceShell({ active, health, session, children }: Props) {
  return (
    <div className="min-h-screen md:flex">
      <aside className="flex w-full flex-col border-b bg-sidebar px-3 py-4 md:fixed md:inset-y-0 md:w-60 md:border-b-0 md:border-r">
        <Brand />
        <nav className="mt-6 flex-1" aria-label="Main navigation">
          {groups.map((group) => <NavGroup key={group.title || 'main'} {...group} active={active} />)}
        </nav>
        <ProviderCard health={health} />
      </aside>
      <main className="min-w-0 flex-1 px-5 pb-12 md:ml-60 md:px-10">
        <PageHeader active={active} health={health} session={session} />
        <div className="mx-auto max-w-[1100px]">
          {session?.hosted && session.kind !== 'registered' && active !== 'documents' &&
            <div className="mt-4"><HostedNotice /></div>}
          <AccountFeedback />
          {children}
        </div>
      </main>
    </div>
  )
}

function Brand() {
  return <div className="flex items-center gap-2.5 px-2">
    <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-foreground"><Sparkles className="size-4" /></span>
    <span className="font-semibold tracking-tight">MyPrivateAI</span>
  </div>
}

function NavGroup({ title, items, active }: { title: string; items: NavItem[]; active: SectionId }) {
  return <section className="mb-5">
    {title && <p className="mb-1 px-2 text-xs font-medium text-muted-foreground">{title}</p>}
    {items.map(({ id, label, icon: Icon }) => <Link key={id} href={sectionPaths[id]}
      aria-current={active === id ? 'page' : undefined}
      className={cn('mb-0.5 flex items-center gap-2.5 rounded-md px-2 py-2 text-sm no-underline transition-colors',
        active === id ? 'bg-sidebar-accent font-medium text-sidebar-accent-foreground' : 'text-sidebar-foreground/80 hover:bg-sidebar-accent/60')}>
      <Icon className="size-4" />{label}
    </Link>)}
  </section>
}

function ProviderCard({ health }: { health: Health | null }) {
  return <div className="rounded-lg border bg-card p-3 text-xs">
    <p className="font-medium text-muted-foreground">AI provider</p>
    <p className="mt-1 font-medium">{providerName(health?.model_provider)}</p>
  </div>
}

function PageHeader({ active, health, session }: Pick<Props, 'active' | 'health' | 'session'>) {
  const label = pageTitles[active] ?? groups.flatMap((group) => group.items).find((item) => item.id === active)?.label ?? 'Overview'
  const ready = health?.model_configuration_complete
  return <header className="flex h-16 items-center justify-between border-b">
    <h1 className="m-0 text-base font-semibold">{label}</h1>
    <div className="flex items-center gap-3">
      <Badge variant={ready ? 'secondary' : 'outline'} className="hidden sm:inline-flex">
        {ready ? `${health.model_scope} · ${providerName(health.model_provider)}` : 'Model not configured'}
      </Badge>
      <AccountControls session={session} />
    </div>
  </header>
}
