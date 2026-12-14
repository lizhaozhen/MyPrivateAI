import { useState, type ChangeEvent, type Dispatch, type SetStateAction } from 'react'
import { apiErrorMessage, rateLimitMessage } from '@/lib/apiErrors'
import { prepareGuestSession } from '@/lib/customerSession'
import type { DocumentAnalysis } from '@/features/documents/documentAnalysis'

export type Health = {
  status: string
  model_provider: string
  model_scope: string
  embedding_provider: string
  embedding_scope: string
  model_configuration_complete: boolean
}

export type DocumentType = 'resume' | 'identity_document' | 'credit_card_statement'
  | 'bank_statement' | 'bill' | 'invoice' | 'receipt' | 'insurance_document' | 'other' | 'unknown'

export type Document = {
  id: string
  filename: string
  size_bytes: number
  status: 'parsed' | 'indexing' | 'indexed' | 'index_failed'
  created_at: string
  document_type: DocumentType | null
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
  if (!response.ok) throw new Error(await apiErrorMessage(response))
  return response.json() as Promise<{ indexed_chunks: number }>
}

async function getJSON<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (response.status === 429) throw new Error(rateLimitMessage(response))
  if (!response.ok) throw new Error('Local API request failed.')
  return response.json() as Promise<T>
}

export type WorkspaceSnapshot = {
  health: Health | null
  documents: Document[] | null
}

export function useWorkspace(initial: WorkspaceSnapshot, refresh: () => void, hosted: boolean) {
  const { health } = initial
  const error = health === null
  const [documents, setDocuments] = useState<Document[]>(initial.documents ?? [])
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(initial.documents === null ? 'Could not load the local document list. Refresh to try again.' : '')
  const [messageIsError, setMessageIsError] = useState(initial.documents === null)
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [analysis, setAnalysis] = useState<DocumentAnalysis | null>(null)
  const actions = createActions({
    setDocuments, setBusy, setMessage, setMessageIsError, setAnswer, setAnalysis, refresh,
  })

  return { health, hosted, error, documents, busy, message, messageIsError, answer, analysis, ...actions }
}

type ActionsState = {
  refresh: () => void
  setDocuments: Dispatch<SetStateAction<Document[]>>
  setBusy: (busy: boolean) => void
  setMessage: (message: string) => void
  setMessageIsError: (error: boolean) => void
  setAnswer: (answer: Answer | null) => void
  setAnalysis: Dispatch<SetStateAction<DocumentAnalysis | null>>
}

function createActions(state: ActionsState) {
  const { setDocuments, setAnswer, setAnalysis, setMessage } = state

  return {
    uploadDocument(event: ChangeEvent<HTMLInputElement>) {
      const file = event.target.files?.[0]
      event.target.value = ''
      if (!file) return
      const form = new FormData()
      form.append('file', file)
      return runAnalysis(state, '/api/documents/analyze', form)
    },
    analyzeDocument(id: string) {
      return runAnalysis(state, `/api/documents/${id}/analyze`)
    },
    indexDocument(id: string) {
      return runAction(state, 'Creating the search index…', async () => {
        setDocuments((items) => items.map((item) => item.id === id ? { ...item, status: 'indexing' } : item))
        try {
          const result = await requestIndex(id)
          setMessage(`Index ready: ${result.indexed_chunks} text chunks.`)
        } finally {
          setDocuments(await getJSON<Document[]>('/api/documents'))
        }
      })
    },
    askQuestion(question: string) {
      setAnswer(null)
      return runAction(state, '', async () => setAnswer(await post<Answer>('/api/rag/query', {
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })))
    },
    deleteDocument(id: string) {
      return runAction(state, '', async () => {
        const response = await fetch(`/api/documents/${id}`, { method: 'DELETE' })
        if (response.status === 429) throw new Error(rateLimitMessage(response))
        if (!response.ok) throw new Error('Could not remove this document.')
        setDocuments((items) => items.filter((item) => item.id !== id))
        setAnalysis((current) => current?.document.id === id ? null : current)
      })
    },
  }
}

function runAnalysis(state: ActionsState, url: string, form?: FormData) {
  state.setAnalysis(null)
  return runAction(state, form ? 'Uploading and analysing the PDF…' : 'Analysing the saved PDF…', async () => {
    if (form) await prepareGuestSession()
    const result = await post<DocumentAnalysis>(url, form ? { body: form } : {})
    if (form) state.refresh()
    const { document, analysis_error } = result
    state.setDocuments((items) => {
      const known = items.some((item) => item.id === document.id)
      return known
        ? items.map((item) => item.id === document.id ? { ...item, document_type: document.document_type } : item)
        : [document, ...items]
    })
    state.setAnalysis(result)
    if (analysis_error) throw new Error(`PDF saved in your library. Analysis failed: ${analysis_error}`)
    state.setMessage(result.analysis?.summary.kind === 'credit_card_statement'
      ? 'Credit card statement saved to Credit Cards for review.'
      : form ? 'PDF saved and analysed.' : 'Analysis complete.')
    if (form && result.analysis?.summary.kind === 'other') {
      state.setMessage('PDF analysed. Creating its search index…')
      try {
        await requestIndex(document.id)
      } catch (error) {
        const detail = error instanceof Error ? error.message : 'Request failed.'
        throw new Error(`PDF analysed and saved. Indexing failed: ${detail}`)
      } finally {
        const documents = await getJSON<Document[]>('/api/documents').catch(() => null)
        if (documents) state.setDocuments(documents)
      }
      state.setMessage('PDF analysed and indexed.')
    }
  })
}

async function runAction(state: ActionsState, message: string, action: () => Promise<void>) {
  state.setBusy(true)
  state.setMessage(message)
  state.setMessageIsError(false)
  try {
    await action()
  } catch (error) {
    state.setMessageIsError(true)
    state.setMessage(error instanceof Error ? error.message : 'Request failed.')
  } finally {
    state.setBusy(false)
  }
}

async function post<T>(url: string, options: RequestInit): Promise<T> {
  const response = await fetch(url, { ...options, method: 'POST' })
  if (!response.ok) throw new Error(await apiErrorMessage(response))
  return response.json() as Promise<T>
}

const providerNames: Record<string, string> = { openai: 'OpenAI', ollama: 'Ollama', anthropic: 'Anthropic', azure: 'Azure OpenAI' }

/** A readable name for the configured model provider, such as OpenAI for openai. */
export function providerName(provider: string | undefined) {
  if (!provider) return 'Not configured'
  return providerNames[provider] ?? provider.charAt(0).toUpperCase() + provider.slice(1)
}
