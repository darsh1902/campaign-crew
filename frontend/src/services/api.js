// The only file that talks to the backend.
// Online, the website and the backend share one address, so it can stay empty.
const API_URL =
  import.meta.env.VITE_API_URL ??
  (import.meta.env.DEV ? 'http://localhost:8000' : '')

// Kept until the browser tab is closed.
const PASSWORD_KEY = 'campaign-crew-password'

export function setPassword(password) {
  sessionStorage.setItem(PASSWORD_KEY, password)
}

const CONNECTION_LOST =
  'The connection was lost before the campaign was finished. Please try again.'

// Sends a request. Explains the problem if the backend cannot be reached.
async function send(method, path, { body, signal } = {}) {
  const headers = {}
  const password = sessionStorage.getItem(PASSWORD_KEY)
  // Encoded, because a header cannot hold every character.
  if (password) headers.Authorization = `Bearer ${encodeURIComponent(password)}`
  if (body) headers['Content-Type'] = 'application/json'

  try {
    return await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body && JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new Error('Could not reach the backend. Check that it is running.', {
      cause: error,
    })
  }
}

// These answers come with a reason that is written for the user.
const STATUSES_WITH_A_REASON = [401, 404, 429, 502, 503]

// Like send(), but any answer other than success becomes an error.
async function sendAndCheck(method, path, options) {
  const response = await send(method, path, options)
  if (response.ok) return response

  const answer =
    STATUSES_WITH_A_REASON.includes(response.status) &&
    (await response.json().catch(() => null))
  const error = new Error(
    answer?.detail || 'The backend had a problem. Please try again.',
  )
  error.status = response.status
  throw error
}

// True if the app is open to us, false if it needs a (different) password.
export async function checkPassword() {
  try {
    await sendAndCheck('GET', '/api/session')
    return true
  } catch (error) {
    if (error.status === 401) return false
    throw error
  }
}

export async function listCampaigns(signal) {
  const response = await sendAndCheck('GET', '/api/campaigns', { signal })
  return response.json()
}

export async function getCampaign(id, signal) {
  const response = await sendAndCheck('GET', `/api/campaigns/${id}`, { signal })
  return response.json()
}

export async function deleteCampaign(id) {
  await sendAndCheck('DELETE', `/api/campaigns/${id}`)
}

// Both return the image as a JPEG file (a Blob). createImage costs money.
export async function getImage(id, signal) {
  const path = `/api/campaigns/${id}/image`
  return (await sendAndCheck('GET', path, { signal })).blob()
}

export async function createImage(id, signal) {
  const path = `/api/campaigns/${id}/image`
  return (await sendAndCheck('POST', path, { signal })).blob()
}

// Starts a campaign. The backend answers one line at a time while the agents
// work, and each line is passed to onEvent as an object.
export async function generateCampaign(brief, { onEvent, signal }) {
  let response
  try {
    response = await sendAndCheck('POST', '/api/campaigns/generate', {
      body: brief,
      signal,
    })
  } catch (error) {
    if (error.status !== 422) throw error
    throw new Error('The backend did not accept this brief. Check each field.', {
      cause: error,
    })
  }

  const reader = response.body
    .pipeThrough(new TextDecoderStream())
    .getReader()
  let unread = ''
  let isComplete = false

  while (true) {
    let chunk
    try {
      chunk = await reader.read()
    } catch (error) {
      if (signal.aborted) throw error
      throw new Error(CONNECTION_LOST, { cause: error })
    }
    if (chunk.done) break

    // A chunk can stop in the middle of a line, so keep the last part for later.
    const lines = (unread + chunk.value).split('\n')
    unread = lines.pop()
    for (const line of lines) {
      const event = JSON.parse(line)
      if (event.type !== 'progress') isComplete = true
      onEvent(event)
    }
  }

  if (!isComplete) throw new Error(CONNECTION_LOST)
}
