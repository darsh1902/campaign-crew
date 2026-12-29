const CARD = 'rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6'
const HEADING = 'font-serif text-2xl font-medium'

function BulletList({ title, items }) {
  return (
    <div>
      <h4 className="font-semibold">{title}</h4>
      <ul className="mt-2 list-disc space-y-1.5 pl-5 marker:text-forest">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

export default function StrategyCard({ strategy }) {
  const audience = strategy.audience_analysis
  const plan = strategy.marketing_strategy

  return (
    <section aria-labelledby="strategy-title">
      <h2 id="strategy-title" className="font-serif text-3xl font-medium">
        Marketing strategy
      </h2>

      <div className="mt-4 rounded-2xl bg-lavender p-5 sm:p-6">
        <h3 className="font-semibold">Why people should choose this</h3>
        <p className="mt-1 font-serif text-2xl leading-snug">
          {strategy.unique_value_proposition}
        </p>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <section className={`${CARD} space-y-4`}>
          <div>
            <h3 className={HEADING}>Objective</h3>
            <p className="mt-2">{strategy.campaign_objective}</p>
          </div>
          <div>
            <h3 className={HEADING}>Brand positioning</h3>
            <p className="mt-2">{strategy.brand_positioning}</p>
          </div>
        </section>

        <section className={CARD}>
          <h3 className={HEADING}>Key messages</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5 marker:text-forest">
            {strategy.key_messages.map((message) => (
              <li key={message}>{message}</li>
            ))}
          </ul>
        </section>

        <section className={CARD}>
          <h3 className={HEADING}>Audience</h3>
          <p className="mt-2 mb-4">{audience.summary}</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <BulletList title="What they need" items={audience.needs} />
            <BulletList
              title="What frustrates them"
              items={audience.pain_points}
            />
          </div>
        </section>

        <section className={CARD}>
          <h3 className={HEADING}>Channels</h3>
          <dl className="mt-3 space-y-3">
            {strategy.recommended_channels.map(({ channel, reason }) => (
              <div key={channel}>
                <dt className="font-semibold">{channel}</dt>
                <dd className="text-muted">{reason}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className={`${CARD} lg:col-span-2`}>
          <h3 className={HEADING}>The plan</h3>
          <p className="mt-2">{plan.summary}</p>
          <ol className="mt-4 list-decimal space-y-2 pl-5 marker:font-semibold marker:text-forest">
            {plan.steps.map((step) => (
              <li key={step} className="pl-1">
                {step}
              </li>
            ))}
          </ol>
          {strategy.assumptions.length > 0 && (
            <div className="mt-5 border-t border-ink/15 pt-4 text-muted">
              <BulletList
                title="Assumptions to check"
                items={strategy.assumptions}
              />
            </div>
          )}
        </section>
      </div>
    </section>
  )
}
