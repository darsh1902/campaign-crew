export const PLATFORMS = [
  'Instagram',
  'LinkedIn',
  'TikTok',
  'Facebook',
  'YouTube',
  'X',
  'Email',
]

export const EMPTY_CAMPAIGN = {
  productName: '',
  productDescription: '',
  targetAudience: '',
  objective: '',
  competitors: '',
  budget: '',
  platforms: [],
}

// min and max are character counts. A field without a min is optional.
export const FIELD_RULES = {
  productName: { label: 'Product or company name', min: 2, max: 100 },
  productDescription: { label: 'Product description', min: 20, max: 2000 },
  targetAudience: { label: 'Target audience', min: 5, max: 500 },
  objective: { label: 'Marketing objective', min: 5, max: 500 },
  competitors: { label: 'Competitor information', max: 3000 },
  budget: { label: 'Budget', max: 100 },
}

// Returns an object such as { productName: 'message' }. Empty means valid.
export function validateCampaign(values) {
  const errors = {}

  for (const [field, { label, min, max }] of Object.entries(FIELD_RULES)) {
    const length = values[field].trim().length

    if (min && length === 0) {
      errors[field] = `${label} is required.`
    } else if (min && length < min) {
      errors[field] = `Add a little more detail (at least ${min} characters).`
    } else if (length > max) {
      errors[field] = `Keep this under ${max} characters (now ${length}).`
    }
  }

  return errors
}
