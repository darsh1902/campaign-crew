import { FolderOpen, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { VERDICTS } from '../data/verdicts.js'
import { deleteCampaign, listCampaigns } from '../services/api.js'
import Button from './Button.jsx'

// The backend refuses to delete on the live site.
const CAN_DELETE = import.meta.env.DEV

const SMALL = 'px-4 py-2 text-sm'

function formatDate(text) {
  return new Date(text).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

function CampaignRow({ campaign, canOpen, onOpen, onDeleted }) {
  const [isConfirming, setIsConfirming] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState('')
  const { id, product_name: name, score, verdict } = campaign

  async function confirmDelete() {
    setIsDeleting(true)
    setError('')
    try {
      await deleteCampaign(id)
      onDeleted(id)
    } catch (problem) {
      setError(problem.message)
      setIsDeleting(false)
    }
  }

  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-4">
      <div className="min-w-0">
        <p className="font-semibold break-words">{name}</p>
        <p className="text-sm text-muted">
          {formatDate(campaign.created_at)}
          {verdict && `, ${VERDICTS[verdict].label.toLowerCase()} (${score}/100)`}
        </p>
        {campaign.expires_at && (
          <p className="text-sm text-muted">
            Will be deleted {formatDate(campaign.expires_at)}
          </p>
        )}
        {error && (
          <p role="alert" className="mt-1 text-sm text-danger">
            {error}
          </p>
        )}
      </div>

      {isConfirming ? (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm">Delete for good?</span>
          <Button
            className={SMALL}
            disabled={isDeleting}
            onClick={confirmDelete}
          >
            Yes, delete
          </Button>
          <Button
            variant="secondary"
            className={SMALL}
            disabled={isDeleting}
            autoFocus
            onClick={() => setIsConfirming(false)}
          >
            Keep it
          </Button>
        </div>
      ) : (
        <div className="flex gap-2">
          <Button
            variant="secondary"
            className={`${SMALL} disabled:cursor-not-allowed disabled:opacity-50`}
            disabled={!canOpen}
            aria-label={`Open ${name}`}
            onClick={() => onOpen(id)}
          >
            Open
          </Button>
          {CAN_DELETE && (
            <Button
              variant="secondary"
              className="px-3 py-2"
              aria-label={`Delete ${name}`}
              onClick={() => setIsConfirming(true)}
            >
              <Trash2 className="size-4" aria-hidden="true" />
            </Button>
          )}
        </div>
      )}
    </li>
  )
}

export default function RecentCampaigns({ isRunning, onOpen }) {
  const [campaigns, setCampaigns] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    listCampaigns(controller.signal)
      .then(setCampaigns)
      .catch((problem) => {
        if (!controller.signal.aborted) setError(problem.message)
      })
    return () => controller.abort()
  }, [])

  return (
    <section className="flex flex-col rounded-2xl border border-ink/15 bg-paper p-6 lg:col-span-2">
      <h2 className="font-serif text-2xl font-medium">Recent campaigns</h2>
      <p className="mt-1 text-sm text-muted">
        Other visitors can’t see these. They open only in this browser, until
        you clear its cookies.
        {campaigns?.some((campaign) => campaign.expires_at) &&
          ' Copy or download what you want to keep.'}
      </p>

      {error && (
        <p role="alert" className="mt-4">
          Your campaigns couldn’t be loaded. {error}
        </p>
      )}
      {!error && !campaigns && (
        <p role="status" className="mt-4 text-muted">
          Loading your campaigns…
        </p>
      )}
      {campaigns?.length === 0 && (
        <div className="flex grow flex-col items-center justify-center py-10 text-center">
          <FolderOpen className="size-8 text-muted" aria-hidden="true" />
          <p className="mt-3 font-semibold">No campaigns yet</p>
          <p className="mt-1 max-w-sm text-muted">
            Finished campaigns are saved here so you can open them again.
          </p>
        </div>
      )}
      {campaigns?.length > 0 && (
        <>
          {isRunning && (
            <p className="mt-2 text-muted">
              You can open these when the current campaign is finished.
            </p>
          )}
          <ul className="mt-2 max-h-96 divide-y divide-ink/15 overflow-y-auto pr-1">
            {campaigns.map((campaign) => (
              <CampaignRow
                key={campaign.id}
                campaign={campaign}
                canOpen={!isRunning}
                onOpen={onOpen}
                onDeleted={(id) =>
                  setCampaigns((all) => all.filter((item) => item.id !== id))
                }
              />
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
