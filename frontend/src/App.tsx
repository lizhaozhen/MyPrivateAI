import { Footer, Header, Introduction, Library, QuestionPanel, SetupCard, Steps } from './WorkspaceParts'
import { useWorkspace } from './workspace'
import './style.css'

export default function App() {
  const workspace = useWorkspace()
  return (
    <main className="shell">
      <Header />
      <Introduction />
      <SetupCard health={workspace.health} error={workspace.error} busy={workspace.busy} onUpload={workspace.uploadDocument} />
      {workspace.message && <p className="notice" role="status">{workspace.message}</p>}
      <Library documents={workspace.documents} onDelete={workspace.deleteDocument} />
      <QuestionPanel documents={workspace.documents} busy={workspace.busy}
        answer={workspace.answer} onAsk={workspace.askQuestion} />
      <Steps />
      <Footer health={workspace.health} />
    </main>
  )
}
