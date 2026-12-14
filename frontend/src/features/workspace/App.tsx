'use client'

import { createContext, useContext, type ReactNode } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import type { CustomerSession } from '@/lib/customerSession'
import { WorkspaceContent } from './WorkspaceContent'
import { WorkspaceShell } from './WorkspaceShell'
import { sectionForPath, sectionPaths, type SectionId } from '@/lib/routes'
import { useWorkspace, type WorkspaceSnapshot } from './workspace'

const WorkspaceContext = createContext<ReturnType<typeof useWorkspace> | null>(null)

export default function App({ children, initial, session }: {
  children: ReactNode; initial: WorkspaceSnapshot; session: CustomerSession | null
}) {
  const pathname = usePathname()
  const router = useRouter()
  const workspace = useWorkspace(initial, router.refresh, session?.hosted ?? false)
  return (
    <WorkspaceContext.Provider value={workspace}>
      <WorkspaceShell active={sectionForPath(pathname)} health={workspace.health} session={session}>
        {children}
      </WorkspaceShell>
    </WorkspaceContext.Provider>
  )
}

export function WorkspacePage({ section }: { section: Exclude<SectionId, 'assistant' | 'billing' | 'finance' | 'assets'> }) {
  const workspace = useContext(WorkspaceContext)
  const router = useRouter()
  if (!workspace) throw new Error('Workspace layout is required.')
  return <WorkspaceContent section={section} workspace={workspace}
    onNavigate={(nextSection) => router.push(sectionPaths[nextSection])} />
}
