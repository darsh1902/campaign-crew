import { Check } from 'lucide-react'
import { PLATFORMS } from '../data/campaignForm.js'

// Real checkboxes styled as pills, so keyboards and screen readers still work.
export default function PlatformPicker({ selected, onChange }) {
  function toggle(platform) {
    onChange(
      selected.includes(platform)
        ? selected.filter((item) => item !== platform)
        : [...selected, platform],
    )
  }

  return (
    <fieldset>
      <legend className="mb-2 font-semibold">
        Preferred platforms
        <span className="ml-2 text-sm font-normal text-muted">Optional</span>
      </legend>
      <div className="flex flex-wrap gap-2">
        {PLATFORMS.map((platform) => {
          const isSelected = selected.includes(platform)
          return (
            <label
              key={platform}
              className={`relative inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-4 py-2 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-forest ${
                isSelected
                  ? 'border-ink bg-lavender'
                  : 'border-ink/30 bg-white hover:border-ink/60'
              }`}
            >
              <input
                type="checkbox"
                name="platforms"
                value={platform}
                checked={isSelected}
                onChange={() => toggle(platform)}
                className="sr-only"
              />
              {isSelected && <Check className="size-4" aria-hidden="true" />}
              {platform}
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}
