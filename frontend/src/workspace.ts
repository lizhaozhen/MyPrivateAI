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
      if (!response.ok) throw new Error((await response.json()).detail ?? 'Upload failed.')
      setMessage('PDF parsed locally and text chunks stored. Embedding and search are next.')
      refreshDocuments()
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Upload failed.')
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

  return { health, error, documents, busy, message, uploadDocument, deleteDocument }
}
