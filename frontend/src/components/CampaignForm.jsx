import { ArrowRight } from 'lucide-react'
import { useState } from 'react'
import { validateCampaign } from '../data/campaignForm.js'
import Button from './Button.jsx'
import FormField from './FormField.jsx'
import PlatformPicker from './PlatformPicker.jsx'

const CARD = 'space-y-6 rounded-2xl border border-ink/15 bg-paper p-5 sm:p-7'

// The answers live in App.jsx, so they survive switching between pages.
export default function CampaignForm({ values, onChange, onSubmit }) {
  const [errors, setErrors] = useState({})

  function updateField(name, value) {
    onChange({ ...values, [name]: value })
    setErrors((current) => ({ ...current, [name]: undefined }))
  }

  function handleSubmit(event) {
    event.preventDefault()
    const foundErrors = validateCampaign(values)
    setErrors(foundErrors)

    const firstInvalid = Object.keys(foundErrors)[0]
    if (firstInvalid) {
      event.currentTarget.elements[firstInvalid].focus()
      return
    }
    onSubmit()
  }

  // The props every text field needs, so they are not repeated below.
  function fieldProps(name) {
    return {
      name,
      value: values[name],
      error: errors[name],
      onChange: (event) => updateField(name, event.target.value),
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="grid gap-4 xl:grid-cols-2">
        <section className={CARD}>
          <h2 className="font-serif text-2xl font-medium">The essentials</h2>
          <FormField
            {...fieldProps('productName')}
            label="Product or company name"
            autoComplete="off"
          />
          <FormField
            {...fieldProps('productDescription')}
            label="Product description"
            hint="What it does, what makes it different, and any facts the agents may use."
            multiline
          />
          <FormField
            {...fieldProps('targetAudience')}
            label="Target audience"
            placeholder="e.g. Busy parents who cook on weeknights"
          />
          <FormField
            {...fieldProps('objective')}
            label="Marketing objective"
            placeholder="e.g. Get 500 sign-ups before launch"
          />
        </section>

        <section className={CARD}>
          <h2 className="font-serif text-2xl font-medium">Extra detail</h2>
          <FormField
            {...fieldProps('competitors')}
            label="Competitor information"
            hint="Names, prices, strengths, weaknesses. The researcher also searches the web."
            optional
            multiline
          />
          <FormField
            {...fieldProps('budget')}
            label="Budget"
            placeholder="e.g. $2,000 per month"
            optional
          />
          <PlatformPicker
            selected={values.platforms}
            onChange={(platforms) => updateField('platforms', platforms)}
          />
        </section>
      </div>

      <div className="mt-6 flex justify-end">
        <Button type="submit" className="w-full sm:w-auto">
          Generate campaign
          <ArrowRight className="size-5" aria-hidden="true" />
        </Button>
      </div>
    </form>
  )
}
