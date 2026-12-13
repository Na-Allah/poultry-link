import api from '../../api/axios'

export type AuthTokens = { access: string; refresh: string }
export type UserProfile = {
  id: string
  full_name: string
  email: string | null
  phone: string | null
  is_email_verified: boolean
  is_phone_verified: boolean
}
export type ProfileUpdateResponse = UserProfile & {
  verification_required: string[]
  contact_changed: boolean
}

export async function registerAccount(payload: {
  full_name: string
  email?: string
  phone?: string
  password: string
}) {
  const response = await api.post('/auth/register/', payload)
  return response.data as { detail: string }
}

export async function verifyOtp(identifier: string, code: string) {
  const response = await api.post('/auth/verify/', { identifier, code })
  return response.data as { detail: string }
}

export async function resendOtp(identifier: string) {
  const response = await api.post('/auth/resend-otp/', { identifier })
  return response.data as { detail: string }
}

export async function login(identifier: string, password: string) {
  const response = await api.post('/auth/login/', { identifier, password })
  return response.data as AuthTokens
}

export async function forgotPassword(identifier: string) {
  const response = await api.post('/auth/password/forgot/', { identifier })
  return response.data as { detail: string }
}

export async function resetPassword(identifier: string, code: string, new_password: string) {
  const response = await api.post('/auth/password/reset/', { identifier, code, new_password })
  return response.data as { detail: string }
}

export async function fetchMe() {
  const response = await api.get('/me/')
  return response.data as UserProfile
}

export async function updateMe(payload: {
  full_name: string
  email: string
  phone: string
  current_password?: string
}) {
  const response = await api.patch('/me/', payload)
  return response.data as ProfileUpdateResponse
}
