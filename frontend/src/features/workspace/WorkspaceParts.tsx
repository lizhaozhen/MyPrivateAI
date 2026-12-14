import { useState, type ChangeEvent } from 'react'
import { documentTypeLabels } from '@/features/documents/documentAnalysis'
import type { Answer, Document, Health } from './workspace'

export function Header({ health }: { health: Health | null }) {
  const model = health?.model_provider.toUpperCase() ?? 'MODEL'
  const scope = health?.model_scope.toUpperCase() ?? 'CONFIGURING'
  return (
    <header className="flex h-[82px] items-center justify-between border-b border-border">
      <a className="flex items-center gap-[11px] font-bold tracking-[-0.03em] text-foreground no-underline" href="#" aria-label="MyPrivateAI home">
        <span className="grid size-[29px] place-items-center rounded-[9px_9px_9px_3px] bg-primary font-serif text-[17px] text-white">M</span><span>MyPrivateAI</span>
      </a>
      <span className="flex items-center gap-[9px] font-mono text-[10px] tracking-[.08em] text-[#70786f]"><span className="inline-block size-[7px] rounded-full bg-[#8d9a88]" /> {model} {scope} MODEL</span>
    </header>
  )
}

export function Introduction({ health }: { health: Health | null }) {
  const local = health?.model_scope === 'local' && health.embedding_scope === 'local'
  const description = local
    ? 'PDFs, text chunks, questions, and answers stay on this device with local models.'
    : 'PDFs are stored locally. Text chunks, questions, and matching passages are sent to hosted models.'
  return (
    <section className="pb-12 pt-[75px]">
      <p className="mb-[19px] font-mono text-[10px] tracking-[.08em] text-primary">YOUR PRIVATE KNOWLEDGE SPACE</p>
      <h1 className="m-0 text-[clamp(42px,6vw,66px)] font-medium leading-[1.08] tracking-[-.055em]">Everything you know,<br /><em className="font-serif font-medium text-primary">within reach.</em></h1>
      <p className="mt-[19px] max-w-[470px] text-[15px] leading-[1.7] text-muted-foreground">{description}</p>
    </section>
  )
}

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
  const status = health?.status === 'ok' ? 'API CONNECTED' : 'STARTING'
  return (
    <section className="flex items-center gap-[17px] rounded-xl border border-[#dfe5dc] bg-white p-5 shadow-[0_5px_20px_#26362108] max-[700px]:flex-wrap max-[700px]:items-start" aria-live="polite">
      <div className="grid size-[42px] shrink-0 place-items-center rounded-[11px] bg-[#eff4ed] text-[22px] text-primary">✳</div>
      <div className="flex-1"><h2 className="mb-[5px] mt-0 text-[15px] font-semibold tracking-[-.02em]">{title}</h2><p className="m-0 text-[13px] text-muted-foreground">{description}</p></div>
      <label className={`inline-flex min-h-[37px] items-center justify-center whitespace-nowrap rounded-lg border border-[#dce6d9] bg-[#f7faf5] px-[13px] font-mono text-[9px] font-medium tracking-[.06em] text-[#496a50] ${busy || error ? 'cursor-not-allowed opacity-50' : 'cursor-pointer hover:bg-[#edf4ed]'}`}>
        {busy ? 'PROCESSING…' : 'CHOOSE PDF'}
        <input className="hidden" type="file" accept="application/pdf,.pdf" onChange={onUpload} disabled={busy || error} />
      </label>
      <span className={`flex items-center gap-[7px] whitespace-nowrap rounded-full bg-[#f5f6f2] px-2.5 py-2 font-mono text-[9px] tracking-[.08em] text-[#898d85] ${health?.status === 'ok' ? 'bg-[#edf4ed] text-[#52765a]' : ''}`}>
        <span className="inline-block size-[7px] rounded-full bg-[#8d9a88]" /> {status}
      </span>
    </section>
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
    <section className="mt-[30px] rounded-xl border border-border bg-white px-[22px] pb-2 pt-[21px]" aria-label="Local PDF library">
      <div className="mb-2.5 flex items-baseline justify-between"><h2 className="m-0 text-sm">Your library</h2><span className="text-[11px] text-muted-foreground">{documents.length} PDFs</span></div>
      {documents.map((document) => (
        <article className="flex items-center gap-3 border-t border-[#eef0eb] py-[13px]" key={document.id}>
          <span className="grid size-[35px] place-items-center rounded-lg bg-[#f8f0ed] font-mono text-[9px] font-medium text-[#9b6458]">PDF</span>
          <span className="flex min-w-0 flex-1 flex-col gap-[3px]"><strong className="overflow-hidden text-ellipsis whitespace-nowrap text-xs font-semibold">{document.filename}</strong>
            <small className="text-[11px] text-muted-foreground">
              <span className="font-medium text-primary">{document.document_type ? documentTypeLabels[document.document_type] : 'Unclassified'}</span>
              {' · '}{(document.size_bytes / 1024 / 1024).toFixed(1)} MB · <DocumentStatus status={document.status} /></small>
          </span>
          <button type="button" disabled={busy} onClick={() => onAnalyze(document.id)}
            className="rounded-md border border-border px-2 py-1 text-xs text-primary disabled:opacity-50"
            aria-label={`Analyse ${document.filename}`}>Analyse</button>
          <IndexButton document={document} busy={busy} onIndex={onIndex} />
          <button className="cursor-pointer border-0 bg-transparent p-[7px] font-mono text-[9px] text-[#92988e] hover:text-[#9b5148] disabled:cursor-not-allowed disabled:opacity-50" disabled={busy} onClick={() => onDelete(document.id)}
            aria-label={`Remove ${document.filename}`}>REMOVE</button>
        </article>
      ))}
    </section>
  )
}

