// The only file that talks to the backend.
// Online, the website and the backend share one address, so it can stay empty.
const API_URL =
  import.meta.env.VITE_API_URL ??
  // The same host name as the page, or the browser holds back the cookie.
  (import.meta.env.DEV ? `http://${window.location.hostname}:8000` : '')

// Sends a request. Explains the problem if the backend cannot be reached.
async function send(method, path, { body, signal } = {}) {
  try {
    return await fetch(`${API_URL}${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body && JSON.stringify(body),
      signal,
      // Send the cookie that says whose campaigns these are.
      credentials: 'include',
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new Error('Could not reach the backend. Check that it is running.', {
      cause: error,
    })
  }
}

// These answers come with a reason that is written for the user.
const STATUSES_WITH_A_REASON = [403, 404, 429, 502]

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
