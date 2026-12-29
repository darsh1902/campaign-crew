import { Check, Copy, Download } from 'lucide-react'
import { useState } from 'react'
import Button from './Button.jsx'

const SMALL = 'px-4 py-2 text-sm'

// "Ember & Clay" becomes "ember-clay-instagram.jpg".
function fileName(productName) {
  const name = productName
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-|-$/g, '')
  return `${name || 'campaign'}-instagram.jpg`
}

function CopyButton({ label, text }) {
  const [message, setMessage] = useState('')

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setMessage('Copied')
    } catch {
      setMessage('Copy failed')
    }
    setTimeout(() => setMessage(''), 2000)
  }

  const Icon = message === 'Copied' ? Check : Copy
  return (
    <Button variant="secondary" className={SMALL} onClick={copy}>
      <Icon className="size-4" aria-hidden="true" />
      <span aria-live="polite">{message || label}</span>
    </Button>
  )
}

function PostImage({ image, productName, canMake, onMake }) {
  const messages = {
    loading: 'Making your image. This can take up to two minutes.',
    missing: 'This campaign has no image yet.',
    failed: `The image couldn’t be made. ${image.message ?? ''}`,
    ready: 'Shows the mood of the post, not your exact product.',
  }

  return (
    <div>
      {image.status === 'ready' ? (
        <img
          src={image.url}
          alt={`AI-generated Instagram image for ${productName}`}
          className="aspect-4/5 w-full rounded-xl object-cover"
        />
      ) : (
        <div
          aria-hidden="true"
          className={`aspect-4/5 w-full rounded-xl ${
            image.status === 'loading'
              ? 'bg-lavender motion-safe:animate-breathe'
              : 'bg-sand'
          }`}
        />
      )}
      <p role="status" className="mt-3 text-sm text-muted">
        {messages[image.status]}
      </p>
      {canMake && ['failed', 'missing'].includes(image.status) && (
        <Button className={`mt-3 ${SMALL}`} onClick={onMake}>
          {image.status === 'failed' ? 'Try the image again' : 'Make image'}
        </Button>
      )}
      {image.status === 'ready' && (
        <Button
          variant="secondary"
          className={`mt-3 ${SMALL}`}
          href={image.url}
          download={fileName(productName)}
        >
          <Download className="size-4" aria-hidden="true" />
          Download image
        </Button>
      )}
    </div>
  )
}

// The image, with one caption at a time beside it.
export default function PostCard({
  post,
  image,
  productName,
  canMake,
  onMake,
}) {
  const [selected, setSelected] = useState(0)
  const caption = post.captions[selected]
  const hashtags = caption.hashtags.join(' ')
  const fullText = [
    caption.hook,
    caption.body,
    caption.call_to_action,
    hashtags,
  ].join('\n\n')

  return (
    <section
      aria-labelledby="post-title"
      className="grid gap-6 rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6 md:grid-cols-[2fr_3fr] md:gap-8"
    >
      <PostImage
        image={image}
        productName={productName}
        canMake={canMake}
        onMake={onMake}
      />

      <div>
        <h2 id="post-title" className="font-semibold">
          Instagram post
        </h2>
        <div
          role="group"
          aria-label="Choose a caption"
          className="mt-3 flex flex-wrap gap-2"
        >
          {post.captions.map(({ angle, hook }, index) => (
            <button
              key={hook}
              type="button"
              aria-pressed={index === selected}
              onClick={() => setSelected(index)}
              className="rounded-full border border-ink/30 px-4 py-2 text-sm font-semibold hover:border-ink/60 aria-pressed:border-forest aria-pressed:bg-forest aria-pressed:text-cream"
            >
              {index + 1}. {angle}
            </button>
          ))}
        </div>

        <div aria-live="polite" className="mt-6 space-y-3">
          <p className="font-serif text-2xl leading-snug">{caption.hook}</p>
          <p>{caption.body}</p>
          <p>{caption.call_to_action}</p>
          <p className="text-forest">{hashtags}</p>
        </div>

        {/* The key resets "Copied" when another caption is chosen. */}
        <div key={selected} className="mt-6 flex flex-wrap gap-2">
          <CopyButton label="Copy caption" text={fullText} />
          {caption.x_post && (
            <CopyButton label="Copy X version" text={caption.x_post} />
          )}
        </div>
      </div>
    </section>
  )
}
