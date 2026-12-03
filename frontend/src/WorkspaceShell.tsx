import type { ReactNode } from 'react'
import type { Health } from './workspace'

export type SectionId = 'overview' | 'documents' | 'billing' | 'finance' | 'jobs' | 'tasks'
type Props = { active: SectionId; health: Health | null; onNavigate: (id: SectionId) => void; children: ReactNode }

const groups: { title: string; items: { id: SectionId; label: string; icon: string }[] }[] = [
  { title: 'WORKSPACE', items: [{ id: 'overview', label: 'Overview', icon: '⌂' }, { id: 'documents', label: 'Documents', icon: '▤' }] },
  { title: 'LIFE ADMIN', items: [{ id: 'billing', label: 'Bills', icon: '▣' }, { id: 'finance', label: 'Finance', icon: '$' }] },
  { title: 'WORK', items: [{ id: 'jobs', label: 'Jobs', icon: '↗' }, { id: 'tasks', label: 'Tasks', icon: '✓' }] },
]

export function WorkspaceShell({ active, health, onNavigate, children }: Props) {
  const provider = health?.model_provider.toUpperCase() ?? 'MODEL SETUP'
  return (
    <div className="min-h-screen md:flex">
      <aside className="flex w-full flex-col border-r border-divider bg-white px-4 py-5 md:fixed md:min-h-screen md:w-[238px]">
        <Brand />
        <nav className="mt-9 flex-1" aria-label="Main navigation">
          {groups.map((group) => <NavGroup key={group.title} {...group} active={active} onNavigate={onNavigate} />)}
        </nav>
        <div className="rounded-xl bg-paper p-3 text-[11px] text-muted">
          <span className="mb-1 block font-mono text-[9px] tracking-wider text-brand">AI PROVIDER</span>{provider}
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-5 pb-12 md:ml-[238px] md:px-10">
        <PageHeader active={active} health={health} />
        <div className="mx-auto max-w-[1050px]">{children}</div>
      </main>
    </div>
  )
}

function Brand() {
  return <div className="flex items-center gap-3 px-1">
    <span className="grid size-9 place-items-center rounded-[11px_11px_11px_3px] bg-brand font-serif text-xl text-white">M</span>
    <span className="font-semibold tracking-tight">MyPrivateAI</span>
  </div>
}

function NavGroup({ title, items, active, onNavigate }: {
  title: string; items: { id: SectionId; label: string; icon: string }[]
  active: SectionId; onNavigate: (id: SectionId) => void
}) {
  return <section className="mb-6">
    <p className="mb-2 px-2 font-mono text-[9px] tracking-[.12em] text-[#969c92]">{title}</p>
    {items.map((item) => <button key={item.id} onClick={() => onNavigate(item.id)}
      aria-current={active === item.id ? 'page' : undefined}
      className={`mb-1 flex w-full cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-left text-[13px] ${active === item.id ? 'bg-[#edf4ed] font-medium text-brand' : 'bg-transparent text-[#626a60] hover:bg-paper'}`}>
      <span className="w-4 text-center text-base">{item.icon}</span>{item.label}
    </button>)}
  </section>
}

function PageHeader({ active, health }: { active: SectionId; health: Health | null }) {
  const label = groups.flatMap((group) => group.items).find((item) => item.id === active)?.label ?? 'Overview'
  const status = health?.model_configuration_complete ? `${health.model_scope} · ${health.model_provider}` : 'Model not configured'
  return <header className="flex h-[82px] items-center justify-between border-b border-divider">
    <h1 className="m-0 text-lg font-semibold tracking-tight">{label}</h1>
    <span className="font-mono text-[9px] uppercase tracking-wider text-muted">{status}</span>
  </header>
}
