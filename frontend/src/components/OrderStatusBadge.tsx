import { Badge } from './Badge'
import type { OrderStatus } from '../features/orders/orders'

const styles: Record<OrderStatus, string> = {
  PENDING_PAYMENT: 'bg-accent-soft text-accent-ink',
  PAID: 'bg-trust-soft text-trust-ink',
  SHIPPED: 'bg-trust-soft text-trust-ink',
  COMPLETED: 'bg-primary-soft text-primary',
  CANCELLED: 'bg-background text-muted border border-line',
  DISPUTED: 'bg-accent-soft text-accent-ink',
  REFUNDED: 'bg-danger-soft text-danger',
}

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return <Badge className={styles[status]}>{status.replaceAll('_', ' ')}</Badge>
}