function DocumentStatus({ status }: { status: Document['status'] }) {
  const labels = {
    parsed: 'READY TO INDEX', indexing: 'INDEXING…',
    indexed: 'INDEXED', index_failed: 'INDEX FAILED',
  }
  const color = status === 'indexed' ? 'text-[#52765a]' : status === 'indexing'
    ? 'text-[#936c2f]' : status === 'index_failed' ? 'font-bold text-[#a1463d]' : 'text-muted-foreground'
  return <span className={color}>{labels[status]}</span>
}

function IndexButton({ document, busy, onIndex }: {
  document: Document
  busy: boolean
  onIndex: (id: string) => void
}) {
  const label = document.status === 'indexed' ? 'REINDEX'
    : document.status === 'parsed' ? 'INDEX' : 'RETRY INDEX'
  return <button className="flex-none cursor-pointer rounded-[7px] border border-[#dce6d9] bg-[#f7faf5] px-[9px] py-[7px] font-mono text-[9px] text-[#496a50] disabled:cursor-not-allowed disabled:opacity-50"
    disabled={busy}
    onClick={() => onIndex(document.id)}>{label}</button>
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
    <section className="mt-5 rounded-xl border border-border bg-white p-[22px]">
      <h2 className="mb-1.5 mt-0 text-[15px]">Ask your documents</h2>
      <p className="mb-[15px] mt-0 text-xs leading-[1.5] text-muted-foreground">{health?.model_scope === 'local' ? 'Your local model receives your question and matching document passages.' : 'A hosted model receives your question and matching document passages.'}</p>
      <form className="flex gap-[9px]" onSubmit={(event) => { event.preventDefault(); onAsk(question) }}>
        <input className="min-w-0 flex-1 rounded-lg border border-border px-3 py-[11px] font-sans text-[13px]" value={question} onChange={(event) => setQuestion(event.target.value)}
          placeholder="What does this document say?" aria-label="Question" />
        <button className="cursor-pointer rounded-lg border-0 bg-primary px-[18px] font-mono text-[10px] tracking-[.08em] text-white disabled:cursor-not-allowed disabled:opacity-50" disabled={busy || !question.trim()}>{busy ? 'THINKING…' : 'ASK'}</button>
      </form>
      {answer && <AnswerCard answer={answer} />}
    </section>
  )
}

