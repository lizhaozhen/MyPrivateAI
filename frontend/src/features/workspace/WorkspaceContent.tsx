import { HostedNotice } from './AccountControls'
import { DocumentAnalysisPreview } from '@/features/documents/DocumentAnalysisPreview'
import { Library, SetupCard } from './WorkspaceParts'
import type { useWorkspace } from './workspace'

type Workspace = ReturnType<typeof useWorkspace>

/** The Documents page: upload, analysis preview and the PDF library. */
export function WorkspaceContent({ workspace }: { workspace: Workspace }) {
  return <div className="py-8">
    <p className="mb-6 max-w-2xl text-sm leading-6 text-muted-foreground">Upload a PDF to identify its type and preview extracted bill details. Index a saved PDF so the Assistant can answer questions about it.</p>
    {workspace.hosted && <HostedNotice />}
    <SetupCard health={workspace.health} error={workspace.error} busy={workspace.busy} onUpload={workspace.uploadDocument} />
    {workspace.message && <p className={`mt-3 text-xs ${workspace.messageIsError ? 'text-destructive' : 'text-muted-foreground'}`} role="status">{workspace.message}</p>}
    {workspace.analysis && <DocumentAnalysisPreview result={workspace.analysis} />}
    <Library documents={workspace.documents} busy={workspace.busy} onAnalyze={workspace.analyzeDocument} onIndex={workspace.indexDocument} onDelete={workspace.deleteDocument} />
  </div>
}
