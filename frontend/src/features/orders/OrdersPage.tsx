import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { OrderStatusBadge } from '../../components/OrderStatusBadge'
import { fetchOrders } from './orders'

export function OrdersPage({ role }: { role: 'buyer' | 'seller' }) {
  const query = useQuery({
    queryKey: ['orders', role],
    queryFn: () => fetchOrders(role),
  })

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 py-6">
      <h1 className="text-3xl font-semibold">{role === 'seller' ? 'Seller Orders' : 'My Orders'}</h1>
      {query.isLoading && <p className="mt-6 text-muted">Loading orders...</p>}
      {query.isError && <p className="mt-6 text-danger">Could not load orders.</p>}
      {query.data?.results.length === 0 && (
        <p className="mt-6 rounded-xl border border-line bg-surface p-8 text-center text-muted">No orders yet.</p>
      )}
      <div className="mt-5 space-y-3">
        {query.data?.results.map((order) => (
          <Link key={order.id} to={`/orders/${order.id}`} className="block rounded-xl border border-line bg-surface p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-semibold">{order.reference}</p>
                <p className="mt-1 text-sm text-muted">{new Date(order.created_at).toLocaleString()}</p>
              </div>
              <OrderStatusBadge status={order.status} />
            </div>
            <p className="mt-3 text-sm">Total: <strong>₦{Number(order.total).toLocaleString()}</strong></p>
          </Link>
        ))}
      </div>
    </main>
  )
}