function AnswerCard({ answer }: { answer: Answer }) {
  return (
    <article className="mt-[18px] border-t border-border pt-4">
      <h3 className="mb-2 mt-0 text-sm">Answer</h3><p className="whitespace-pre-wrap text-[13px] leading-[1.65] text-[#4f554d]">{answer.answer}</p>
      {answer.citations.map((citation, index) => (
        <details className="my-2.5 rounded-lg bg-muted px-3 py-2.5" key={`${citation.document_id}-${citation.page_number}-${index}`}>
          <summary className="cursor-pointer text-xs text-primary">[{index + 1}] {citation.filename} · page {citation.page_number}</summary>
          <p className="whitespace-pre-wrap text-[13px] leading-[1.65] text-[#4f554d]">{citation.excerpt}</p>
        </details>
      ))}
    </article>
  )
}

export function Steps() {
  return (
    <section className="mt-[30px] grid grid-cols-1 gap-[15px] min-[701px]:grid-cols-3" aria-label="Getting started">
      <article className="relative min-h-[196px] rounded-xl border border-border bg-white p-[22px]"><span className="absolute right-[21px] top-[22px] font-mono text-[10px] text-[#a7ada3]">01</span>
        <span className="grid size-9 place-items-center rounded-[10px] bg-[#f1f4ee] text-[19px] text-[#687d68]">▤</span><h3 className="mb-1.5 mt-5 text-[15px] tracking-[-.02em]">Bring in a document</h3>
        <p className="text-xs leading-[1.5] text-muted-foreground">Upload and index a PDF in your library.</p><span className="absolute bottom-5 font-mono text-[9px] text-primary">AVAILABLE</span>
      </article>
      <article className="relative min-h-[196px] rounded-xl border border-border bg-white p-[22px]"><span className="absolute right-[21px] top-[22px] font-mono text-[10px] text-[#a7ada3]">02</span>
        <span className="grid size-9 place-items-center rounded-[10px] bg-[#f1f4ee] text-[19px] text-[#687d68]">⌕</span><h3 className="mb-1.5 mt-5 text-[15px] tracking-[-.02em]">Ask a question</h3>
        <p className="text-xs leading-[1.5] text-muted-foreground">Find answers grounded in your files.</p><span className="absolute bottom-5 font-mono text-[9px] text-[#a4a99f]">AVAILABLE</span>
      </article>
      <article className="relative min-h-[196px] rounded-xl border border-border bg-white p-[22px]"><span className="absolute right-[21px] top-[22px] font-mono text-[10px] text-[#a7ada3]">03</span>
        <span className="grid size-9 place-items-center rounded-[10px] bg-[#f1f4ee] text-[19px] text-[#687d68]">↗</span><h3 className="mb-1.5 mt-5 text-[15px] tracking-[-.02em]">Follow the sources</h3>
        <p className="text-xs leading-[1.5] text-muted-foreground">Inspect the cited page and passage.</p><span className="absolute bottom-5 font-mono text-[9px] text-[#a4a99f]">AVAILABLE</span>
      </article>
    </section>
  )
}

export function Footer({ health }: { health: Health | null }) {
  const model = health?.model_configuration_complete
    ? `${health.model_scope.toUpperCase()} · ${health.model_provider.toUpperCase()}`
    : 'MODEL NOT CONFIGURED'
  return (
    <footer className="mt-[55px] flex flex-wrap items-center gap-3 border-t border-border py-[18px] pb-7 font-mono text-[9px] leading-[1.8] tracking-[.08em] text-[#939990]">
      <span>LOCAL-FIRST BY DEFAULT</span><span className="size-[3px] rounded-full bg-[#b3b8af]" />
      <span>FILES STORED LOCALLY</span><span className="ml-auto text-[#828a80] max-[700px]:w-full max-[700px]:ml-0">{model}</span>
    </footer>
  )
}
