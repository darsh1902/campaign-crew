// One labelled column inside the card.
function Column({ title, children }) {
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      {children}
    </div>
  )
}

export default function StrategyCard({ strategy }) {
  const summary = [
    ['Objective', strategy.campaign_objective],
    ['Audience', strategy.audience_analysis.summary],
    ['Positioning', strategy.brand_positioning],
  ]

  return (
    <section
      aria-labelledby="strategy-title"
      className="overflow-hidden rounded-2xl border border-ink/15 bg-paper"
    >
      <div className="bg-lavender p-5 sm:p-6">
        <h2 id="strategy-title" className="font-semibold">
          Marketing strategy
        </h2>
        <p className="mt-1 font-serif text-2xl leading-snug">
          {strategy.unique_value_proposition}
        </p>
      </div>

      <dl className="grid gap-x-8 gap-y-4 p-5 sm:p-6 lg:grid-cols-3">
        {summary.map(([label, text]) => (
          <div key={label}>
            <dt className="font-semibold">{label}</dt>
            <dd className="mt-1">{text}</dd>
          </div>
        ))}
      </dl>

      <div className="mx-5 grid gap-x-8 gap-y-5 border-t border-ink/15 py-5 sm:mx-6 sm:py-6 lg:grid-cols-3">
        <Column title="Key messages">
          <ul className="mt-2 list-disc space-y-2 pl-5 marker:text-forest">
            {strategy.key_messages.map((message) => (
              <li key={message}>{message}</li>
            ))}
          </ul>
        </Column>
        <Column title="Channels">
          <ul className="mt-2 space-y-2">
            {strategy.recommended_channels.map(({ channel, reason }) => (
              <li key={channel}>
                <span className="font-medium text-forest">{channel}:</span>{' '}
                {reason}
              </li>
            ))}
          </ul>
        </Column>
        <Column title="The plan">
          <ol className="mt-2 list-decimal space-y-2 pl-5 marker:font-semibold marker:text-forest">
            {strategy.marketing_strategy.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </Column>
      </div>
    </section>
  )
}
