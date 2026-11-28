import { useState, type ChangeEvent } from 'react'
import type { Answer, Document, Health } from './workspace'

export function Header() {
  return (
    <header className="topbar">
      <a className="brand" href="#" aria-label="MyPrivateAI home">
        <span className="brand-mark">M</span><span>MyPrivateAI</span>
      </a>
      <span className="privacy"><span className="dot" /> OPENAI HOSTED MODEL</span>
    </header>
  )
}

export function Introduction() {
  return (
    <section className="hero">
      <p className="eyebrow">YOUR PRIVATE KNOWLEDGE SPACE</p>
      <h1>Everything you know,<br /><em>within reach.</em></h1>
      <p className="intro">PDFs are stored locally. Text chunks, questions, and matching passages are sent to OpenAI for embeddings and answers.</p>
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
    : 'PDF text is extracted locally, then sent to OpenAI to create search embeddings.'
  const status = health?.status === 'ok' ? 'API CONNECTED' : 'STARTING'
  return (
    <section className="setup-card" aria-live="polite">
      <div className="card-icon">✳</div>
      <div className="setup-copy"><h2>{title}</h2><p>{description}</p></div>
      <label className={`upload-button ${busy || error ? 'disabled' : ''}`}>
        {busy ? 'PROCESSING…' : 'CHOOSE PDF'}
        <input type="file" accept="application/pdf,.pdf" onChange={onUpload} disabled={busy || error} />
      </label>
      <span className={`status-pill ${health?.status === 'ok' ? 'ready' : ''}`}>
        <span className="dot" /> {status}
      </span>
    </section>
  )
}

type LibraryProps = { documents: Document[]; onDelete: (id: string) => void }

export function Library({ documents, onDelete }: LibraryProps) {
  if (!documents.length) return null
  return (
    <section className="library" aria-label="Local PDF library">
      <div className="library-heading"><h2>Your library</h2><span>{documents.length} PDFs</span></div>
      {documents.map((document) => (
        <article className="document-row" key={document.id}>
          <span className="file-icon">PDF</span>
          <span className="document-name"><strong>{document.filename}</strong>
            <small>{(document.size_bytes / 1024 / 1024).toFixed(1)} MB · {document.status}</small>
          </span>
          <button className="remove-button" onClick={() => onDelete(document.id)}
            aria-label={`Remove ${document.filename}`}>REMOVE</button>
        </article>
      ))}
    </section>
  )
}

type QuestionProps = {
  documents: Document[]
  busy: boolean
  answer: Answer | null
  onAsk: (question: string) => void
}

export function QuestionPanel({ documents, busy, answer, onAsk }: QuestionProps) {
  const [question, setQuestion] = useState('')
  if (!documents.length) return null
  return (
    <section className="question-panel">
      <h2>Ask your documents</h2>
      <p>OpenAI receives your question and matching document passages to generate an answer.</p>
      <form onSubmit={(event) => { event.preventDefault(); onAsk(question) }}>
        <input value={question} onChange={(event) => setQuestion(event.target.value)}
          placeholder="What does this document say?" aria-label="Question" />
        <button disabled={busy || !question.trim()}>{busy ? 'THINKING…' : 'ASK'}</button>
      </form>
      {answer && <AnswerCard answer={answer} />}
    </section>
  )
}

function AnswerCard({ answer }: { answer: Answer }) {
  return (
    <article className="answer-card">
      <h3>Answer</h3><p>{answer.answer}</p>
      {answer.citations.map((citation, index) => (
        <details key={`${citation.document_id}-${citation.page_number}-${index}`}>
          <summary>[{index + 1}] {citation.filename} · page {citation.page_number}</summary>
          <p>{citation.excerpt}</p>
        </details>
      ))}
    </article>
  )
}

export function Steps() {
  return (
    <section className="steps" aria-label="Getting started">
      <article className="step-card active"><span className="step-number">01</span>
        <span className="step-icon">▤</span><h3>Bring in a document</h3>
        <p>Upload and index a PDF in your library.</p><span className="step-state">AVAILABLE</span>
      </article>
      <article className="step-card"><span className="step-number">02</span>
        <span className="step-icon">⌕</span><h3>Ask a question</h3>
        <p>Find answers grounded in your files.</p><span className="step-state muted">AVAILABLE</span>
      </article>
      <article className="step-card"><span className="step-number">03</span>
        <span className="step-icon">↗</span><h3>Follow the sources</h3>
        <p>Inspect the cited page and passage.</p><span className="step-state muted">AVAILABLE</span>
      </article>
    </section>
  )
}

export function Footer({ health }: { health: Health | null }) {
  const model = health?.model_configuration_complete
    ? `${health.model_scope.toUpperCase()} · ${health.model_provider.toUpperCase()}`
    : 'MODEL NOT CONFIGURED'
  return (
    <footer><span>LOCAL-FIRST BY DEFAULT</span><span className="footer-divider" />
      <span>FILES STORED LOCALLY</span><span className="model-state">{model}</span>
    </footer>
  )
}
