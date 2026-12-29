import { useEffect, useState } from 'react'
import { checkPassword, setPassword } from '../services/api.js'
import Button from './Button.jsx'
import FormField from './FormField.jsx'

// Shows the app only after the backend has accepted the password.
export default function PasswordGate({ children }) {
  const [status, setStatus] = useState('checking') // or 'locked', 'open'
  const [value, setValue] = useState('')
  const [error, setError] = useState('')

  function showProblem(problem) {
    setStatus('locked')
    setError(problem.message)
  }

  // The app may already be open: the password was entered before, or none is set.
  useEffect(() => {
    checkPassword()
      .then((isOpen) => setStatus(isOpen ? 'open' : 'locked'))
      .catch(showProblem)
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setPassword(value.trim())
    try {
      if (await checkPassword()) setStatus('open')
      else setError('That password is not right.')
    } catch (problem) {
      showProblem(problem)
    }
  }

  if (status === 'open') return children

  return (
    <main className="flex min-h-screen items-center justify-center p-5">
      {status === 'checking' ? (
        <p role="status" className="text-lg text-muted">
          Opening Campaign Crew…
        </p>
      ) : (
        <form
          onSubmit={handleSubmit}
          noValidate
          className="w-full max-w-md space-y-5 rounded-2xl border border-ink/15 bg-paper p-6 sm:p-8"
        >
          <div className="flex items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="size-8" />
            <h1 className="font-serif text-3xl font-medium tracking-tight">
              Campaign Crew
            </h1>
          </div>
          <FormField
            name="password"
            type="password"
            label="Password"
            hint="Ask the owner of this app for the password."
            autoComplete="current-password"
            value={value}
            error={error}
            onChange={(event) => setValue(event.target.value)}
          />
          <Button type="submit" className="w-full">
            Open the app
          </Button>
        </form>
      )}
    </main>
  )
}
