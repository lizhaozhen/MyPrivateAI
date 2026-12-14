import { ArrowUpRight, Bot, CreditCard, FileText, Landmark, LayoutGrid, MessageSquare, Wallet, type LucideIcon } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { HostedNotice } from './AccountControls'
import { DocumentAnalysisPreview } from '@/features/documents/DocumentAnalysisPreview'
import { Library, SetupCard } from './WorkspaceParts'
import type { SectionId } from '@/lib/routes'
import { providerName, type useWorkspace } from './workspace'

type Workspace = ReturnType<typeof useWorkspace>
type Props = { section: Exclude<SectionId, 'assistant' | 'billing' | 'finance' | 'assets'>; workspace: Workspace; onNavigate: (id: SectionId) => void }

export function WorkspaceContent({ section, workspace, onNavigate }: Props) {
  if (section === 'overview') return <Overview workspace={workspace} onNavigate={onNavigate} />
  return <Documents workspace={workspace} />
}

function Overview({ workspace, onNavigate }: Pick<Props, 'workspace' | 'onNavigate'>) {
  const indexed = workspace.documents.filter((document) => document.status === 'indexed').length
  const provider = providerName(workspace.health?.model_provider)
  return <div className="py-8">
    <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">One place for everyday life.</h2>
    <p className="mb-6 mt-2 max-w-xl text-sm text-muted-foreground">Bring personal tools together and add capabilities as you need them.</p>
    <div className="mb-8 grid gap-4 sm:grid-cols-3">
      <Stat label="Documents" value={String(workspace.documents.length)} note={`${indexed} indexed`} icon={FileText} />
      <Stat label="AI provider" value={provider} note="Configured for this workspace" icon={Bot} />
      <Stat label="Modules" value="5" note="All available" icon={LayoutGrid} />
    </div>
    <h3 className="mb-3 text-sm font-semibold">Your sections</h3>
    <div className="grid gap-4 sm:grid-cols-2">
      <ModuleCard title="Assistant" icon={MessageSquare} description="Chat to record spending and ask about your money and documents." onClick={() => onNavigate('assistant')} />
      <ModuleCard title="Documents" icon={FileText} description="Store PDFs, build a local library, and ask questions with citations." onClick={() => onNavigate('documents')} />
      <ModuleCard title="Credit Cards" icon={CreditCard} description="Review saved credit card statements, balances, and transactions." onClick={() => onNavigate('billing')} />
      <ModuleCard title="Finance" icon={Wallet} description="See monthly spending by category, from statements and manual expenses." onClick={() => onNavigate('finance')} />
      <ModuleCard title="Assets & Liabilities" icon={Landmark} description="Track what you own and owe, and watch your net worth change over time." onClick={() => onNavigate('assets')} />
    </div>
  </div>
}

function Stat({ label, value, note, icon: Icon }: { label: string; value: string; note: string; icon: LucideIcon }) {
  return <Card className="gap-2 py-5">
    <CardHeader className="flex flex-row items-center justify-between px-5">
      <CardDescription>{label}</CardDescription><Icon className="size-4 text-muted-foreground" />
    </CardHeader>
    <CardContent className="px-5">
      <strong className="block truncate text-2xl font-semibold">{value}</strong>
      <span className="text-xs text-muted-foreground">{note}</span>
    </CardContent>
  </Card>
}

function ModuleCard({ title, icon: Icon, description, onClick }: {
  title: string; icon: LucideIcon; description: string; onClick: () => void
}) {
  return <button onClick={onClick} className="group cursor-pointer rounded-xl border bg-card p-5 text-left shadow-xs transition hover:border-primary/40 hover:shadow-sm">
    <span className="flex items-center justify-between">
      <span className="grid size-9 place-items-center rounded-lg bg-accent text-accent-foreground"><Icon className="size-4" /></span>
      <ArrowUpRight className="size-4 text-muted-foreground transition group-hover:text-primary" />
    </span>
    <strong className="mb-1 mt-4 block text-sm">{title}</strong><span className="text-sm text-muted-foreground">{description}</span>
  </button>
}

function Documents({ workspace }: { workspace: Workspace }) {
  return <div className="py-8">
    <p className="mb-6 max-w-2xl text-sm leading-6 text-muted-foreground">Upload a PDF to identify its type and preview extracted bill details. Index a saved PDF so the Assistant can answer questions about it.</p>
    {workspace.hosted && <HostedNotice />}
    <SetupCard health={workspace.health} error={workspace.error} busy={workspace.busy} onUpload={workspace.uploadDocument} />
    {workspace.message && <p className={`mt-3 text-xs ${workspace.messageIsError ? 'text-destructive' : 'text-muted-foreground'}`} role="status">{workspace.message}</p>}
    {workspace.analysis && <DocumentAnalysisPreview result={workspace.analysis} />}
    <Library documents={workspace.documents} busy={workspace.busy} onAnalyze={workspace.analyzeDocument} onIndex={workspace.indexDocument} onDelete={workspace.deleteDocument} />
  </div>
}
