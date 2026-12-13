import api from '../../api/axios'

export type Bank = {
  name: string
  code: string
}

export type Payout = {
  id: string
  order_reference: string
  amount: string
  status: 'pending' | 'success' | 'failed'
  provider_reference: string | null
  failure_reason: string
  created_at: string
}

export type PaginatedPayouts = {
  count: number
  next: string | null
  previous: string | null
  results: Payout[]
}

export type PaymentVerification = {
  status: 'success'
  order_id: string
}

export type Dispute = {
  id: string
  order: string
  reason: string
  status: 'open' | 'resolved'
  resolution: 'release_to_seller' | 'refund_buyer' | ''
  admin_note: string
  resolved_at: string | null
  created_at: string
}

export async function initializePayment(orderId: string, email?: string) {
  const response = await api.post<{ authorization_url: string; reference: string }>(
    `/orders/${orderId}/pay/`,
    email ? { email } : {},
  )
  return response.data
}

export async function verifyPayment(reference: string) {
  const response = await api.get<PaymentVerification>('/payments/verify/', {
    params: { reference },
  })
  return response.data
}

export async function fetchBanks() {
  const response = await api.get<Bank[]>('/payments/banks/')
  return response.data
}

export async function saveBankDetails(data: {
  account_number: string
  bank_code: string
}) {
  const response = await api.post('/sellers/me/bank-details/', data)
  return response.data
}

export async function fetchPayouts() {
  const response = await api.get<PaginatedPayouts>('/sellers/me/payouts/')
  return response.data
}

export async function fetchDispute(orderId: string) {
  const response = await api.get<Dispute>(`/orders/${orderId}/dispute/`)
  return response.data
}

export async function openDispute(orderId: string, reason: string) {
  const response = await api.post<Dispute>(`/orders/${orderId}/dispute/`, { reason })
  return response.data
}
