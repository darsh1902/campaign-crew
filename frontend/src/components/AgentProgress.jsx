import { AGENTS, getAgentStatus } from '../data/agents.js'
import AgentCard from './AgentCard.jsx'

const MAX_REVISION_ROUNDS = 2 // The same as in backend/graph.py.

// The loading screen. Round 0 is the first run, and later rounds are revisions.
export default function AgentProgress({ run, productName }) {
  const currentIndex = AGENTS.findIndex((agent) => agent.id === run.currentAgent)

  return (
    <section>
      <div role="status">
        <h1 className="font-serif text-4xl leading-tight font-medium tracking-tight sm:text-5xl">
          {AGENTS[currentIndex].workingMessage}
        </h1>
        <p className="mt-3 text-lg text-muted">
          {run.round > 0
            ? `The analyst asked for changes. Improving the ${productName} campaign, round ${run.round} of ${MAX_REVISION_ROUNDS} at most.`
            : `Campaign for ${productName}, step ${currentIndex + 1} of ${AGENTS.length}. This usually takes a few minutes.`}
        </p>
      </div>

      <ol className="mt-10 grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {AGENTS.map((agent) => (
          <AgentCard
            key={agent.id}
            agent={agent}
            status={getAgentStatus(run, agent.id)}
          />
        ))}
      </ol>
    </section>
  )
}
