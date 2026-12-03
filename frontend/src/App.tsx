import { useState } from 'react'
import { WorkspaceContent } from './WorkspaceContent'
import { WorkspaceShell, type SectionId } from './WorkspaceShell'
import { useWorkspace } from './workspace'

export default function App() {
  const [section, setSection] = useState<SectionId>('overview')
  const workspace = useWorkspace()
  return (
    <WorkspaceShell active={section} health={workspace.health} onNavigate={setSection}>
      <WorkspaceContent section={section} workspace={workspace} onNavigate={setSection} />
    </WorkspaceShell>
  )
}
