import api, { getApiBaseUrl } from '../../api/axios'

export function resolveMediaUrl(url: string) {
  if (/^https?:\/\//i.test(url)) return url
  const apiUrl = new URL(getApiBaseUrl())
  return `${apiUrl.protocol}//${apiUrl.host}${url.startsWith('/') ? url : `/${url}`}`
}

export type Category = {
  id: string
  name: string
  slug: string
  parent: string | null
}

export type ListingImage = {
  id: string
  url: string
  position: number
}

export type Listing = {
  id: string
  seller: {
    id: string
    farm_name: string
    state: string
    lga: string
    status: string
    rating_avg: string
    rating_count: number
  }
  category: Category
  title: string
  description: string
  price: string
  unit: string
  quantity_available: number
  min_order_qty: number
  breed: string
  age_weeks: number | null
  state: string
  lga: string
  status: string
  images: ListingImage[]
  created_at: string
}

export type PaginatedListings = {
  count: number
  next: string | null
  previous: string | null
  results: Listing[]
}

export async function fetchCategories() {
  const response = await api.get<Category[]>('/categories/')
  return response.data
}

export async function fetchListings(params: Record<string, string | undefined>) {
  const response = await api.get<PaginatedListings>('/listings/', { params })
  return response.data
}

export async function fetchListing(id: string) {
  const response = await api.get<Listing>(`/listings/${id}/`)
  return response.data
}

export async function fetchMySellerProfile() {
  const response = await api.get<SellerProfile>('/sellers/me/')
  return response.data
}

export async function createSellerProfile(data: Omit<SellerProfile, 'id' | 'status' | 'rating_avg' | 'rating_count' | 'created_at'>) {
  const response = await api.post<SellerProfile>('/sellers/', data)
  return response.data
}

export async function updateSellerProfile(data: Partial<SellerProfile>) {
  const response = await api.patch<SellerProfile>('/sellers/me/', data)
  return response.data
}

export type SellerProfile = {
  id: string
  farm_name: string
  description: string
  state: string
  lga: string
  address: string
  phone: string
  status: string
  rating_avg: string
  rating_count: number
  created_at: string
  bank_name?: string
  account_number?: string
  account_name?: string
}

export async function fetchSellerProfile(id: string) {
  const response = await api.get<SellerProfile>(`/sellers/${id}/`)
  return response.data
}

export async function fetchMyListings() {
  const response = await api.get<PaginatedListings>('/sellers/me/listings/')
  return response.data
}

export async function createListing(data: Record<string, string | number>) {
  const response = await api.post<Listing>('/listings/', data)
  return response.data
}

export async function updateListing(id: string, data: Record<string, string | number>) {
  const response = await api.patch<Listing>(`/listings/${id}/`, data)
  return response.data
}

export async function deleteListing(id: string) {
  await api.delete(`/listings/${id}/`)
}

export async function uploadListingImage(id: string, image: File) {
  const form = new FormData()
  form.append('image', image)
  const response = await api.post<ListingImage>(`/listings/${id}/images/`, form)
  return response.data
}
