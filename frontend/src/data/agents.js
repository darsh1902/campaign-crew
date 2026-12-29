import { ChartNoAxesColumn, Compass, PenLine, Search } from 'lucide-react'

// The four agents, in the order they run.
export const AGENTS = [
  {
    id: 'strategist',
    name: 'Marketing Strategist',
    task: 'Sets the positioning, key messages and channels.',
    workingMessage: 'The strategist is shaping your plan',
    icon: Compass,
  },
  {
    id: 'competitor',
    name: 'Competitor Researcher',
    task: 'Finds competitors on the web and compares you with them.',
    workingMessage: 'The researcher is weighing up the competition',
    icon: Search,
  },
  {
    id: 'content_creator',
    name: 'Content Creator',
    task: 'Writes an Instagram post with captions to choose from.',
    workingMessage: 'The creator is writing your captions',
    icon: PenLine,
  },
  {
    id: 'analyst',
    name: 'Marketing Analyst',
    task: 'Scores the campaign and sends weak work back.',
    workingMessage: 'The analyst is giving it a careful review',
    icon: ChartNoAxesColumn,
  },
]

// Works out one agent's status from the run.
// Returns 'waiting', 'working', 'done', or undefined when there is nothing to show.
export function getAgentStatus(run, agentId) {
  if (!run || ['failed', 'opening'].includes(run.status)) return undefined
  if (run.status === 'finished') return 'done'

  const position = AGENTS.findIndex((agent) => agent.id === agentId)
  const current = AGENTS.findIndex((agent) => agent.id === run.currentAgent)

  if (position < current) return 'done'
  return position === current ? 'working' : 'waiting'
}
