import AgentProgress from '../components/AgentProgress.jsx'
import Button from '../components/Button.jsx'
import CampaignForm from '../components/CampaignForm.jsx'
import CompetitorCard from '../components/CompetitorCard.jsx'
import PostCaptions from '../components/PostCaptions.jsx'
import PostImage from '../components/PostImage.jsx'
import ReviewCard from '../components/ReviewCard.jsx'
import StrategyCard from '../components/StrategyCard.jsx'

const TITLE =
  'font-serif text-4xl leading-tight font-medium tracking-tight sm:text-5xl'

// Shows the form, then the loading screen, then the result or an error.
export default function Campaign({
  brief,
  onBriefChange,
  run,
  onStart,
  onBackToBrief,
  onMakeImage,
}) {
  if (!run) {
    return (
      <>
        <h1 className={TITLE}>New campaign</h1>
        <p className="mt-2 mb-8 text-lg text-muted">
          The more detail you give, the more specific the campaign will be.
        </p>
        <CampaignForm
          values={brief}
          onChange={onBriefChange}
          onSubmit={onStart}
        />
      </>
    )
  }

  if (run.status === 'opening') {
    return (
      <p role="status" className="text-lg text-muted">
        Opening your campaign…
      </p>
    )
  }

  if (run.status === 'running') {
    return (
      <>
        <AgentProgress run={run} productName={brief.productName.trim()} />
        <Button variant="secondary" className="mt-10" onClick={onBackToBrief}>
          Cancel
        </Button>
      </>
    )
  }

  if (run.status === 'failed') {
    return (
      <div role="alert">
        <h1 className={TITLE}>
          {run.wasOpening
            ? 'The campaign couldn’t be opened'
            : 'The campaign couldn’t be made'}
        </h1>
        <p className="mt-3 text-lg">{run.message}</p>
        {!run.wasOpening && (
          <p className="mt-1 text-muted">Your brief is still here.</p>
        )}
        <div className="mt-6 flex flex-wrap gap-3">
          {!run.wasOpening && <Button onClick={onStart}>Try again</Button>}
          <Button variant="secondary" onClick={onBackToBrief}>
            Back to brief
          </Button>
        </div>
      </div>
    )
  }

  // The saved brief, because the form may already hold another one.
  const { campaign, image } = run
  const productName = run.brief.productName.trim()
  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className={TITLE}>{productName} campaign</h1>
        <Button variant="secondary" onClick={onBackToBrief}>
          Edit brief and start again
        </Button>
      </div>
      {campaign.notice && (
        <p className="rounded-2xl border border-ink/20 bg-amber/25 p-5">
          {campaign.notice}
        </p>
      )}
      {campaign.review && (
        <ReviewCard
          review={campaign.review}
          revisions={campaign.revisions}
          scoreHistory={campaign.score_history}
        />
      )}
      <PostImage
        image={image}
        productName={productName}
        canMake={Boolean(run.id)}
        onMake={onMakeImage}
      />
      <PostCaptions post={campaign.post} />
      <StrategyCard strategy={campaign.strategy} />
      <CompetitorCard analysis={campaign.analysis} />
    </div>
  )
}
