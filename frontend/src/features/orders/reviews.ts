import api from '../../api/axios'

export type Review = {
  id: string
  rating: number
  comment: string
  buyer_name: string
  created_at: string
}

export type PaginatedReviews = {
  count: number
  next: string | null
  previous: string | null
  results: Review[]
}

export async function fetchMyOrderReview(orderId: string) {
  const response = await api.get<Review>(`/orders/${orderId}/review/`)
  return response.data
}

export async function createOrderReview(orderId: string, rating: number, comment: string) {
  const response = await api.post<Review>(`/orders/${orderId}/review/`, {
    rating,
    comment,
  })
  return response.data
}

export async function fetchSellerReviews(sellerId: string) {
  const response = await api.get<PaginatedReviews>(`/sellers/${sellerId}/reviews/`)
  return response.data
}
