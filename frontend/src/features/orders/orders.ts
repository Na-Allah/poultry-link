import api from '../../api/axios'

export type OrderStatus =
  | 'PENDING_PAYMENT'
  | 'PAID'
  | 'SHIPPED'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'DISPUTED'
  | 'REFUNDED'

export type OrderItem = {
  id: string
  listing: string
  title_snapshot: string
  unit_price: string
  quantity: number
  line_total: string
}

export type Order = {
  id: string
  reference: string
  buyer: string
  seller: string
  status: OrderStatus
  subtotal: string
  platform_fee: string
  total: string
  delivery_method: 'pickup' | 'seller_delivery'
  delivery_address: string
  delivery_state: string
  delivery_lga: string
  buyer_phone: string
  paid_at: string | null
  shipped_at: string | null
  delivered_confirmed_at: string | null
  auto_confirm_at: string | null
  expires_at: string | null
  items: OrderItem[]
  created_at: string
  updated_at: string
}

export type PaginatedOrders = {
  count: number
  next: string | null
  previous: string | null
  results: Order[]
}

export type CreateOrderPayload = {
  items: Array<{ listing: string; quantity: number }>
  delivery_method: 'pickup' | 'seller_delivery'
  delivery_address: string
  delivery_state: string
  delivery_lga: string
  buyer_phone: string
}

export async function fetchOrders(
  role: 'buyer' | 'seller' = 'buyer',
  status?: OrderStatus,
) {
  const response = await api.get<PaginatedOrders>('/orders/', {
    params: { role, status },
  })
  return response.data
}

export async function fetchOrder(id: string) {
  const response = await api.get<Order>(`/orders/${id}/`)
  return response.data
}

export async function createOrder(payload: CreateOrderPayload) {
  const response = await api.post<Order>('/orders/', payload)
  return response.data
}

export async function cancelOrder(id: string) {
  const response = await api.post<Order>(`/orders/${id}/cancel/`)
  return response.data
}

export async function shipOrder(id: string) {
  const response = await api.post<Order>(`/orders/${id}/ship/`)
  return response.data
}

export async function confirmOrder(id: string) {
  const response = await api.post<Order>(`/orders/${id}/confirm-received/`)
  return response.data
}
