import { ExternalLink } from 'lucide-react'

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

// Claims, each with a link to where it came from.
function Points({ points, emptyText }) {
  if (points.length === 0) return <p className="text-muted">{emptyText}</p>

  return (
    <ul className="space-y-2">
      {points.map(({ point, source_url: url }) => (
        <li key={point}>
          {point}{' '}
          <span className="text-sm text-muted">
            {url ? <SourceLink url={url} /> : 'From your brief'}
          </span>
        </li>
      ))}
    </ul>
  )
}

function Competitor({ competitor }) {
  return (
    <li>
      <h3 className="font-serif text-xl font-medium">{competitor.name}</h3>
      <p className="mt-1">{competitor.summary}</p>
      <h4 className="mt-3 font-semibold">Strength</h4>
      <Points
        points={competitor.strengths}
        emptyText="None could be confirmed."
      />
      <h4 className="mt-3 font-semibold">Weakness</h4>
      <Points
        points={competitor.weaknesses}
        emptyText="None could be confirmed."
      />
    </li>
  )
}

function Findings({ findings }) {
  const gaps = findings.information_gaps

  return (
    <>
      <ul className="grid gap-x-8 gap-y-6 p-5 sm:p-6 lg:grid-cols-3">
        {findings.competitors.map((competitor) => (
          <Competitor key={competitor.name} competitor={competitor} />
        ))}
      </ul>

      <div className="mx-5 grid gap-x-8 gap-y-5 border-t border-ink/15 py-5 sm:mx-6 sm:py-6 lg:grid-cols-3">
        <div className={gaps.length > 0 ? 'lg:col-span-2' : 'lg:col-span-3'}>
          <h3 className="mb-1 font-semibold">Ways to stand out</h3>
          <Points
            points={findings.differentiation_opportunities}
            emptyText="No supported opportunities were found."
          />
        </div>
        {gaps.length > 0 && (
          <div>
            <h3 className="mb-1 font-semibold">What we don’t know</h3>
            <ul className="space-y-2">
              {gaps.map((gap) => (
                <li key={gap}>{gap}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </>
  )
}

export default function CompetitorCard({ analysis }) {
  const { findings, notice } = analysis

  return (
    <section
      aria-labelledby="competitors-title"
      className="overflow-hidden rounded-2xl border border-ink/15 bg-paper"
    >
      <div className="bg-forest p-5 text-cream sm:p-6">
        <h2 id="competitors-title" className="font-semibold">
          Competitor analysis
        </h2>
        {findings && (
          <p className="mt-1 font-serif text-2xl leading-snug">
            {findings.balanced_takeaway}
          </p>
        )}
      </div>
      {notice && <p className="bg-amber/25 px-5 py-4 sm:px-6">{notice}</p>}
      {findings && <Findings findings={findings} />}
    </section>
  )
}
