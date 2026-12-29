import { ChevronDown } from 'lucide-react'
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

const CARD = 'rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6'

function Tag({ label, color }) {
  return (
    <span
      className={`inline-block shrink-0 rounded-full px-3 py-1 text-sm font-semibold ${color}`}
    >
      {label}
    </span>
  )
}

// One score. It opens to show the answers the score was worked out from.
function Dimension({ dimension }) {
  const { label, score, checks } = dimension

  return (
    <details className="group border-t border-ink/15 first:border-t-0">
      <summary className="flex cursor-pointer list-none items-center gap-4 py-4 [&::-webkit-details-marker]:hidden">
        <span className="min-w-0 grow">
          <span className="flex justify-between gap-3">
            <span className="font-semibold">{label}</span>
            <span>{score === null ? 'Not scored' : `${score} / 100`}</span>
          </span>
          <span
            aria-hidden="true"
            className="mt-2 block h-2.5 overflow-hidden rounded-full bg-sand"
          >
            <span
              className="block h-full rounded-full bg-forest"
              style={{ width: `${score ?? 0}%` }}
            />
          </span>
        </span>
        <ChevronDown
          className="size-5 shrink-0 transition-transform group-open:rotate-180"
          aria-hidden="true"
        />
      </summary>
      <ul className="space-y-4 pb-5">
        {checks.map((check) => (
          <li key={check.question}>
            <p>
              {check.question} <strong>{RATINGS[check.rating]}</strong>
            </p>
            <p className="mt-0.5 text-muted">{check.reason}</p>
          </li>
        ))}
      </ul>
    </details>
  )
}

function Revisions({ revisions, scoreHistory }) {
  return (
    <section className={CARD}>
      <h3 className="font-serif text-2xl font-medium">Revisions</h3>
      <p className="mt-1 text-muted">
        {scoreHistory.length > 1
          ? `Score after each review: ${scoreHistory.join(' → ')}`
          : 'No work was sent back to the crew.'}
      </p>
      {revisions.length > 0 && (
        <ul className="mt-3 divide-y divide-ink/15">
          {revisions.map((revision) => {
            const agent = AGENTS.find(({ id }) => id === revision.target_agent)
            return (
              <li key={revision.id} className="py-4 last:pb-0">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold">
                    {agent.name}
                    <span className="ml-2 text-sm font-normal text-muted">
                      Review {revision.raised_in_review}
                    </span>
                  </p>
                  <Tag {...REVISION_STATUSES[revision.status]} />
                </div>
                <p className="mt-2">{revision.reason}</p>
                <p className="mt-1 text-muted">
                  {revision.note
                    ? `Result: ${revision.note}`
                    : `Asked for: ${revision.instruction}`}
                </p>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

export default function ReviewCard({ review, revisions, scoreHistory }) {
  const verdict = VERDICTS[review.verdict]

  return (
    <section aria-labelledby="review-title">
      <h2 id="review-title" className="font-serif text-3xl font-medium">
        The analyst’s review
      </h2>

      <div className="mt-4 grid items-start gap-4 lg:grid-cols-5">
        <div className="rounded-2xl bg-forest p-6 text-cream lg:col-span-2">
          <p>Campaign quality</p>
          <p className="mt-1 font-serif text-7xl font-medium">
            {review.overall_score}
            <span className="text-2xl"> / 100</span>
          </p>
          <p className="mt-4 text-ink">
            <Tag {...verdict} />
          </p>
          <p className="mt-4">{review.verdict_summary}</p>
          <p className="mt-4 border-t border-cream/20 pt-4 text-sm">
            This rates the quality of the work. It does not predict likes,
            clicks or sales.
          </p>
        </div>

        <div className={`${CARD} py-2 sm:py-2 lg:col-span-3`}>
          {review.dimensions.map((dimension) => (
            <Dimension key={dimension.id} dimension={dimension} />
          ))}
        </div>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <section className={CARD}>
          <h3 className="font-serif text-2xl font-medium">Strengths</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5 marker:text-forest">
            {review.strengths.map((strength) => (
              <li key={strength}>{strength}</li>
            ))}
          </ul>
        </section>

        <section className={CARD}>
          <h3 className="font-serif text-2xl font-medium">Weaknesses</h3>
          {review.weaknesses.length === 0 && (
            <p className="mt-3 text-muted">No real problems were found.</p>
          )}
          <ul className="mt-3 space-y-4">
            {review.weaknesses.map((weakness) => (
              <li key={weakness.problem + weakness.quote}>
                <Tag {...SEVERITIES[weakness.severity]} />
                <p className="mt-1.5">{weakness.problem}</p>
                {weakness.quote && (
                  <p className="mt-1 text-muted">“{weakness.quote}”</p>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section className={CARD}>
          <h3 className="font-serif text-2xl font-medium">Recommendations</h3>
          {review.recommendations.length === 0 && (
            <p className="mt-3 text-muted">Nothing else to do.</p>
          )}
          <ul className="mt-3 space-y-3">
            {review.recommendations.map(({ action, reason }) => (
              <li key={action}>
                <p className="font-semibold">{action}</p>
                <p className="text-muted">{reason}</p>
              </li>
            ))}
          </ul>
          {review.missing_information.length > 0 && (
            <>
              <h4 className="mt-5 font-semibold">
                Details that would help next time
              </h4>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
                {review.missing_information.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </>
          )}
        </section>

        <Revisions revisions={revisions} scoreHistory={scoreHistory} />
      </div>
    </section>
  )
}
