import type { InputHTMLAttributes } from 'react'

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  error?: string
  label?: string
}

export function Input({ error, label, className = '', ...props }: InputProps) {
  return (
    <label className="block">
      {label && <span className="mb-2 block text-sm font-medium">{label}</span>}
      <input
        className={`block min-w-0 w-full max-w-full rounded-lg border bg-surface px-3 py-2 text-ink focus:border-primary focus:ring-2 focus:ring-primary/40 ${error ? 'border-danger' : 'border-line'} ${className}`}
        {...props}
      />
      {error && <span className="mt-1 block text-sm text-danger">{error}</span>}
    </label>
  )
}
