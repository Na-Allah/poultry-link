import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { AuthShell } from './AuthShell'
import { resendOtp, verifyOtp } from './auth'

export function VerifyOtpPage() {
  const location = useLocation()
  const verificationState = location.state as {
    identifier?: string
    identifiers?: string[]
  } | null
  const identifiers = verificationState?.identifiers ?? []
  const identifier = identifiers[0] ?? verificationState?.identifier ?? ''
  const [code, setCode] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    try {
      await verifyOtp(identifier, code)
      if (identifiers.length > 1) {
        navigate('/verify', {
          replace: true,
          state: { identifiers: identifiers.slice(1) },
        })
        return
      }
      navigate('/login')
    } catch (err: unknown) {
      setError((err as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Invalid code')
    }
  }

  const resend = async () => {
    setError('')
    try {
      await resendOtp(identifier)
      setMessage('A new code has been sent.')
    } catch {
      setError('Unable to resend code')
    }
  }

  return (
    <AuthShell title="Verify Your Account">
      <p className="-mt-4 mb-6 text-sm text-muted">Enter the 6-digit code sent to {identifier}</p>
      <form onSubmit={submit} className="space-y-4">
        {error && <Banner tone="danger">{error}</Banner>}
        {message && <Banner tone="trust">{message}</Banner>}
        <Input value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} inputMode="numeric" placeholder="000000" className="text-center text-xl tracking-[0.5em]" required />
        <Button className="w-full" type="submit" disabled={code.length !== 6}>Verify Account</Button>
      </form>
      <p className="mt-6 text-center text-sm text-muted">Didn’t receive it? <button className="font-semibold text-primary" onClick={resend}>Resend OTP</button></p>
      <div className="mt-4 text-center"><Link className="text-sm text-primary" to="/login">Back to Login</Link></div>
    </AuthShell>
  )
}
