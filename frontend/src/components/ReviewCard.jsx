import { AGENTS } from '../data/agents.js'
import { VERDICTS } from '../data/verdicts.js'

const RATINGS = {
  met: 'Yes',
  partly_met: 'Partly',
  not_met: 'No',
  cannot_judge: 'Can’t tell',
}

const SEVERITIES = {
  high: { label: 'Fix first', color: 'bg-coral' },
  medium: { label: 'Worth fixing', color: 'bg-amber' },
  low: { label: 'Polish', color: 'bg-sand' },
}

const REVISION_STATUSES = {
  applied: { label: 'Changed, not checked', color: 'bg-amber' },
  resolved: { label: 'Fixed', color: 'bg-forest text-cream' },
  not_resolved: { label: 'Not fixed yet', color: 'bg-coral' },
  failed: { label: 'Could not be changed', color: 'bg-coral' },
  suggested: { label: 'Suggestion', color: 'bg-sand' },
}

function Tag({ label, color }) {
  return (
    <span
      className={`inline-block shrink-0 rounded-full px-3 py-1 text-sm font-semibold ${color}`}
    >
      {label}
    </span>
  )
}

function ScoreBar({ label, score }) {
  return (
    <li>
      <p className="flex justify-between gap-3">
        <span>{label}</span>
        <span className="font-semibold">{score ?? 'Not scored'}</span>
      </p>
      <span
        aria-hidden="true"
        className="mt-1 block h-2 overflow-hidden rounded-full bg-sand"
      >
        <span
          className="block h-full rounded-full bg-forest"
          style={{ width: `${score ?? 0}%` }}
        />
      </span>
    </li>
  )
}

// The answers the scores were worked out from.
function Reasons({ dimensions }) {
  return (
    <div className="grid gap-x-8 gap-y-6 lg:grid-cols-2">
      {dimensions.map(({ id, label, checks }) => (
        <div key={id}>
          <h3 className="font-semibold">{label}</h3>
          <ul className="mt-2 space-y-3">
            {checks.map((check) => (
              <li key={check.question}>
                <p>
                  {check.question} <strong>{RATINGS[check.rating]}</strong>
                </p>
                <p className="text-muted">{check.reason}</p>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  )
}

function Revisions({ revisions, scoreHistory }) {
  return (
    <div className="mt-6 border-t border-ink/15 pt-5">
      <h3 className="font-semibold">Revisions</h3>
      <p className="text-muted">
        {scoreHistory.length > 1
          ? `Score after each review: ${scoreHistory.join(' → ')}`
          : 'No work was sent back to the crew.'}
      </p>
      <ul className="mt-3 space-y-4">
        {revisions.map((revision) => {
          const agent = AGENTS.find(({ id }) => id === revision.target_agent)
          return (
            <li key={revision.id}>
              <p className="flex flex-wrap items-center gap-2 font-semibold">
                {agent.name}
                <Tag {...REVISION_STATUSES[revision.status]} />
              </p>
              <p className="mt-1">{revision.reason}</p>
              <p className="text-muted">
                {revision.note
                  ? `Result: ${revision.note}`
                  : `Asked for: ${revision.instruction}`}
              </p>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

export default function ReviewCard({ review, revisions, scoreHistory }) {
  const { dimensions, strengths, weaknesses } = review
  const missing = review.missing_information

  return (
    <section
      aria-labelledby="review-title"
      className="overflow-hidden rounded-2xl border border-ink/15 bg-paper"
    >
      <div className="flex flex-wrap items-center gap-x-8 gap-y-3 bg-forest p-5 text-cream sm:p-6">
        <div>
          <h2 id="review-title" className="font-semibold">
            Campaign quality
          </h2>
          <p className="font-serif text-6xl font-medium">
            {review.overall_score}
            <span className="text-2xl"> / 100</span>
          </p>
        </div>
        <div className="min-w-64 flex-1">
          <p className="text-ink">
            <Tag {...VERDICTS[review.verdict]} />
          </p>
          <p className="mt-2 text-lg">{review.verdict_summary}</p>
        </div>
      </div>

      <div className="grid gap-x-8 gap-y-6 p-5 sm:p-6 lg:grid-cols-3">
        <div>
          <h3 className="font-semibold">Scores</h3>
          <ul className="mt-2 space-y-3">
            {dimensions.map(({ id, label, score }) => (
              <ScoreBar key={id} label={label} score={score} />
            ))}
          </ul>
        </div>

        <div>
          <h3 className="font-semibold">What works</h3>
          <ul className="mt-2 list-disc space-y-2 pl-5 marker:text-forest">
            {strengths.map((strength) => (
              <li key={strength}>{strength}</li>
            ))}
          </ul>
          {missing.length > 0 && (
            <>
              <h3 className="mt-5 font-semibold">What would help next time</h3>
              <ul className="mt-1 space-y-2">
                {missing.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </>
          )}
        </div>

        <div>
          <h3 className="font-semibold">What to fix</h3>
          {weaknesses.length === 0 && (
            <p className="mt-2 text-muted">No real problems were found.</p>
          )}
          <ul className="mt-2 space-y-4">
            {weaknesses.map(({ problem, fix, quote, severity }) => (
              <li key={problem + quote}>
                <Tag {...SEVERITIES[severity]} />
                <p className="mt-1.5">{problem}</p>
                {quote && <p className="text-muted">“{quote}”</p>}
                {/* Campaigns saved before fixes were added do not have one. */}
                {fix && <p className="mt-1">Fix: {fix}</p>}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <details className="mx-5 border-t border-ink/15 py-4 sm:mx-6">
        <summary className="cursor-pointer font-semibold">
          Why this score?
        </summary>
        <p className="mt-3 mb-5 text-muted">
          This rates the quality of the work. It does not predict likes, clicks
          or sales.
        </p>
        <Reasons dimensions={dimensions} />
        <Revisions revisions={revisions} scoreHistory={scoreHistory} />
      </details>
    </section>
  )
}
