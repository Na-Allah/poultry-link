import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, PackageCheck, Truck, Wallet } from 'lucide-react'
import { useParams } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Input } from '../../components/Input'
import { OrderStatusBadge } from '../../components/OrderStatusBadge'
import { useAuth } from '../auth/AuthContext'
import { fetchDispute, initializePayment, openDispute } from '../payments/payments'
import { createOrderReview, fetchMyOrderReview } from './reviews'
import { cancelOrder, confirmOrder, fetchOrder, shipOrder } from './orders'

const timeline = [
  { status: 'PENDING_PAYMENT', label: 'Order placed', icon: PackageCheck },
  { status: 'PAID', label: 'Payment confirmed', icon: Wallet },
  { status: 'SHIPPED', label: 'Shipped', icon: Truck },
  { status: 'COMPLETED', label: 'Confirmed received', icon: Check },
] as const

export function OrderDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const [paymentEmail, setPaymentEmail] = useState('')
  const [disputeReason, setDisputeReason] = useState('')
  const [reviewRating, setReviewRating] = useState(5)
  const [reviewComment, setReviewComment] = useState('')
  const queryClient = useQueryClient()
  const query = useQuery({
    queryKey: ['order', id],
    queryFn: () => fetchOrder(id!),
    enabled: Boolean(id),
  })

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ['order', id] })
    await queryClient.invalidateQueries({ queryKey: ['orders'] })
  }
  const cancelMutation = useMutation({ mutationFn: () => cancelOrder(id!), onSuccess: refresh })
  const shipMutation = useMutation({ mutationFn: () => shipOrder(id!), onSuccess: refresh })
  const confirmMutation = useMutation({ mutationFn: () => confirmOrder(id!), onSuccess: refresh })
  const paymentMutation = useMutation({
    mutationFn: () => initializePayment(id!, user?.email ? undefined : paymentEmail),
    onSuccess: (payment) => window.location.assign(payment.authorization_url),
  })
  const disputeMutation = useMutation({
    mutationFn: () => openDispute(id!, disputeReason),
    onSuccess: refresh,
  })
  const reviewMutation = useMutation({
    mutationFn: () => createOrderReview(id!, reviewRating, reviewComment),
    onSuccess: refresh,
  })
  const disputeQuery = useQuery({
    queryKey: ['dispute', id],
    queryFn: () => fetchDispute(id!),
    enabled: Boolean(id) && Boolean(query.data?.status === 'DISPUTED'),
    retry: false,
  })
  const reviewQuery = useQuery({
    queryKey: ['review', id],
    queryFn: () => fetchMyOrderReview(id!),
    enabled: Boolean(id) && Boolean(query.data?.status === 'COMPLETED'),
    retry: false,
  })

  if (query.isLoading) return <main className="grid min-h-screen place-items-center text-muted">Loading order...</main>
  if (query.isError || !query.data) return <main className="grid min-h-screen place-items-center text-danger">Order not found.</main>

  const order = query.data
  const isBuyer = order.buyer === user?.id
  const statusIndex = timeline.findIndex((item) => item.status === order.status)

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-muted">Order</p>
          <h1 className="text-3xl font-semibold">{order.reference}</h1>
        </div>
        <OrderStatusBadge status={order.status} />
      </div>

      <section className="mt-6 rounded-xl border border-line bg-surface p-5">
        <h2 className="font-semibold">Status timeline</h2>
        {order.status === 'CANCELLED' ? (
          <p className="mt-4 text-muted">This order was cancelled.</p>
        ) : (
          <div className="mt-5 grid grid-cols-2 gap-4 md:grid-cols-4">
            {timeline.map((item, index) => {
              const Icon = item.icon
              const complete = index <= statusIndex
              return (
                <div key={item.status} className="text-center">
                  <div className={`mx-auto grid h-10 w-10 place-items-center rounded-full ${complete ? 'bg-primary text-white' : 'bg-background text-muted'}`}>
                    <Icon size={18} />
                  </div>
                  <p className={`mt-2 text-xs ${complete ? 'font-semibold text-primary' : 'text-muted'}`}>{item.label}</p>
                </div>
              )
            })}
          </div>
        )}
      </section>

      <div className="mt-5 grid gap-5 md:grid-cols-[1fr_320px]">
        <section className="rounded-xl border border-line bg-surface p-5">
          <h2 className="font-semibold">Items</h2>
          <div className="mt-4 space-y-3">
            {order.items.map((item) => (
              <div key={item.id} className="flex justify-between gap-4 border-b border-line pb-3 last:border-0">
                <div>
                  <p className="font-medium">{item.title_snapshot}</p>
                  <p className="text-sm text-muted">{item.quantity} × ₦{Number(item.unit_price).toLocaleString()}</p>
                </div>
                <strong>₦{Number(item.line_total).toLocaleString()}</strong>
              </div>
            ))}
          </div>
        </section>
        <aside className="h-fit rounded-xl border border-line bg-surface p-5">
          <h2 className="font-semibold">Delivery</h2>
          <p className="mt-3 text-sm text-muted">{order.delivery_address}</p>
          <p className="text-sm text-muted">{order.delivery_lga}, {order.delivery_state}</p>
          <p className="mt-4 text-sm text-muted">Phone: {order.buyer_phone}</p>
          <div className="mt-5 border-t border-line pt-4">
            <p className="flex justify-between"><span className="text-muted">Subtotal</span><strong>₦{Number(order.subtotal).toLocaleString()}</strong></p>
            <p className="mt-2 flex justify-between"><span className="text-muted">Total</span><strong>₦{Number(order.total).toLocaleString()}</strong></p>
          </div>
          {isBuyer && order.status === 'PENDING_PAYMENT' && (
            <>
              {!user?.email && (
                <Input
                  className="mt-5"
                  label="Email for your Paystack receipt"
                  type="email"
                  autoComplete="email"
                  value={paymentEmail}
                  onChange={(event) => setPaymentEmail(event.target.value)}
                  required
                />
              )}
              <Button className="mt-3 w-full" onClick={() => paymentMutation.mutate()} disabled={paymentMutation.isPending || (!user?.email && !paymentEmail.trim())} aria-busy={paymentMutation.isPending}>
                {paymentMutation.isPending ? 'Connecting to Paystack...' : 'Pay securely with Paystack'}
              </Button>
              <Button variant="destructive" className="mt-2 w-full" onClick={() => cancelMutation.mutate()} disabled={cancelMutation.isPending} aria-busy={cancelMutation.isPending}>
                {cancelMutation.isPending ? 'Cancelling order...' : 'Cancel Order'}
              </Button>
            </>
          )}
          {!isBuyer && order.status === 'PAID' && (
            <Button className="mt-5 w-full" onClick={() => shipMutation.mutate()} disabled={shipMutation.isPending} aria-busy={shipMutation.isPending}>
              {shipMutation.isPending ? 'Marking as shipped...' : 'Mark Shipped'}
            </Button>
          )}
          {isBuyer && order.status === 'SHIPPED' && (
            <>
              <Button className="mt-5 w-full" onClick={() => confirmMutation.mutate()} disabled={confirmMutation.isPending} aria-busy={confirmMutation.isPending}>
                {confirmMutation.isPending ? 'Confirming receipt...' : 'Confirm Received'}
              </Button>
              <label className="mt-4 block text-sm font-medium" htmlFor="dispute-reason">Dispute reason</label>
              <textarea
                id="dispute-reason"
                className="mt-1 min-h-24 w-full rounded-lg border border-line bg-surface px-3 py-2 text-ink focus:border-primary focus:ring-2 focus:ring-primary/40"
                value={disputeReason}
                onChange={(event) => setDisputeReason(event.target.value)}
                maxLength={1000}
              />
              <Button variant="destructive" className="mt-2 w-full" onClick={() => disputeMutation.mutate()} disabled={disputeMutation.isPending || !disputeReason.trim()} aria-busy={disputeMutation.isPending}>
                {disputeMutation.isPending ? 'Opening dispute...' : 'Open Dispute'}
              </Button>
            </>
          )}
          {isBuyer && order.status === 'DISPUTED' && (
            <Banner tone="warning" className="mt-5">
              This order is disputed. Funds will remain held until an admin resolves the dispute.
            </Banner>
          )}
          {isBuyer && disputeQuery.data?.status === 'resolved' && (
            <Banner tone={disputeQuery.data.resolution === 'refund_buyer' ? 'danger' : 'trust'} className="mt-5">
              {disputeQuery.data.resolution === 'refund_buyer'
                ? 'Dispute resolved: refund requested.'
                : 'Dispute resolved: payment released to the seller.'}
            </Banner>
          )}
          {isBuyer && order.status === 'COMPLETED' && !reviewQuery.data && (
            <div className="mt-5 border-t border-line pt-4">
              <h2 className="font-semibold">Leave a review</h2>
              <label className="mt-3 block text-sm text-muted" htmlFor="review-rating">Rating</label>
              <select
                id="review-rating"
                className="mt-1 w-full rounded-lg border border-line bg-surface px-3 py-2"
                value={reviewRating}
                onChange={(event) => setReviewRating(Number(event.target.value))}
              >
                {[5, 4, 3, 2, 1].map((rating) => <option key={rating} value={rating}>{rating} / 5</option>)}
              </select>
              <label className="mt-3 block text-sm text-muted" htmlFor="review-comment">Comment</label>
              <textarea
                id="review-comment"
                className="mt-1 min-h-20 w-full rounded-lg border border-line bg-surface px-3 py-2 text-ink focus:border-primary focus:ring-2 focus:ring-primary/40"
                value={reviewComment}
                onChange={(event) => setReviewComment(event.target.value)}
                maxLength={1000}
              />
              <Button className="mt-2 w-full" onClick={() => reviewMutation.mutate()} disabled={reviewMutation.isPending} aria-busy={reviewMutation.isPending}>
                {reviewMutation.isPending ? 'Submitting...' : 'Submit Review'}
              </Button>
            </div>
          )}
          {isBuyer && reviewQuery.data && (
            <Banner tone="trust" className="mt-5">You reviewed this order: {reviewQuery.data.rating}/5.</Banner>
          )}
          {(cancelMutation.isError || shipMutation.isError || confirmMutation.isError || paymentMutation.isError || disputeMutation.isError || reviewMutation.isError) && (
            <p className="mt-3 text-sm text-danger" role="alert">The order action could not be completed.</p>
          )}
        </aside>
      </div>
      <Banner tone="trust" className="mt-5">Your payment is protected until you confirm receipt.</Banner>
    </main>
  )
}
