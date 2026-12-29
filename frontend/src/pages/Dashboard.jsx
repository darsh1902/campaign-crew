import { Plus } from 'lucide-react'
import AgentCard from '../components/AgentCard.jsx'
import Button from '../components/Button.jsx'
import RecentCampaigns from '../components/RecentCampaigns.jsx'
import { AGENTS } from '../data/agents.js'

const DELIVERABLES = [
  'A marketing strategy',
  'A competitor analysis with sources',
  'An Instagram image you can download',
  'Captions to choose from, with versions for X',
  'A quality score with the reasons behind it',
  'Automatic fixes for weak work',
]

export default function Dashboard({ onNewCampaign, isRunning, onOpen }) {
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-5">
        <div>
          <h1 className="font-serif text-4xl leading-tight font-medium tracking-tight text-balance sm:text-5xl">
            One brief in, a full campaign out
          </h1>
          <p className="mt-2 text-lg text-muted">
            Describe your product and the crew plans, writes and reviews.
          </p>
        </div>
        <Button onClick={onNewCampaign}>
          <Plus className="size-5" aria-hidden="true" />
          New campaign
        </Button>
      </div>

      <h2 className="mt-10 font-serif text-2xl font-medium">
        How the crew works, in order
      </h2>
      <ol className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {AGENTS.map((agent) => (
          <AgentCard key={agent.id} agent={agent} />
        ))}
      </ol>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        {/* A new key makes React load the list again when a campaign finishes. */}
        <RecentCampaigns
          key={isRunning ? 'running' : 'idle'}
          isRunning={isRunning}
          onOpen={onOpen}
        />

        <section className="rounded-2xl bg-forest p-6 text-cream">
          <h2 className="font-serif text-2xl font-medium">What you get</h2>
          <ul className="mt-3 divide-y divide-cream/20">
            {DELIVERABLES.map((item) => (
              <li key={item} className="py-3">
                {item}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  )
}
