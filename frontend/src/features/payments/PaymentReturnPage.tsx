import { useQuery } from '@tanstack/react-query'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Banner } from '../../components/Banner'
import { Button } from '../../components/Button'
import { Card } from '../../components/Card'
import { verifyPayment } from './payments'

export function PaymentReturnPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const reference = searchParams.get('reference') ?? searchParams.get('trxref') ?? ''
  const query = useQuery({
    queryKey: ['payment-verification', reference],
    queryFn: () => verifyPayment(reference),
    enabled: Boolean(reference),
    retry: false,
  })

  return (
    <main className="mx-auto grid min-h-screen max-w-xl place-items-center px-4 py-10">
      <Card className="w-full">
        <h1 className="text-2xl font-semibold">Payment status</h1>
        {query.isLoading && <p className="mt-4 text-muted">Checking your payment with Paystack...</p>}
        {query.isSuccess && (
          <>
            <Banner tone="trust" className="mt-4">Payment confirmed. Your money is held until you confirm delivery.</Banner>
            <Button className="mt-5" onClick={() => navigate(`/orders/${query.data.order_id}`)}>
              View order
            </Button>
          </>
        )}
        {!reference && (
          <Banner tone="warning" className="mt-4">No payment reference was returned. Check your orders for the latest status.</Banner>
        )}
        {query.isError && (
          <Banner tone="warning" className="mt-4">
            We could not confirm this payment yet. Your order will update when Paystack confirms it.
          </Banner>
        )}
        {(query.isError || !reference) && (
          <Button className="mt-5" variant="secondary" onClick={() => navigate('/orders')}>
            Go to my orders
          </Button>
        )}
      </Card>
    </main>
  )
}
