import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { AuthShell } from './AuthShell'
import { resetPassword } from './auth'

function getResetError(error: unknown) {
  const data = (error as { response?: { data?: Record<string, unknown> } }).response?.data
  if (!data) return 'Unable to reset your password. Check your connection and try again.'
  if (data.code === 'invalid_reset') {
    return 'That code is invalid or expired. Request a new reset code and try again.'
  }
  if (typeof data.detail === 'string') return data.detail

  const messages = Object.entries(data).flatMap(([field, value]) => {
    const errors = Array.isArray(value) ? value : [value]
    return errors
      .filter((message): message is string => typeof message === 'string')
      .map((message) =>
        field === 'new_password' ? `New password: ${message}` : message,
      )
  })
  return messages.join(' ') || 'Check the reset code and password, then try again.'
}

export function ResetPasswordPage() {
  const location = useLocation()
  const identifier = (location.state as { identifier?: string } | null)?.identifier || ''
  const [code, setCode] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    if (!identifier) {
      setError('Start from Forgot Password so we know where to send your reset code.')
      return
    }
    if (code.length !== 6) {
      setError('Enter the 6-digit reset code.')
      return
    }
    try {
      await resetPassword(identifier, code, password)
      navigate('/login')
    } catch (err: unknown) {
      setError(getResetError(err))
    }
  }

  return (
    <AuthShell title="Reset Your Password" reset>
      <p className="-mt-4 mb-6 text-sm text-muted">
        Enter the code sent to {identifier || 'your account'} and choose a new password.
      </p>
      <form onSubmit={submit} className="space-y-4">
        {error && <Banner tone="danger">{error}</Banner>}
        <Input
          value={code}
          onChange={(e) => {
            setCode(e.target.value.replace(/\D/g, '').slice(0, 6))
            setError('')
          }}
          placeholder="6-digit code"
          inputMode="numeric"
          autoComplete="one-time-code"
          required
        />
        <div>
          <Input
            type="password"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value)
              setError('')
            }}
            placeholder="New Password"
            minLength={8}
            autoComplete="new-password"
            required
          />
          <p className="mt-1 text-xs text-muted">
            Use at least 8 characters and avoid common or easily guessed passwords.
          </p>
        </div>
        <Button className="w-full" type="submit" disabled={!identifier || code.length !== 6 || !password}>
          Reset Password
        </Button>
      </form>
      <div className="mt-6 flex justify-center gap-4 text-sm">
        <Link className="font-medium text-primary" to="/forgot-password">Request another code</Link>
        <Link className="font-medium text-primary" to="/login">Back to Login</Link>
      </div>
    </AuthShell>
  )
}
