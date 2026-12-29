import { useEffect, useRef, useState } from 'react'
import Sidebar from './components/Sidebar.jsx'
import { EMPTY_CAMPAIGN } from './data/campaignForm.js'
import { useCampaignRun } from './hooks/useCampaignRun.js'
import Campaign from './pages/Campaign.jsx'
import Dashboard from './pages/Dashboard.jsx'

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [brief, setBrief] = useState(EMPTY_CAMPAIGN)
  const { run, startRun, openRun, clearRun, makeImage } = useCampaignRun()

  // When the screen changes, go to the top and tell screen readers.
  const mainRef = useRef(null)
  const screen = page === 'campaign' && run ? run.status : page
  const previousScreen = useRef(screen)

  useEffect(() => {
    if (previousScreen.current === screen) return
    previousScreen.current = screen
    window.scrollTo(0, 0)
    mainRef.current.focus({ preventScroll: true })
  }, [screen])

  // Saved results can be opened from the dashboard, so it is safe to clear them.
  function goToNewCampaign() {
    if (run?.id) {
      clearRun()
      setBrief(EMPTY_CAMPAIGN)
    }
    setPage('campaign')
  }

  function goBackToBrief() {
    if (run.brief) setBrief(run.brief)
    clearRun()
  }

  return (
    <div className="min-h-screen lg:flex">
      <Sidebar
        page={page}
        onNavigate={(id) =>
          id === 'campaign' ? goToNewCampaign() : setPage(id)
        }
        run={run}
      />
      <main
        ref={mainRef}
        tabIndex={-1}
        className="min-w-0 grow border-ink/15 bg-cream px-5 py-8 outline-none max-lg:min-h-screen max-lg:border-t sm:px-8 lg:my-3 lg:mr-3 lg:rounded-3xl lg:border lg:px-10 lg:py-10"
      >
        <div className="mx-auto max-w-6xl">
          {page === 'dashboard' ? (
            <Dashboard
              onNewCampaign={goToNewCampaign}
              isRunning={run?.status === 'running'}
              onOpen={(id) => {
                openRun(id)
                setPage('campaign')
              }}
            />
          ) : (
            <Campaign
              brief={brief}
              onBriefChange={setBrief}
              run={run}
              onStart={() => startRun(brief)}
              onBackToBrief={goBackToBrief}
              onMakeImage={makeImage}
            />
          )}
        </div>
      </main>
    </div>
  )
}
