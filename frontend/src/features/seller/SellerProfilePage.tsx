import { useQuery } from '@tanstack/react-query'
import { ShieldCheck } from 'lucide-react'
import { useParams } from 'react-router-dom'
import { Badge } from '../../components/Badge'
import { fetchSellerProfile, fetchListings } from '../catalog/catalog'
import { ListingCard } from '../catalog/ListingCard'
import { fetchSellerReviews } from '../orders/reviews'

export function SellerProfilePage() {
  const { id } = useParams()
  const profileQuery = useQuery({
    queryKey: ['seller', id],
    queryFn: () => fetchSellerProfile(id!),
    enabled: Boolean(id),
  })
  const listingsQuery = useQuery({
    queryKey: ['seller-listings', id],
    queryFn: () => fetchListings({ seller: id }),
    enabled: Boolean(id),
  })
  const reviewsQuery = useQuery({
    queryKey: ['seller-reviews', id],
    queryFn: () => fetchSellerReviews(id!),
    enabled: Boolean(id),
  })

  if (profileQuery.isLoading) return <main className="grid min-h-screen place-items-center text-muted">Loading seller...</main>
  if (profileQuery.isError || !profileQuery.data) return <main className="grid min-h-screen place-items-center text-danger">Seller not found.</main>
  const profile = profileQuery.data
  return (
    <main className="mx-auto min-h-screen max-w-6xl px-4 py-8">
      <section className="rounded-xl border border-line bg-surface p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <Badge className="bg-trust-soft text-trust-ink"><span className="inline-flex items-center gap-1"><ShieldCheck size={14} /> Verified Seller</span></Badge>
            <h1 className="mt-3 text-3xl font-semibold">{profile.farm_name}</h1>
            <p className="mt-2 text-muted">{profile.state}, {profile.lga}</p>
          </div>
          <div className="text-right">
            <p className="font-semibold">★ {profile.rating_avg}</p>
            <p className="text-sm text-muted">{profile.rating_count} ratings</p>
          </div>
        </div>
        {profile.description && <p className="mt-5 max-w-2xl text-muted">{profile.description}</p>}
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Farm Listings</h2>
        <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
          {listingsQuery.data?.results.map((listing) => <ListingCard key={listing.id} listing={listing} />)}
        </div>
        {listingsQuery.data?.results.length === 0 && <p className="mt-4 rounded-xl border border-line bg-surface p-8 text-center text-muted">This seller has no active listings.</p>}
      </section>
      <section className="mt-8">
        <h2 className="text-xl font-semibold">Reviews</h2>
        <div className="mt-4 space-y-3">
          {reviewsQuery.data?.results.map((review) => (
            <article key={review.id} className="rounded-xl border border-line bg-surface p-4">
              <p className="font-semibold text-primary">★ {review.rating}/5</p>
              {review.comment && <p className="mt-2 text-muted">{review.comment}</p>}
              <p className="mt-2 text-sm text-muted">{review.buyer_name}</p>
            </article>
          ))}
          {reviewsQuery.data?.results.length === 0 && <p className="mt-4 text-muted">No reviews yet.</p>}
        </div>
      </section>
    </main>
  )
}
