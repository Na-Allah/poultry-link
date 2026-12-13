import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { useCart } from './CartContext'
import { createOrder } from './orders'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function collectErrorMessages(value: unknown, path = ''): string[] {
  if (typeof value === 'string') {
    return [path ? `${path}: ${value}` : value]
  }
  if (Array.isArray(value)) {
    return value.flatMap((item, index) =>
      collectErrorMessages(item, path ? `${path}[${index}]` : String(index)),
    )
  }
  if (isRecord(value)) {
    return Object.entries(value).flatMap(([key, item]) =>
      collectErrorMessages(item, path ? `${path}.${key}` : key),
    )
  }
  return []
}

function getOrderError(error: unknown): string {
  if (!isRecord(error) || !isRecord(error.response) || !isRecord(error.response.data)) {
    return "We couldn't connect to the marketplace. Check your internet connection and try again."
  }

  const status = error.response.status
  const data = error.response.data
  if (typeof data.detail === 'string') return data.detail

  const messages = collectErrorMessages(data)
  if (messages.length) {
    return messages.map((message) => {
      const field = message.split(':', 1)[0].split(/[.[\]]/, 1)[0]
      if (field === 'items') {
        return message.replace(/^items(?:\[\d+\])?(?:\.[^:]+)?:\s*/, 'Cart: ')
      }
      if (field === 'non_field_errors') return message.replace(/^non_field_errors:\s*/, '')
      const labels: Record<string, string> = {
        buyer_phone: 'Phone number',
        delivery_address: 'Delivery address',
        delivery_lga: 'LGA',
        delivery_method: 'Delivery method',
        delivery_state: 'State',
      }
      const label = labels[field] ?? field.replace(/_/g, ' ')
      return message.replace(/^[^:]+:\s*/, `${label}: `)
    }).join(' ')
  }
  if (status === 401) return 'Your session has expired. Sign in again, then place your order.'
  if (status === 429) return "You've tried to place orders too quickly. Wait a moment and try again."
  if (typeof status === 'number' && status >= 500) {
    return "We couldn't place your order right now. No payment has been taken. Please try again shortly."
  }
  return "We couldn't place your order. Check your details and try again."
}

export function CheckoutPage() {
  const { items, clear } = useCart()
  const navigate = useNavigate()
  const [deliveryMethod, setDeliveryMethod] = useState<'pickup' | 'seller_delivery'>('seller_delivery')
  const [deliveryAddress, setDeliveryAddress] = useState('')
  const [deliveryState, setDeliveryState] = useState('')
  const [deliveryLga, setDeliveryLga] = useState('')
  const [buyerPhone, setBuyerPhone] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const subtotal = items.reduce(
    (sum, item) => sum + Number(item.listing.price) * item.quantity,
    0,
  )

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const order = await createOrder({
        items: items.map((item) => ({ listing: item.listing.id, quantity: item.quantity })),
        delivery_method: deliveryMethod,
        delivery_address: deliveryAddress,
        delivery_state: deliveryState,
        delivery_lga: deliveryLga,
        buyer_phone: buyerPhone,
      })
      clear()
      navigate(`/orders/${order.id}`)
    } catch (caught) {
      setError(getOrderError(caught))
    } finally {
      setSubmitting(false)
    }
  }

  if (!items.length) {
    return (
      <main className="mx-auto min-h-screen max-w-4xl px-4 py-6">
        <Banner tone="warning">Your cart is empty. Add a product before checkout.</Banner>
      </main>
    )
  }

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 py-6">
      <h1 className="text-3xl font-semibold">Checkout</h1>
      <form onSubmit={submit} className="mt-6 grid gap-5 md:grid-cols-[1fr_320px]">
        <section className="space-y-4 rounded-xl border border-line bg-surface p-5">
          <label className="block text-sm font-medium">
            Delivery method
            <select
              value={deliveryMethod}
              onChange={(event) => setDeliveryMethod(event.target.value as 'pickup' | 'seller_delivery')}
              className="mt-2 w-full rounded-lg border border-line bg-surface px-3 py-3"
            >
              <option value="seller_delivery">Seller delivery</option>
              <option value="pickup">Pickup</option>
            </select>
          </label>
          <Input label="Delivery address" value={deliveryAddress} onChange={(event) => setDeliveryAddress(event.target.value)} required />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="State" value={deliveryState} onChange={(event) => setDeliveryState(event.target.value)} required />
            <Input label="LGA" value={deliveryLga} onChange={(event) => setDeliveryLga(event.target.value)} required />
          </div>
          <Input label="Buyer phone" value={buyerPhone} onChange={(event) => setBuyerPhone(event.target.value)} required />
          {error && <Banner tone="danger" role="alert">{error}</Banner>}
        </section>
        <aside className="h-fit rounded-xl border border-line bg-surface p-5">
          <h2 className="font-semibold">Order Summary</h2>
          {items.map((item) => (
            <div key={item.listing.id} className="mt-3 flex justify-between gap-3 text-sm">
              <span className="text-muted">{item.listing.title} × {item.quantity}</span>
              <span>₦{(Number(item.listing.price) * item.quantity).toLocaleString()}</span>
            </div>
          ))}
          <div className="mt-4 flex justify-between border-t border-line pt-4">
            <span className="text-muted">Subtotal</span>
            <strong>₦{subtotal.toLocaleString()}</strong>
          </div>
          <Banner tone="trust" className="mt-4 text-sm">Your payment is held securely until you confirm delivery.</Banner>
          <Button type="submit" className="mt-5 w-full" disabled={submitting}>
            {submitting ? 'Placing order...' : 'Place Order'}
          </Button>
        </aside>
      </form>
    </main>
  )
}
