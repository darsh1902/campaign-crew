import { ExternalLink } from 'lucide-react'

const CARD = 'rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6'
const HEADING = 'font-serif text-2xl font-medium'

function SourceLink({ url }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-1 text-forest underline underline-offset-2"
    >
      {new URL(url).hostname.replace(/^www\./, '')}
      <ExternalLink className="size-3.5" aria-hidden="true" />
      <span className="sr-only">(opens in a new tab)</span>
    </a>
  )
}

// Claims, each with the words that support it and where they came from.
function Points({ points, emptyText }) {
  if (points.length === 0) return <p className="mt-2 text-muted">{emptyText}</p>

  return (
    <ul className="mt-2 space-y-3">
      {points.map(({ point, evidence, source_url: url }) => (
        <li key={point}>
          <p>{point}</p>
          <p className="mt-0.5 text-sm text-muted">
            “{evidence}” {url ? <SourceLink url={url} /> : 'From your brief'}
          </p>
        </li>
      ))}
    </ul>
  )
}

function View({ title, view, color }) {
  return (
    <section className={`rounded-2xl border border-ink/15 p-5 sm:p-6 ${color}`}>
      <h3 className={HEADING}>{title}</h3>
      <p className="mt-2 mb-4">{view.summary}</p>
      <Points points={view.points} emptyText="No supported points were found." />
    </section>
  )
}

function Findings({ findings }) {
  return (
    <>
      <div className="mt-4 rounded-2xl bg-forest p-5 text-cream sm:p-6">
        <h3 className="font-semibold">The takeaway</h3>
        <p className="mt-1 text-lg">{findings.balanced_takeaway}</p>
      </div>

      <ul className="mt-4 grid gap-4 lg:grid-cols-2">
        {findings.competitors.map((competitor) => (
          <li key={competitor.name} className={CARD}>
            <h3 className={HEADING}>{competitor.name}</h3>
            <p className="mt-2">{competitor.summary}</p>
            <p className="mt-2 text-muted">{competitor.positioning}</p>
            <h4 className="mt-4 font-semibold">Strengths</h4>
            <Points
              points={competitor.strengths}
              emptyText="None could be confirmed."
            />
            <h4 className="mt-4 font-semibold">Weaknesses</h4>
            <Points
              points={competitor.weaknesses}
              emptyText="None could be confirmed."
            />
          </li>
        ))}
      </ul>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <View
          title="Where you could win"
          view={findings.optimistic_view}
          color="bg-lavender/50"
        />
        <View
          title="What to watch out for"
          view={findings.pessimistic_view}
          color="bg-amber/20"
        />
        <section className={CARD}>
          <h3 className={HEADING}>Ways to stand out</h3>
          <Points
            points={findings.differentiation_opportunities}
            emptyText="No supported opportunities were found."
          />
        </section>
        <section className={CARD}>
          <h3 className={HEADING}>How you compare</h3>
          <p className="mt-2">{findings.positioning_comparison}</p>
          {findings.information_gaps.length > 0 && (
            <>
              <h4 className="mt-4 font-semibold">What we don’t know</h4>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
                {findings.information_gaps.map((gap) => (
                  <li key={gap}>{gap}</li>
                ))}
              </ul>
            </>
          )}
        </section>
      </div>
    </>
  )
}

export default function CompetitorCard({ analysis }) {
  const { findings, notice, web_facts: webFacts } = analysis

  return (
    <section aria-labelledby="competitors-title">
      <h2 id="competitors-title" className="font-serif text-3xl font-medium">
        Competitor analysis
      </h2>
      {notice && (
        <p className="mt-4 rounded-2xl border border-ink/20 bg-amber/25 p-5">
          {notice}
        </p>
      )}
      {findings && <Findings findings={findings} />}
      {webFacts.length > 0 && (
        <details className={`${CARD} mt-4`}>
          <summary className="cursor-pointer font-semibold">
            All facts found on the web ({webFacts.length})
          </summary>
          <ul className="mt-4 space-y-3">
            {webFacts.map(({ fact, source_url: url }) => (
              <li key={fact + url}>
                {fact} <SourceLink url={url} />
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  )
}
