import { Check } from 'lucide-react'

const STATUS_LABELS = { waiting: 'Waiting', working: 'Working', done: 'Done' }

// Without a status this is a plain introduction card (used on the dashboard).
export default function AgentCard({ agent, status }) {
  const { name, task, icon: Icon } = agent
  const isWorking = status === 'working'
  const isDone = status === 'done'

  return (
    <li className="relative">
      {isWorking && (
        <span
          aria-hidden="true"
          className="absolute -inset-3 rounded-[2rem] bg-[#dcaefb] blur-xl motion-safe:animate-breathe"
        />
      )}
      <div
        className={`relative flex h-full flex-col rounded-2xl border p-5 transition-colors duration-700 ${
          isWorking ? 'border-ink/40 bg-lavender' : 'border-ink/15 bg-paper'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`flex size-10 items-center justify-center rounded-full transition-colors duration-700 ${
              isDone || !status ? 'bg-forest text-cream' : 'bg-white text-ink'
            }`}
          >
            {isDone ? (
              <Check className="size-5" aria-hidden="true" />
            ) : (
              <Icon className="size-5" aria-hidden="true" />
            )}
          </span>
          {status && (
            <span
              className={`text-sm ${
                status === 'waiting' ? 'text-muted' : 'font-semibold'
              }`}
            >
              {STATUS_LABELS[status]}
            </span>
          )}
        </div>
        <h3 className="mt-5 font-semibold">{name}</h3>
        <p className={`mt-1 ${isWorking ? 'text-ink' : 'text-muted'}`}>
          {task}
        </p>
      </div>
    </li>
  )
}
