import { Minus, Plus, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '../../components/Button'
import { useCart } from './CartContext'
import { resolveMediaUrl } from '../catalog/catalog'

export function CartPage() {
  const { items, updateQuantity, removeItem } = useCart()
  const subtotal = items.reduce(
    (sum, item) => sum + Number(item.listing.price) * item.quantity,
    0,
  )

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 py-6">
      <h1 className="text-3xl font-semibold">Your Cart</h1>
      {items.length === 0 ? (
        <div className="mt-6 rounded-xl border border-line bg-surface p-10 text-center">
          <p className="text-muted">Your cart is empty.</p>
          <Link to="/" className="mt-4 inline-block text-sm font-medium text-primary">
            Browse products
          </Link>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-[1fr_320px]">
          <div className="space-y-3">
            {items.map(({ listing, quantity }) => (
              <article key={listing.id} className="flex gap-4 rounded-xl border border-line bg-surface p-4">
                {listing.images[0]?.url ? (
                  <img src={resolveMediaUrl(listing.images[0].url)} alt={listing.title} className="h-24 w-24 rounded-lg object-cover" />
                ) : (
                  <div className="grid h-24 w-24 place-items-center rounded-lg bg-background text-xs text-muted">No image</div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="font-semibold">{listing.title}</p>
                  <p className="mt-1 text-sm text-primary">₦{Number(listing.price).toLocaleString()} / {listing.unit}</p>
                  <div className="mt-3 flex items-center gap-2">
                    <button
                      className="rounded border border-line p-2"
                      aria-label="Decrease quantity"
                      onClick={() => updateQuantity(listing.id, quantity - 1)}
                    >
                      <Minus size={14} />
                    </button>
                    <span className="w-8 text-center text-sm">{quantity}</span>
                    <button
                      className="rounded border border-line p-2"
                      aria-label="Increase quantity"
                      onClick={() => updateQuantity(listing.id, quantity + 1)}
                    >
                      <Plus size={14} />
                    </button>
                    <button
                      className="ml-auto text-danger"
                      aria-label={`Remove ${listing.title}`}
                      onClick={() => removeItem(listing.id)}
                    >
                      <Trash2 size={17} />
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
          <aside className="h-fit rounded-xl border border-line bg-surface p-5">
            <h2 className="font-semibold">Order Summary</h2>
            <div className="mt-4 flex justify-between border-t border-line pt-4">
              <span className="text-muted">Subtotal</span>
              <strong>₦{subtotal.toLocaleString()}</strong>
            </div>
            <Link to="/checkout" className="mt-5 block">
              <Button className="w-full">Proceed to Checkout</Button>
            </Link>
          </aside>
        </div>
      )}
    </main>
  )
}
