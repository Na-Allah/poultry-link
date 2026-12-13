import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Mail } from 'lucide-react'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { AuthShell } from './AuthShell'
import { forgotPassword } from './auth'

export function ForgotPasswordPage() {
  const [identifier, setIdentifier] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    try {
      await forgotPassword(identifier)
      navigate('/reset-password', { state: { identifier } })
    } catch (err: unknown) {
      setError((err as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Unable to send reset instructions')
    }
  }

  return (
    <AuthShell title="Forgot Password?" reset>
      <p className="-mt-4 mb-6 text-sm text-muted">Enter your email address or phone number and we'll send reset instructions.</p>
      <form onSubmit={submit} className="space-y-4">
        {error && <Banner tone="danger">{error}</Banner>}
        <div className="relative">
          <Mail className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" value={identifier} onChange={(e) => setIdentifier(e.target.value)} placeholder="Email Address or Phone Number" required />
        </div>
        <Button className="w-full" type="submit">Send Reset Code <span aria-hidden="true">→</span></Button>
      </form>
      <div className="mt-6 text-center"><Link className="text-sm font-medium text-primary" to="/login">← Back to Login</Link></div>
    </AuthShell>
  )
}
