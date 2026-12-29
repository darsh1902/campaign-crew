import { useRef, useState } from 'react'
import { AGENTS } from '../data/agents.js'
import {
  createImage,
  generateCampaign,
  getCampaign,
  getImage,
} from '../services/api.js'

// Runs a campaign and keeps track of it. `run` is null before the start, then:
// { status: 'running', currentAgent, round }
// { status: 'opening' } while a saved campaign is loading
// { status: 'finished', id, brief, campaign, image }
// { status: 'failed', message }
//
// `image` is made after the campaign, so a failed image never hides the text:
// { status: 'loading' }, { status: 'ready', url }, { status: 'failed', message }
// or { status: 'missing' } for a saved campaign without one.
export function useCampaignRun() {
  const [run, setRun] = useState(null)
  const request = useRef(null)
  const imageUrl = useRef(null)

  // Stops the current run, and frees the memory used by its image.
  function stop() {
    request.current?.abort()
    if (imageUrl.current) URL.revokeObjectURL(imageUrl.current)
    imageUrl.current = null
  }

  // Stops what was happening before, and returns a signal for the new work.
  function begin() {
    stop()
    request.current = new AbortController()
    return request.current.signal
  }

  // `fetchImage` is createImage (paid) or getImage (already saved).
  async function showWithImage(finished, fetchImage, signal) {
    setRun({ ...finished, image: { status: 'loading' } })
    let image
    try {
      const file = await fetchImage(finished.id, signal)
      if (signal.aborted) return
      imageUrl.current = URL.createObjectURL(file)
      image = { status: 'ready', url: imageUrl.current }
    } catch (error) {
      if (signal.aborted) return
      console.error(error)
      image = { status: 'failed', message: error.message }
    }
    setRun({ ...finished, image })
  }

  async function startRun(brief) {
    const signal = begin()
    setRun({ status: 'running', currentAgent: AGENTS[0].id, round: 0 })

    function handleEvent(event) {
      if (signal.aborted) return
      if (event.type === 'progress') {
        setRun({
          status: 'running',
          currentAgent: event.agent,
          round: event.round,
        })
      } else if (event.type === 'result') {
        const { id, campaign } = event
        const finished = { status: 'finished', id, brief, campaign }
        if (id) {
          showWithImage(finished, createImage, signal)
        } else {
          const message = 'An image needs a saved campaign.'
          setRun({ ...finished, image: { status: 'failed', message } })
        }
      } else {
        setRun({ status: 'failed', message: event.message })
      }
    }

    try {
      await generateCampaign(brief, { onEvent: handleEvent, signal })
    } catch (error) {
      if (signal.aborted) return
      console.error(error)
      setRun({ status: 'failed', message: error.message })
    }
  }

  async function openRun(id) {
    const signal = begin()
    setRun({ status: 'opening' })
    try {
      const { brief, campaign, has_image } = await getCampaign(id, signal)
      if (signal.aborted) return
      const finished = { status: 'finished', id, brief, campaign }
      if (has_image) {
        showWithImage(finished, getImage, signal)
      } else {
        setRun({ ...finished, image: { status: 'missing' } })
      }
    } catch (error) {
      if (signal.aborted) return
      console.error(error)
      setRun({ status: 'failed', message: error.message, wasOpening: true })
    }
  }

  // Also cancels the campaign if it is still being made.
  function clearRun() {
    stop()
    setRun(null)
  }

  return {
    run,
    startRun,
    openRun,
    clearRun,
    // Free if the image was already saved: the backend never makes a second one.
    makeImage: () => showWithImage(run, createImage, request.current.signal),
  }
}
