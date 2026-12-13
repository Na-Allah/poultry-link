import type { HTMLAttributes } from 'react'

type BannerProps = HTMLAttributes<HTMLDivElement> & {
  tone?: 'trust' | 'warning' | 'danger'
}

export function Banner({ tone = 'trust', className = '', ...props }: BannerProps) {
  const tones = {
    trust: 'bg-trust-soft text-trust-ink',
    warning: 'bg-accent-soft text-accent-ink',
    danger: 'bg-danger-soft text-danger',
  }

  return (
    <div
      className={`rounded-lg px-4 py-3 ${tones[tone]} ${className}`}
      {...props}
    />
  )
}
