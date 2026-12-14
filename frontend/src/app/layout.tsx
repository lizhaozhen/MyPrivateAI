import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import App from '@/features/workspace/App'
import '@/style.css'
import { loadFromBackend } from '@/lib/serverApi'
import type { CustomerSession } from '@/lib/customerSession'
import type { Document, Health } from '@/features/workspace/workspace'

export const metadata: Metadata = {
  title: 'MyPrivateAI',
  description: 'Review bank statements and manage private documents.',
}

export const viewport: Viewport = { themeColor: '#fbfcfa' }

export default async function RootLayout({ children }: { children: ReactNode }) {
  const [health, documents, session] = await Promise.all([
    loadFromBackend<Health>('/api/health').catch(() => null),
    loadFromBackend<Document[]>('/api/documents').catch(() => null),
    loadFromBackend<CustomerSession>('/api/me').catch(() => null),
  ])
  return <html lang="en">
    <body><App initial={{ health, documents }} session={session}>{children}</App></body>
  </html>
}
