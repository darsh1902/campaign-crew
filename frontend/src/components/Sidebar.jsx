import { Check, LayoutDashboard, SquarePen } from 'lucide-react'
import { AGENTS, getAgentStatus } from '../data/agents.js'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'campaign', label: 'New campaign', icon: SquarePen },
]

const STATUS_LABELS = { waiting: 'Waiting', working: 'Working', done: 'Done' }

export default function Sidebar({ page, onNavigate, run }) {
  return (
    <aside className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 lg:sticky lg:top-0 lg:h-screen lg:w-68 lg:shrink-0 lg:flex-col lg:flex-nowrap lg:items-stretch lg:justify-start lg:gap-8 lg:overflow-y-auto lg:px-5 lg:py-7">
      <div className="flex items-center gap-2.5">
        <img src="/favicon.svg" alt="" className="size-8" />
        <span className="font-serif text-2xl font-medium tracking-tight whitespace-nowrap">
          Campaign Crew
        </span>
      </div>

      <nav aria-label="Main" className="flex gap-1 lg:flex-col">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => onNavigate(id)}
            aria-current={page === id ? 'page' : undefined}
            className={`flex items-center gap-3 rounded-xl px-3 py-2.5 whitespace-nowrap ${
              page === id ? 'bg-sand font-semibold' : 'hover:bg-sand/50'
            }`}
          >
            <Icon className="size-5" aria-hidden="true" />
            {label}
          </button>
        ))}
      </nav>

      <section
        aria-labelledby="sidebar-crew"
        className="hidden border-t border-ink/15 pt-6 lg:block"
      >
        <h2 id="sidebar-crew" className="px-3 text-sm text-muted">
          Your crew
        </h2>
        <ul className="mt-2">
          {AGENTS.map(({ id, name, icon: Icon }) => {
            const status = getAgentStatus(run, id)
            return (
              <li key={id} className="flex items-center gap-3 px-3 py-2 text-sm">
                <Icon className="size-4 shrink-0" aria-hidden="true" />
                <span className="grow">{name}</span>
                {status === 'done' && (
                  <Check className="size-4 text-forest" aria-hidden="true" />
                )}
                {status === 'working' && (
                  <span
                    className="size-2.5 rounded-full bg-amber motion-safe:animate-breathe"
                    aria-hidden="true"
                  />
                )}
                {status && (
                  <span className="sr-only">{STATUS_LABELS[status]}</span>
                )}
              </li>
            )
          })}
        </ul>
      </section>
    </aside>
  )
}
