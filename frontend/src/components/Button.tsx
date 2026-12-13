import type { ButtonHTMLAttributes } from 'react'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'destructive'
}

export function Button({ variant = 'primary', className = '', ...props }: ButtonProps) {
  const variants = {
    primary: 'bg-primary text-white hover:bg-primary-dark',
    secondary: 'border border-primary bg-surface text-primary hover:bg-primary-soft',
    destructive: 'bg-danger text-white',
  }

  return (
    <button
      className={`rounded-lg px-4 py-2 font-medium focus-visible:ring-2 focus-visible:ring-primary/40 ${variants[variant]} ${className}`}
      {...props}
    />
  )
}
