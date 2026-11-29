import { Footer, Header, Introduction, Library, QuestionPanel, SetupCard, Steps } from './WorkspaceParts'
import { useWorkspace } from './workspace'

export default function App() {
  const workspace = useWorkspace()
  return (
    <main className="mx-auto max-w-6xl px-5 sm:px-11">
      <Header health={workspace.health} />
      <Introduction health={workspace.health} />
      <SetupCard health={workspace.health} error={workspace.error} busy={workspace.busy} onUpload={workspace.uploadDocument} />
      {workspace.message && <p className={`my-3 rounded-lg px-3.5 py-3 text-xs leading-5 ${workspace.messageIsError ? 'bg-[#fbefed] text-[#8b3931]' : 'bg-[#edf4ed] text-[#53654e]'}`} role="status">{workspace.message}</p>}
      <Library documents={workspace.documents} busy={workspace.busy}
        onIndex={workspace.indexDocument} onDelete={workspace.deleteDocument} />
      <QuestionPanel documents={workspace.documents} busy={workspace.busy}
        answer={workspace.answer} health={workspace.health} onAsk={workspace.askQuestion} />
      <Steps />
      <Footer health={workspace.health} />
    </main>
  )
}
