import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Card } from '../../components/Card'
import { Input } from '../../components/Input'
import { useAuth } from './AuthContext'
import { fetchMe, updateMe } from './auth'

type ProfileDraft = {
  full_name: string
  email: string
  phone: string
  current_password: string
}

function getErrorMessage(error: unknown) {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = error.response
    if (typeof response === 'object' && response !== null && 'data' in response) {
      const data = response.data
      if (typeof data === 'object' && data !== null && 'detail' in data && typeof data.detail === 'string') {
        return data.detail
      }
    }
  }
  return 'Could not save your profile. Check the details and try again.'
}

export function ProfileEditPage() {
  const { logout, updateUser } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const profileQuery = useQuery({ queryKey: ['me'], queryFn: fetchMe })
  const [edits, setEdits] = useState<Partial<ProfileDraft>>({})
  const [message, setMessage] = useState('')

  const saveProfile = useMutation({
    mutationFn: updateMe,
    onSuccess: async (result) => {
      queryClient.setQueryData(['me'], result)
      if (result.contact_changed) {
        await logout()
        if (result.verification_required.length > 0) {
          navigate('/verify', {
            state: { identifiers: result.verification_required },
            replace: true,
          })
        } else {
          navigate('/login', { replace: true })
        }
        return
      }
      updateUser(result)
      setEdits((current) => ({ ...current, current_password: '' }))
      setMessage('Your profile has been updated.')
    },
  })

  if (profileQuery.isLoading) {
    return <main className="grid min-h-screen place-items-center text-muted">Loading profile...</main>
  }
  if (profileQuery.isError || !profileQuery.data) {
    return <main className="grid min-h-screen place-items-center text-danger">Could not load your profile.</main>
  }

  const profile = profileQuery.data
  const draft: ProfileDraft = {
    full_name: edits.full_name ?? profile.full_name,
    email: edits.email ?? profile.email ?? '',
    phone: edits.phone ?? profile.phone ?? '',
    current_password: edits.current_password ?? '',
  }
  const contactChanged =
    draft.email.trim().toLowerCase() !== (profile.email ?? '') ||
    draft.phone.trim() !== (profile.phone ?? '')
  const submit = (event: FormEvent) => {
    event.preventDefault()
    setMessage('')
    saveProfile.mutate({
      full_name: draft.full_name.trim(),
      email: draft.email.trim(),
      phone: draft.phone.trim(),
      ...(contactChanged ? { current_password: draft.current_password } : {}),
    })
  }

  return (
    <main className="mx-auto min-h-screen max-w-3xl px-4 py-8">
      <h1 className="text-3xl font-semibold">Your Profile</h1>
      <p className="mt-2 text-muted">Update your account name and contact details.</p>
      <Card className="mt-6">
        <form onSubmit={submit} className="space-y-5">
          {message && <Banner tone="trust">{message}</Banner>}
          {saveProfile.isError && <Banner tone="danger">{getErrorMessage(saveProfile.error)}</Banner>}
          <Input
            label="Full name"
            autoComplete="name"
            value={draft.full_name}
            onChange={(event) => setEdits({ ...edits, full_name: event.target.value })}
            maxLength={150}
            required
          />
          <div>
            <Input
              label="Email address"
              type="email"
              autoComplete="email"
              value={draft.email}
              onChange={(event) => setEdits({ ...edits, email: event.target.value })}
            />
            <p className="mt-1 text-xs text-muted">
              {profile.is_email_verified ? 'Verified' : 'Not verified'}
            </p>
          </div>
          <div>
            <Input
              label="Phone number"
              type="tel"
              autoComplete="tel"
              value={draft.phone}
              onChange={(event) => setEdits({ ...edits, phone: event.target.value })}
              placeholder="e.g. 08012345678"
            />
            <p className="mt-1 text-xs text-muted">
              {profile.is_phone_verified ? 'Verified' : 'Not verified'}
            </p>
          </div>
          {contactChanged && (
            <div className="space-y-2">
              <Input
                label="Current password"
                type="password"
                autoComplete="current-password"
                value={draft.current_password}
                onChange={(event) => setEdits({ ...edits, current_password: event.target.value })}
                required
              />
              <p className="text-sm text-muted">
                Contact changes require your current password and verification. You&apos;ll need to sign in again.
              </p>
            </div>
          )}
          <Button type="submit" disabled={saveProfile.isPending}>
            {saveProfile.isPending ? 'Saving...' : 'Save changes'}
          </Button>
        </form>
      </Card>
    </main>
  )
}
