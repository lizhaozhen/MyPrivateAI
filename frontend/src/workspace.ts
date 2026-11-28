import { useEffect, useState, type ChangeEvent } from 'react'

export type Health = {
  status: string
  model_provider: string
  model_scope: string
  model_configuration_complete: boolean
}

export type Document = {
  id: string
  filename: string
  size_bytes: number
  status: string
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
  const [answer, setAnswer] = useState<Answer | null>(null)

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
    setMessage('')
    try {
      const form = new FormData()
      form.append('file', file)
      const response = await fetch('/api/documents', { method: 'POST', body: form })
      if (!response.ok) throw new Error(await errorMessage(response))
      const document = await response.json() as Document
      const indexed = await fetch(`/api/documents/${document.id}/index`, { method: 'POST' })
      if (!indexed.ok) throw new Error(`PDF saved, but indexing failed: ${await errorMessage(indexed)}`)
      setMessage('PDF uploaded and indexed. Its text is sent to OpenAI for embeddings.')
      refreshDocuments()
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Upload failed.')
    } finally {
      setBusy(false)
    }
  }

  async function askQuestion(question: string) {
    setBusy(true)
    setMessage('')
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

  return { health, error, documents, busy, message, answer, uploadDocument, deleteDocument, askQuestion }
}

async function errorMessage(response: Response) {
  const payload = await response.json().catch(() => ({})) as { detail?: string }
  return payload.detail ?? `Request failed (${response.status}).`
}
