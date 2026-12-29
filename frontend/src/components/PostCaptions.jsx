import { Check, Copy } from 'lucide-react'
import { useState } from 'react'
import Button from './Button.jsx'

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
    <Button variant="secondary" className="px-4 py-2 text-sm" onClick={copy}>
      <Icon className="size-4" aria-hidden="true" />
      <span aria-live="polite">{message || label}</span>
    </Button>
  )
}

export default function PostCaptions({ post }) {
  return (
    <section aria-labelledby="captions-title">
      <h2 id="captions-title" className="font-serif text-3xl font-medium">
        Instagram captions
      </h2>
      <p className="mt-1 text-muted">
        Different ideas for the same post. Pick the one you like best.
      </p>
      <ol className="mt-4 grid gap-4 lg:grid-cols-2">
        {post.captions.map((caption, index) => {
          const hashtags = caption.hashtags.join(' ')
          const fullText = [
            caption.hook,
            caption.body,
            caption.call_to_action,
            hashtags,
          ].join('\n\n')

          return (
            <li
              key={caption.hook}
              className="flex flex-col rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6"
            >
              <p className="text-sm text-muted">
                Caption {index + 1}: {caption.angle}
              </p>
              <h3 className="mt-2 text-lg font-semibold">{caption.hook}</h3>
              <p className="mt-2">{caption.body}</p>
              <p className="mt-2">{caption.call_to_action}</p>
              <p className="mt-2 mb-5 text-forest">{hashtags}</p>
              <div className="mt-auto flex flex-wrap gap-2">
                <CopyButton label="Copy caption" text={fullText} />
                {caption.x_post && (
                  <CopyButton label="Copy X version" text={caption.x_post} />
                )}
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
