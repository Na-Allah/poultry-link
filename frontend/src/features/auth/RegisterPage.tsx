import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, LoaderCircle, LockKeyhole, Mail, Phone, Store, UserRound } from 'lucide-react'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { AuthShell } from './AuthShell'
import { registerAccount } from './auth'

function getRegistrationError(error: unknown) {
  const data = (error as { response?: { data?: Record<string, unknown> } }).response?.data
  if (!data) return 'Unable to create account. Check your connection and try again.'
  if (typeof data.detail === 'string') return data.detail

  const messages = Object.entries(data).flatMap(([field, value]) => {
    const errors = Array.isArray(value) ? value : [value]
    return errors
      .filter((message): message is string => typeof message === 'string')
      .map((message) => (field === 'non_field_errors' ? message : `${field}: ${message}`))
  })
  return messages.join(' ') || 'Unable to create account. Check the submitted information.'
}

export function RegisterPage() {
  const [accountType, setAccountType] = useState<'buyer' | 'seller'>('buyer')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState('')
  const [consent, setConsent] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const navigate = useNavigate()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    if (!email && !phone) {
      setError('Enter an email address or phone number')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match')
      return
    }
    if (!consent) {
      setError('Please accept the Terms of Service and Privacy Policy')
      return
    }
    setIsSubmitting(true)
    try {
      await registerAccount({
        full_name: fullName,
        email: email || undefined,
        phone: phone || undefined,
        password,
      })
      navigate('/verify', { state: { identifier: email || phone, accountType } })
    } catch (err: unknown) {
      setError(getRegistrationError(err))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthShell title="Create Your Account">
      <p className="-mt-4 mb-5 text-sm text-muted">Join FarmLink today</p>
      <form onSubmit={submit} className="space-y-3">
        {error && <Banner tone="danger">{error}</Banner>}
        <div className="grid grid-cols-2 rounded-lg bg-background p-1">
          <button type="button" onClick={() => setAccountType('buyer')} className={`flex items-center justify-center gap-2 rounded-md py-2 text-sm font-medium ${accountType === 'buyer' ? 'bg-primary text-white' : 'text-muted'}`}>
            <UserRound className="size-4" /> Buyer
          </button>
          <button type="button" onClick={() => setAccountType('seller')} className={`flex items-center justify-center gap-2 rounded-md py-2 text-sm font-medium ${accountType === 'seller' ? 'bg-primary text-white' : 'text-muted'}`}>
            <Store className="size-4" /> Seller
          </button>
        </div>
        <div className="relative">
          <UserRound className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" required />
        </div>
        <div className="relative">
          <Mail className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email Address" />
        </div>
        <div className="relative">
          <Phone className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Phone Number" />
        </div>
        <div className="relative">
          <LockKeyhole className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10 pr-10" type={visible ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" minLength={8} required />
          <button type="button" className="absolute right-3 top-3 text-muted" onClick={() => setVisible(!visible)} aria-label="Toggle password visibility">
            {visible ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
          </button>
        </div>
        <div className="relative">
          <LockKeyhole className="absolute left-3 top-3 size-5 text-muted" />
          <Input className="pl-10" type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Confirm Password" minLength={8} required />
        </div>
        <label className="flex items-start gap-2 text-xs text-muted">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 accent-primary" />
          <span>I agree to the <span className="text-primary">Terms of Service</span> and <span className="text-primary">Privacy Policy</span></span>
        </label>
        <Button className="w-full" type="submit" disabled={isSubmitting}>
          {isSubmitting ? <><LoaderCircle className="mr-2 inline size-4 animate-spin" aria-hidden="true" />Creating account...</> : <>Create Account <span aria-hidden="true">→</span></>}
        </Button>
      </form>
      <p className="mt-4 text-center text-sm text-muted">Already have an account? <Link className="font-semibold text-primary" to="/login">Login here</Link></p>
    </AuthShell>
  )
}
