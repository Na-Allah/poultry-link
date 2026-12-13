import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Minus, Plus, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Badge } from '../../components/Badge'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { fetchListing, resolveMediaUrl } from './catalog'
import { useCart } from '../orders/CartContext'

export function ListingDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { addItem } = useCart()
  const [quantity, setQuantity] = useState(1)
  const [cartError, setCartError] = useState('')
  const query = useQuery({
    queryKey: ['listing', id],
    queryFn: () => fetchListing(id!),
    enabled: Boolean(id),
  })

  if (query.isLoading) return <main className="grid min-h-screen place-items-center text-muted">Loading listing...</main>
  if (query.isError || !query.data) return <main className="grid min-h-screen place-items-center text-danger">Listing not found.</main>

  const listing = query.data
  const image = listing.images[0]?.url
    ? resolveMediaUrl(listing.images[0].url)
    : undefined
  return (
    <main className="mx-auto min-h-screen max-w-6xl px-4 py-5 pb-24">
      <a href="/" className="inline-flex items-center gap-2 text-sm font-medium text-primary"><ArrowLeft size={18} /> Back to marketplace</a>
      <div className="mt-5 grid gap-6 md:grid-cols-[1.05fr_.95fr]">
        <div className="overflow-hidden rounded-xl border border-line bg-surface">
          {image ? <img src={image} alt={listing.title} className="aspect-[4/3] w-full object-cover" /> : <div className="grid aspect-[4/3] place-items-center bg-background text-muted">No image</div>}
          {listing.images.length > 1 && (
            <div className="grid grid-cols-4 gap-2 p-3">
              {listing.images.map((item) => <img key={item.id} src={resolveMediaUrl(item.url)} alt="" className="aspect-square rounded-lg object-cover" />)}
            </div>
          )}
        </div>

        <section>
          {listing.seller.status === 'verified' && <Badge className="bg-trust-soft text-trust-ink"><span className="inline-flex items-center gap-1"><ShieldCheck size={14} /> Verified Seller</span></Badge>}
          <h1 className="mt-3 text-3xl font-semibold">{listing.title}</h1>
          <p className="mt-2 text-muted">{listing.category.name} · {listing.state}, {listing.lga}</p>
          <p className="mt-5 text-2xl font-bold text-primary">₦{Number(listing.price).toLocaleString()} <span className="text-sm font-normal text-muted">/ {listing.unit}</span></p>
          <p className="mt-2 text-sm text-muted">{listing.quantity_available} available · Minimum order {listing.min_order_qty}</p>

          <a href={`/sellers/${listing.seller.id}`} className="mt-5 block rounded-xl border border-line bg-surface p-4">
            <p className="font-semibold">{listing.seller.farm_name}</p>
            <p className="mt-1 text-sm text-muted">{listing.seller.state}, {listing.seller.lga} · ★ {listing.seller.rating_avg} ({listing.seller.rating_count})</p>
          </a>

          <div className="mt-5 flex items-center gap-3">
            <span className="text-sm font-medium">Quantity</span>
            <div className="flex items-center rounded-lg border border-line bg-surface">
              <button className="p-3" onClick={() => setQuantity((value) => Math.max(1, value - 1))}><Minus size={16} /></button>
              <span className="w-10 text-center">{quantity}</span>
              <button className="p-3" onClick={() => setQuantity((value) => Math.min(listing.quantity_available, value + 1))}><Plus size={16} /></button>
            </div>
          </div>
          {cartError && <p className="mt-3 text-sm text-danger">{cartError}</p>}
          <Button
            className="mt-5 w-full"
            onClick={() => {
              if (!addItem(listing, quantity)) {
                setCartError('Cart can contain products from one seller at a time.')
              } else {
                setCartError('')
              }
            }}
          >
            Add to Cart
          </Button>
          <Button
            variant="secondary"
            className="mt-3 w-full"
            onClick={() => {
              if (addItem(listing, quantity)) {
                navigate('/checkout')
              } else {
                setCartError('Cart can contain products from one seller at a time.')
              }
            }}
          >
            Buy Now
          </Button>

          <Banner className="mt-5" tone="trust">
            <div className="flex gap-3"><ShieldCheck className="shrink-0" /><div><p className="font-semibold">Secure transaction</p><p className="mt-1 text-sm">Payment is protected until you confirm receipt.</p></div></div>
          </Banner>
        </section>
      </div>

      <section className="mt-8 rounded-xl border border-line bg-surface p-5">
        <h2 className="font-semibold">Description</h2>
        <p className="mt-2 whitespace-pre-line text-muted">{listing.description}</p>
      </section>
    </main>
  )
}
