import { DocumentAnalysisPreview } from './DocumentAnalysisPreview'
import { BillingDashboard } from './BillingDashboard'
import { Library, QuestionPanel, SetupCard } from './WorkspaceParts'
import type { SectionId } from './WorkspaceShell'
import type { useWorkspace } from './workspace'

type Workspace = ReturnType<typeof useWorkspace>
type Props = { section: SectionId; workspace: Workspace; onNavigate: (id: SectionId) => void }

export function WorkspaceContent({ section, workspace, onNavigate }: Props) {
  if (section === 'overview') return <Overview workspace={workspace} onNavigate={onNavigate} />
  if (section === 'documents') return <Documents workspace={workspace} />
  if (section === 'billing') return <BillingDashboard onOpenDocuments={() => onNavigate('documents')} />
  return <ModulePage section={section} />
}

function Overview({ workspace, onNavigate }: Pick<Props, 'workspace' | 'onNavigate'>) {
  const indexed = workspace.documents.filter((document) => document.status === 'indexed').length
  const provider = workspace.health?.model_provider ?? 'Not configured'
  return <div className="py-8">
    <p className="font-mono text-[10px] tracking-widest text-brand">YOUR PERSONAL TOOLKIT</p>
    <h2 className="mb-2 mt-3 text-3xl font-medium tracking-tight">One place for everyday life.</h2>
    <p className="mb-8 max-w-xl text-sm leading-6 text-muted">Bring personal tools together and add capabilities as you need them.</p>
    <div className="mb-8 grid gap-3 sm:grid-cols-3">
      <Stat label="Documents" value={String(workspace.documents.length)} note={`${indexed} indexed`} />
      <Stat label="AI provider" value={provider} note="Configured for this workspace" />
      <Stat label="Modules" value="6" note="3 available · 3 planned" />
    </div>
    <h3 className="mb-3 text-sm font-semibold">Your sections</h3>
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <ModuleCard title="Documents" icon="▤" status="AVAILABLE" description="Store PDFs, build a local library, and ask questions with citations." onClick={() => onNavigate('documents')} />
      <ModuleCard title="Bills" icon="▣" status="AVAILABLE" description="Review saved credit card statements, balances, and transactions." onClick={() => onNavigate('billing')} />
      <ModuleCard title="Finance" icon="$" status="PLANNED" description="Track accounts, income, spending, and personal balances." onClick={() => onNavigate('finance')} />
      <ModuleCard title="Jobs" icon="↗" status="AVAILABLE" description="Use the Chrome extension to help fill job application fields." onClick={() => onNavigate('jobs')} />
      <ModuleCard title="Tasks" icon="✓" status="PLANNED" description="Collect reminders and everyday follow-ups in one place." onClick={() => onNavigate('tasks')} />
    </div>
  </div>
}

function Stat({ label, value, note }: { label: string; value: string; note: string }) {
  return <article className="rounded-xl border border-divider bg-white p-4">
    <p className="m-0 text-xs text-muted">{label}</p><strong className="my-2 block truncate text-lg font-semibold">{value}</strong>
    <span className="text-[11px] text-muted">{note}</span>
  </article>
}

function ModuleCard({ title, icon, status, description, onClick }: {
  title: string; icon: string; status: string; description: string; onClick: () => void
}) {
  return <button onClick={onClick} className="min-h-[150px] cursor-pointer rounded-xl border border-divider bg-white p-4 text-left hover:border-[#bfd0bd]">
    <span className="flex items-center justify-between"><span className="grid size-9 place-items-center rounded-lg bg-[#eff4ed] text-lg text-brand">{icon}</span>
      <span className="font-mono text-[9px] tracking-wider text-muted">{status}</span></span>
    <strong className="mb-1 mt-4 block text-sm">{title}</strong><span className="text-xs leading-5 text-muted">{description}</span>
  </button>
}

function Documents({ workspace }: { workspace: Workspace }) {
  return <div className="py-8">
    <p className="mb-6 max-w-2xl text-sm leading-6 text-muted">Upload a PDF to identify its type and preview extracted bill details. Index a saved PDF to ask questions about it.</p>
    <SetupCard health={workspace.health} error={workspace.error} busy={workspace.busy} onUpload={workspace.uploadDocument} />
    {workspace.message && <p className={`mt-3 text-xs ${workspace.messageIsError ? 'text-red-700' : 'text-muted'}`} role="status">{workspace.message}</p>}
    {workspace.analysis && <DocumentAnalysisPreview result={workspace.analysis} />}
    <Library documents={workspace.documents} busy={workspace.busy} onAnalyze={workspace.analyzeDocument} onIndex={workspace.indexDocument} onDelete={workspace.deleteDocument} />
    <QuestionPanel documents={workspace.documents} busy={workspace.busy} answer={workspace.answer} health={workspace.health} onAsk={workspace.askQuestion} />
  </div>
}

const planned: Record<Exclude<SectionId, 'overview' | 'documents' | 'billing'>, { title: string; intro: string; items: string[] }> = {
  finance: { title: 'Personal finance', intro: 'A private overview of your accounts and everyday money.', items: ['Bank and investment account balances', 'Income and spending records', 'Import statements and review transactions'] },
  jobs: { title: 'Job applications', intro: 'Keep useful career details close while filling out applications.', items: ['Chrome extension can read application forms after site access', 'Review suggested values before applying them', 'The extension never submits the form'] },
  tasks: { title: 'Tasks & reminders', intro: 'Capture small personal follow-ups so they do not get lost.', items: ['Application and household follow-ups', 'Due dates and simple reminders', 'Links to related documents'] },
}

function ModulePage({ section }: { section: Exclude<SectionId, 'overview' | 'documents' | 'billing'> }) {
  const module = planned[section]
  return <div className="max-w-2xl py-10">
    <span className="rounded-full bg-[#edf4ed] px-3 py-1 font-mono text-[9px] tracking-wider text-brand">{section === 'jobs' ? 'EXTENSION AVAILABLE' : 'PLANNED'}</span>
    <h2 className="mb-2 mt-5 text-3xl font-medium tracking-tight">{module.title}</h2>
    <p className="mb-7 text-sm leading-6 text-muted">{module.intro}</p>
    <section className="rounded-xl border border-divider bg-white p-5">
      <h3 className="mb-4 mt-0 text-sm font-semibold">What belongs here</h3>
      {module.items.map((item) => <p className="border-t border-divider py-3 text-sm text-[#626a60]" key={item}>{item}</p>)}
    </section>
  </div>
}
