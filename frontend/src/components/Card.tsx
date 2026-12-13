import type { HTMLAttributes } from 'react'

export function Card({ className = '', ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={`w-full max-w-full min-w-0 rounded-xl bg-surface shadow-sm ${className}`}
      {...props}
    />
  )
}
