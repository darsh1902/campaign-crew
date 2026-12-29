// A label, an input (or textarea) and its help or error text.
export default function FormField({
  name,
  label,
  hint,
  error,
  optional = false,
  multiline = false,
  ...inputProps
}) {
  const Input = multiline ? 'textarea' : 'input'
  const messageId = `${name}-message`
  const message = error || hint

  return (
    <div>
      <label htmlFor={name} className="mb-1.5 block font-semibold">
        {label}
        {optional && (
          <span className="ml-2 text-sm font-normal text-muted">Optional</span>
        )}
      </label>
      <Input
        id={name}
        name={name}
        rows={multiline ? 4 : undefined}
        aria-required={!optional}
        aria-invalid={Boolean(error)}
        aria-describedby={message ? messageId : undefined}
        className={`block w-full rounded-xl border bg-white px-4 py-3 placeholder:text-ink/50 ${
          multiline ? 'resize-y' : ''
        } ${error ? 'border-danger' : 'border-ink/30 hover:border-ink/60'}`}
        {...inputProps}
      />
      {message && (
        <p
          id={messageId}
          className={`mt-1.5 text-sm ${error ? 'text-danger' : 'text-muted'}`}
        >
          {message}
        </p>
      )}
    </div>
  )
}
