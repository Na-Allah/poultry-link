import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, LoaderCircle, LockKeyhole, Mail } from 'lucide-react'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { Banner } from '../../components/Banner'
import { useAuth } from './AuthContext'
import { AuthShell } from './AuthShell'

export function LoginPage() {
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)
    try {
      await login(identifier, password)
      navigate('/')
    } catch (err: unknown) {
      const responseDetail = (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
      setError(responseDetail || 'Unable to sign in. Check your connection and API server.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthShell title="Welcome Back!">
      <p className="-mt-4 mb-6 text-sm text-muted">Sign in to your FarmLink account</p>
      <form onSubmit={submit} className="space-y-4">
        {error && <Banner tone="danger">{error}</Banner>}
        <div className="relative">
          <Mail className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" value={identifier} onChange={(e) => setIdentifier(e.target.value)} placeholder="Email Address or Phone Number" required />
        </div>
        <div className="relative">
          <LockKeyhole className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10 pr-10" type={visible ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" required />
          <button type="button" className="absolute right-3 top-3 text-muted" onClick={() => setVisible(!visible)} aria-label="Toggle password visibility">
            {visible ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
          </button>
        </div>
        <div className="flex items-center justify-between text-sm">
          <label className="flex items-center gap-2 text-muted"><input type="checkbox" className="accent-primary" /> Remember me</label>
          <Link className="font-medium text-primary" to="/forgot-password">Forgot Password?</Link>
        </div>
        <Button className="w-full" type="submit" disabled={isSubmitting}>
          {isSubmitting ? <><LoaderCircle className="mr-2 inline size-4 animate-spin" aria-hidden="true" />Signing in...</> : <>Login <span aria-hidden="true">→</span></>}
        </Button>
      </form>
      <p className="mt-7 text-center text-sm text-muted">
        Don’t have an account? <Link className="font-semibold text-primary" to="/register">Register here</Link>
      </p>
    </AuthShell>
  )
}
