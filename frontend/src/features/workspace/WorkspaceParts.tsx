import { useState, type ChangeEvent } from 'react'
import { FileText, FileUp, Loader2, Send, Sparkles, Trash2, Upload } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { documentTypeLabels } from '@/features/documents/documentAnalysis'
import type { Answer, Document, Health } from './workspace'

type SetupProps = {
  health: Health | null
  error: boolean
  busy: boolean
  onUpload: (event: ChangeEvent<HTMLInputElement>) => void
}

export function SetupCard({ health, error, busy, onUpload }: SetupProps) {
  const title = error ? 'Connect the local API' : 'Add a PDF to your library'
  const description = error
    ? 'Start the local backend to continue. No document data has been sent.'
    : health?.model_scope === 'local'
      ? 'PDF text is sent to your configured local model for analysis.'
      : 'PDF text is sent to your configured hosted AI model for analysis.'
  const connected = health?.status === 'ok'
  return (
    <Card className="flex-row items-center gap-4 px-5 max-[700px]:flex-wrap" role="region" aria-label="Upload" aria-live="polite">
      <div className="grid size-10 shrink-0 place-items-center rounded-lg bg-accent text-accent-foreground"><Upload className="size-5" /></div>
      <div className="min-w-0 flex-1"><h2 className="text-base font-semibold">{title}</h2><p className="mt-0.5 text-sm text-muted-foreground">{description}</p></div>
      <Badge variant={connected ? 'secondary' : 'outline'}><span className={cn('size-1.5 rounded-full', connected ? 'bg-primary' : 'bg-muted-foreground')} />{connected ? 'API connected' : 'Starting'}</Badge>
      <Button asChild className={cn(busy || error ? 'pointer-events-none opacity-50' : 'cursor-pointer')}>
        <label>{busy ? <><Loader2 className="animate-spin" />Processing…</> : <><FileUp />Choose PDF</>}
          <input className="hidden" type="file" accept="application/pdf,.pdf" onChange={onUpload} disabled={busy || error} />
        </label>
      </Button>
    </Card>
  )
}

type LibraryProps = {
  documents: Document[]
  busy: boolean
  onIndex: (id: string) => void
  onAnalyze: (id: string) => void
  onDelete: (id: string) => void
}

export function Library({ documents, busy, onIndex, onAnalyze, onDelete }: LibraryProps) {
  if (!documents.length) return null
  return (
    <Card className="mt-6 gap-0 py-0" role="region" aria-label="Local PDF library">
      <div className="flex items-baseline justify-between px-5 pb-3 pt-5"><h2 className="font-semibold">Your library</h2><span className="text-xs text-muted-foreground">{documents.length} PDFs</span></div>
      {documents.map((document) => (
        <article className="flex flex-wrap items-center gap-3 border-t px-5 py-3" key={document.id}>
          <span className="grid size-9 place-items-center rounded-lg bg-muted text-muted-foreground"><FileText className="size-4" /></span>
          <span className="flex min-w-0 flex-1 flex-col gap-1"><strong className="truncate text-sm font-medium">{document.filename}</strong>
            <span className="flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
              <Badge variant="secondary">{document.document_type ? documentTypeLabels[document.document_type] : 'Unclassified'}</Badge>
              {(document.size_bytes / 1024 / 1024).toFixed(1)} MB · <DocumentStatus status={document.status} /></span>
          </span>
          <span className="flex gap-1">
            <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => onAnalyze(document.id)}
              aria-label={`Analyse ${document.filename}`}><Sparkles />Analyse</Button>
            <IndexButton document={document} busy={busy} onIndex={onIndex} />
            <Button type="button" variant="ghost" size="icon" className="size-8 text-muted-foreground hover:text-destructive" disabled={busy}
              onClick={() => onDelete(document.id)} aria-label={`Remove ${document.filename}`}><Trash2 /></Button>
          </span>
        </article>
      ))}
    </Card>
  )
}

function DocumentStatus({ status }: { status: Document['status'] }) {
  const labels = { parsed: 'Ready to index', indexing: 'Indexing…', indexed: 'Indexed', index_failed: 'Index failed' }
  const color = status === 'indexed' ? 'text-primary' : status === 'indexing'
    ? 'text-amber-700' : status === 'index_failed' ? 'font-semibold text-destructive' : ''
  return <span className={color}>{labels[status]}</span>
}

function IndexButton({ document, busy, onIndex }: { document: Document; busy: boolean; onIndex: (id: string) => void }) {
  const label = document.status === 'indexed' ? 'Reindex' : document.status === 'parsed' ? 'Index' : 'Retry index'
  return <Button type="button" variant="secondary" size="sm" disabled={busy} onClick={() => onIndex(document.id)}>{label}</Button>
}

type QuestionProps = {
  documents: Document[]
  busy: boolean
  answer: Answer | null
  health: Health | null
  onAsk: (question: string) => void
}

export function QuestionPanel({ documents, busy, answer, health, onAsk }: QuestionProps) {
  const [question, setQuestion] = useState('')
  if (!documents.length) return null
  return (
    <Card className="mt-5 px-5" role="region" aria-labelledby="ask-title">
      <div>
        <h2 id="ask-title" className="font-semibold">Ask your documents</h2>
        <p className="mt-1 text-sm text-muted-foreground">{health?.model_scope === 'local' ? 'Your local model receives your question and matching document passages.' : 'A hosted model receives your question and matching document passages.'}</p>
      </div>
      <form className="flex gap-2" onSubmit={(event) => { event.preventDefault(); onAsk(question) }}>
        <Input className="flex-1" value={question} onChange={(event) => setQuestion(event.target.value)}
          placeholder="What does this document say?" aria-label="Question" />
        <Button disabled={busy || !question.trim()}>{busy ? <><Loader2 className="animate-spin" />Thinking…</> : <><Send />Ask</>}</Button>
      </form>
      {answer && <AnswerCard answer={answer} />}
    </Card>
  )
}

function AnswerCard({ answer }: { answer: Answer }) {
  return (
    <article className="border-t pt-4">
      <h3 className="mb-2 text-sm font-semibold">Answer</h3><p className="whitespace-pre-wrap text-sm leading-relaxed">{answer.answer}</p>
      {answer.citations.map((citation, index) => (
        <details className="my-2.5 rounded-lg bg-muted px-3 py-2.5" key={`${citation.document_id}-${citation.page_number}-${index}`}>
          <summary className="cursor-pointer text-xs font-medium text-primary">[{index + 1}] {citation.filename} · page {citation.page_number}</summary>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-muted-foreground">{citation.excerpt}</p>
        </details>
      ))}
    </article>
  )
}
