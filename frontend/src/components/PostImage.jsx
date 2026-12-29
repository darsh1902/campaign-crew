import { Download } from 'lucide-react'
import Button from './Button.jsx'

// "Ember & Clay" becomes "ember-clay-instagram.jpg".
function fileName(productName) {
  const name = productName
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-|-$/g, '')
  return `${name || 'campaign'}-instagram.jpg`
}

export default function PostImage({ image, productName, canMake, onMake }) {
  return (
    <section aria-labelledby="image-title">
      <h2 id="image-title" className="font-serif text-3xl font-medium">
        Instagram image
      </h2>
      <div className="mt-4 grid items-center gap-6 rounded-2xl border border-ink/15 bg-paper p-5 sm:p-6 md:grid-cols-2">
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

        <div>
          <div role="status">
            {image.status === 'loading' && (
              <>
                <p className="text-lg font-semibold">Making your image</p>
                <p className="mt-1 text-muted">
                  This can take up to two minutes. You can read the rest of the
                  campaign while you wait.
                </p>
              </>
            )}
            {image.status === 'missing' && (
              <p className="text-lg font-semibold">
                This campaign has no image yet
              </p>
            )}
            {image.status === 'failed' && (
              <>
                <p className="text-lg font-semibold">
                  The image couldn’t be made
                </p>
                <p className="mt-1">{image.message}</p>
              </>
            )}
            {image.status === 'ready' && (
              <>
                <p className="text-lg font-semibold">Your image is ready</p>
                <p className="mt-1 text-muted">
                  The AI hasn’t seen your real product, so it shows the mood of
                  the post and not exactly what you sell.
                </p>
              </>
            )}
          </div>
          {canMake && ['failed', 'missing'].includes(image.status) && (
            <Button className="mt-5" onClick={onMake}>
              {image.status === 'failed' ? 'Try the image again' : 'Make image'}
            </Button>
          )}
          {image.status === 'ready' && (
            <Button
              className="mt-5"
              href={image.url}
              download={fileName(productName)}
            >
              <Download className="size-5" aria-hidden="true" />
              Download image
            </Button>
          )}
        </div>
      </div>
    </section>
  )
}
