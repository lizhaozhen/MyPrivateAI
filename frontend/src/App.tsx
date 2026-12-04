'use client'

import { createContext, useContext, type ReactNode } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { WorkspaceContent } from './WorkspaceContent'
import { WorkspaceShell } from './WorkspaceShell'
import { sectionForPath, sectionPaths, type SectionId } from './routes'
import { useWorkspace, type WorkspaceSnapshot } from './workspace'

const WorkspaceContext = createContext<ReturnType<typeof useWorkspace> | null>(null)

export default function App({ children, initial }: { children: ReactNode; initial: WorkspaceSnapshot }) {
  const pathname = usePathname()
  const workspace = useWorkspace(initial)
  return (
    <WorkspaceContext.Provider value={workspace}>
      <WorkspaceShell active={sectionForPath(pathname)} health={workspace.health}>
        {children}
      </WorkspaceShell>
    </WorkspaceContext.Provider>
  )
}

export function WorkspacePage({ section }: { section: Exclude<SectionId, 'billing'> }) {
  const workspace = useContext(WorkspaceContext)
  const router = useRouter()
  if (!workspace) throw new Error('Workspace layout is required.')
  return <WorkspaceContent section={section} workspace={workspace}
    onNavigate={(nextSection) => router.push(sectionPaths[nextSection])} />
}
