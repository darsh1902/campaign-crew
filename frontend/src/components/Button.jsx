const VARIANTS = {
  primary: 'border-ink bg-lavender hover:bg-[#e6c2fb]',
  secondary: 'border-ink/30 bg-paper hover:border-ink/60',
}

// With an href this is a link that looks like a button.
export default function Button({
  variant = 'primary',
  type = 'button',
  className = '',
  ...props
}) {
  const Element = props.href ? 'a' : 'button'

  return (
    <Element
      type={props.href ? undefined : type}
      className={`inline-flex items-center justify-center gap-2 rounded-xl border px-5 py-3 font-semibold ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  )
}
