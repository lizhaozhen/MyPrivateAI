import { useEffect, useState, type ChangeEvent } from 'react'

type Health = {
  status: string
  model_provider: string
  model_scope: string
  model_configuration_complete: boolean
}

type Document = {
  id: string
  filename: string
  size_bytes: number
  status: string
  created_at: string
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)
  const [documents, setDocuments] = useState<Document[]>([])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  function refreshDocuments() {
    fetch('/api/documents')
      .then((response) => {
        if (!response.ok) throw new Error('Could not load documents')
        return response.json() as Promise<Document[]>
      })
      .then(setDocuments)
      .catch(() => setMessage('Could not load the local document list.'))
  }

  useEffect(() => {
    fetch('/api/health')
      .then((response) => {
        if (!response.ok) throw new Error('API unavailable')
        return response.json() as Promise<Health>
      })
      .then(setHealth)
      .catch(() => setError(true))
    refreshDocuments()
  }, [])

  async function uploadDocument(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setBusy(true)
    setMessage('')
    try {
      const form = new FormData()
      form.append('file', file)
      const response = await fetch('/api/documents', { method: 'POST', body: form })
      if (!response.ok) {
        const result = await response.json().catch(() => ({}))
        throw new Error(result.detail ?? 'Upload failed.')
      }
      setMessage('PDF stored locally. Text extraction and indexing are the next step.')
      refreshDocuments()
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Upload failed.')
    } finally {
      setBusy(false)
    }
  }

  async function deleteDocument(id: string) {
    setMessage('')
    try {
      const response = await fetch(`/api/documents/${id}`, { method: 'DELETE' })
      if (!response.ok) throw new Error('Could not remove this document.')
      refreshDocuments()
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Could not remove this document.')
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="MyPrivateAI home">
          <span className="brand-mark">M</span>
          <span>MyPrivateAI</span>
        </a>
        <span className="privacy"><span className="dot" /> LOCAL WORKSPACE</span>
      </header>

      <section className="hero">
        <p className="eyebrow">YOUR PRIVATE KNOWLEDGE SPACE</p>
        <h1>Everything you know,<br /><em>within reach.</em></h1>
        <p className="intro">A quiet place to explore your own documents. Your files and questions stay on this device.</p>
      </section>

      <section className="setup-card" aria-live="polite">
        <div className="card-icon">✳</div>
        <div className="setup-copy">
          <h2>{error ? 'Connect the local API' : 'Add a PDF to your library'}</h2>
          <p>{error ? 'Start the local backend to continue. No document data has been sent.' : 'PDFs are stored on this device. Parsing and search are coming in the next step.'}</p>
        </div>
        <label className={`upload-button ${busy || error ? 'disabled' : ''}`}>
          {busy ? 'SAVING…' : 'CHOOSE PDF'}
          <input type="file" accept="application/pdf,.pdf" onChange={uploadDocument} disabled={busy || error} />
        </label>
        <span className={`status-pill ${health?.status === 'ok' ? 'ready' : ''}`}>
          <span className="dot" /> {health?.status === 'ok' ? 'API CONNECTED' : 'STARTING'}
        </span>
      </section>

      {message && <p className="notice" role="status">{message}</p>}

      {documents.length > 0 && (
        <section className="library" aria-label="Local PDF library">
          <div className="library-heading"><h2>Your library</h2><span>{documents.length} PDF{documents.length === 1 ? '' : 's'}</span></div>
          {documents.map((document) => (
            <article className="document-row" key={document.id}>
              <span className="file-icon">PDF</span>
              <span className="document-name"><strong>{document.filename}</strong><small>{(document.size_bytes / 1024 / 1024).toFixed(1)} MB · {document.status}</small></span>
              <button className="remove-button" onClick={() => deleteDocument(document.id)} aria-label={`Remove ${document.filename}`}>REMOVE</button>
            </article>
          ))}
        </section>
      )}

      <section className="steps" aria-label="Getting started">
        <article className="step-card active">
          <span className="step-number">01</span>
          <span className="step-icon">▤</span>
          <h3>Bring in a document</h3>
          <p>Add a PDF to your private library.</p>
          <span className="step-state">UP NEXT <span>↗</span></span>
        </article>
        <article className="step-card">
          <span className="step-number">02</span>
          <span className="step-icon">⌕</span>
          <h3>Ask a question</h3>
          <p>Find answers grounded in your files.</p>
          <span className="step-state muted">COMING SOON</span>
        </article>
        <article className="step-card">
          <span className="step-number">03</span>
          <span className="step-icon">↗</span>
          <h3>Follow the sources</h3>
          <p>See where each answer comes from.</p>
          <span className="step-state muted">COMING SOON</span>
        </article>
      </section>

      <footer>
        <span>MADE FOR YOUR DEVICE</span>
        <span className="footer-divider" />
        <span>NOTHING LEAVES THIS MACHINE</span>
        <span className="model-state">{health?.model_configuration_complete ? `${health.model_scope.toUpperCase()} · ${health.model_provider.toUpperCase()}` : 'MODEL NOT CONFIGURED'}</span>
      </footer>
    </main>
  )
}
