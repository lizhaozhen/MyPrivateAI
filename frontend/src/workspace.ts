import { useEffect, useState, type ChangeEvent } from 'react'

export type Health = {
  status: string
  model_provider: string
  model_scope: string
  embedding_provider: string
  embedding_scope: string
  model_configuration_complete: boolean
}

export type Document = {
  id: string
  filename: string
  size_bytes: number
  status: 'parsed' | 'indexing' | 'indexed' | 'index_failed'
  created_at: string
}

export type Citation = {
  document_id: string
  filename: string
  page_number: number
  excerpt: string
  distance: number
}

export type Answer = { answer: string; citations: Citation[] }

async function requestIndex(documentId: string) {
  const response = await fetch(`/api/documents/${documentId}/index`, { method: 'POST' })
  if (!response.ok) throw new Error(await errorMessage(response))
  return response.json() as Promise<{ indexed_chunks: number }>
}

async function getJSON<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) throw new Error('Local API request failed.')
  return response.json() as Promise<T>
}

export function useWorkspace() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)
  const [documents, setDocuments] = useState<Document[]>([])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [messageIsError, setMessageIsError] = useState(false)
  const [answer, setAnswer] = useState<Answer | null>(null)

  function setDocumentStatus(id: string, status: Document['status']) {
    setDocuments((current) => current.map((document) =>
      document.id === id ? { ...document, status } : document))
  }

  function refreshDocuments() {
    getJSON<Document[]>('/api/documents')
      .then(setDocuments)
      .catch(() => setMessage('Could not load the local document list.'))
  }

  useEffect(() => {
    getJSON<Health>('/api/health').then(setHealth).catch(() => setError(true))
    refreshDocuments()
  }, [])

  async function uploadDocument(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setBusy(true)
    setMessage('Uploading and preparing the PDF locally…')
    setMessageIsError(false)
    try {
      const form = new FormData()
      form.append('file', file)
      const response = await fetch('/api/documents', { method: 'POST', body: form })
      if (!response.ok) throw new Error(`Upload or PDF processing failed: ${await errorMessage(response)}`)
      const document = await response.json() as Document
      setDocuments((current) => [document, ...current.filter((item) => item.id !== document.id)])
      setDocumentStatus(document.id, 'indexing')
      setMessage('PDF parsed and saved locally. Creating its search index…')
      const result = await requestIndex(document.id)
      setMessage(`Index ready: ${result.indexed_chunks} text chunks.`)
    } catch (cause) {
      setMessageIsError(true)
      setMessage(cause instanceof Error ? cause.message : 'Upload failed.')
    } finally {
      refreshDocuments()
      setBusy(false)
    }
  }

  async function indexDocument(id: string) {
    setBusy(true)
    setMessage('Creating the search index…')
    setMessageIsError(false)
    setDocumentStatus(id, 'indexing')
    try {
      const result = await requestIndex(id)
      setMessage(`Index ready: ${result.indexed_chunks} text chunks.`)
    } catch (cause) {
      setMessageIsError(true)
      setMessage(cause instanceof Error ? `Indexing failed: ${cause.message}` : 'Indexing failed.')
    } finally {
      refreshDocuments()
      setBusy(false)
    }
  }

  async function askQuestion(question: string) {
    setBusy(true)
    setMessage('')
    setMessageIsError(false)
    setAnswer(null)
    try {
      const response = await fetch('/api/rag/query', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })
      if (!response.ok) throw new Error(await errorMessage(response))
      setAnswer(await response.json() as Answer)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Question failed.')
    } finally {
      setBusy(false)
    }
  }

  async function deleteDocument(id: string) {
    try {
      const response = await fetch(`/api/documents/${id}`, { method: 'DELETE' })
      if (!response.ok) throw new Error()
      refreshDocuments()
    } catch {
      setMessage('Could not remove this document.')
    }
  }

  return { health, error, documents, busy, message, messageIsError, answer,
    uploadDocument, indexDocument, deleteDocument, askQuestion }
}

async function errorMessage(response: Response) {
  const payload = await response.json().catch(() => ({})) as { detail?: string }
  return payload.detail ?? `Request failed (${response.status}).`
}
