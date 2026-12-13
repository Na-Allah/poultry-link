import { useState } from 'react'
import { ShoppingCart } from 'lucide-react'
import { Badge } from '../../components/Badge'
import { Card } from '../../components/Card'
import type { Listing } from './catalog'
import { resolveMediaUrl } from './catalog'
import { useCart } from '../orders/CartContext'

export function ListingCard({ listing }: { listing: Listing }) {
  const image = listing.images[0]?.url
    ? resolveMediaUrl(listing.images[0].url)
    : undefined
  const [imageFailed, setImageFailed] = useState(false)
  const { addItem } = useCart()
  return (
    <Card className="group h-full min-w-0 overflow-hidden p-0">
      <div className="flex h-full min-w-0 flex-col">
        <a href={`/listings/${listing.id}`} className="relative block aspect-[4/3] bg-background">
          {image && !imageFailed ? (
            <img
              src={image}
              alt={listing.title}
              className="absolute inset-0 block h-full w-full object-cover"
              onError={() => setImageFailed(true)}
            />
          ) : (
            <div className="absolute inset-0 grid place-items-center text-muted">No image</div>
          )}
          {listing.seller.status === 'verified' && (
            <Badge className="absolute left-2 top-2 bg-primary-soft text-primary">✓ Verified</Badge>
          )}
        </a>
        <div className="flex min-w-0 p-2 flex-1 flex-col p-0">
          <a href={`/listings/${listing.id}`} className="min-w-0">
            <h3 className="line-clamp-2 min-h-9 text-sm font-semibold text-ink sm:line-clamp-1 sm:min-h-6 sm:text-base">{listing.title}</h3>
          </a>
          <div className="mt-auto flex items-end justify-between">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-primary sm:text-base">₦{Number(listing.price).toLocaleString()} <span className="text-[11px] font-normal text-muted">/{listing.unit}</span></p>
              <p className="mt-1 text-xs text-accent-ink">★ {listing.seller.rating_avg}</p>
            </div>
            <button
              type="button"
              aria-label={`Add ${listing.title} to cart`}
              className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-primary text-white"
              onClick={() => addItem(listing, listing.min_order_qty)}
            >
              <ShoppingCart size={17} />
            </button>
          </div>
        </div>
      </div>
    </Card>
  )
}
