import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Boxes, Clock3, Package, ShoppingBag } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { Card } from '../../components/Card'
import { Input } from '../../components/Input'
import {
  createListing,
  createSellerProfile,
  deleteListing,
  fetchCategories,
  fetchMyListings,
  fetchMySellerProfile,
  resolveMediaUrl,
  uploadListingImage,
  updateListing,
} from '../catalog/catalog'
import { useAuth } from '../auth/AuthContext'
import { fetchOrders } from '../orders/orders'
import { fetchBanks, fetchPayouts, saveBankDetails } from '../payments/payments'

function getBankSetupError(error: unknown): string {
  if (typeof error !== 'object' || error === null || !('response' in error)) {
    return 'Could not verify these bank details. Try again.'
  }
  const response = error.response
  if (typeof response !== 'object' || response === null || !('data' in response)) {
    return 'Could not verify these bank details. Try again.'
  }
  const data = response.data
  if (typeof data !== 'object' || data === null) {
    return 'Could not verify these bank details. Try again.'
  }
  if ('detail' in data && typeof data.detail === 'string') {
    return data.detail
  }
  return 'Could not verify these bank details. Check the account number and selected bank.'
}

export function SellerDashboardPage() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const profileQuery = useQuery({ queryKey: ['seller-me'], queryFn: fetchMySellerProfile })
  const listingsQuery = useQuery({ queryKey: ['seller-my-listings'], queryFn: fetchMyListings })
  const categoriesQuery = useQuery({ queryKey: ['categories'], queryFn: fetchCategories })
  const banksQuery = useQuery({
    queryKey: ['paystack-banks'],
    queryFn: fetchBanks,
    enabled: profileQuery.data?.status === 'verified',
  })
  const payoutsQuery = useQuery({
    queryKey: ['seller-payouts'],
    queryFn: fetchPayouts,
    enabled: Boolean(profileQuery.data),
  })
  const ordersQuery = useQuery({
    queryKey: ['orders', 'seller'],
    queryFn: () => fetchOrders('seller'),
    enabled: Boolean(profileQuery.data),
  })
  const toShipOrdersQuery = useQuery({
    queryKey: ['orders', 'seller', 'PAID'],
    queryFn: () => fetchOrders('seller', 'PAID'),
    enabled: Boolean(profileQuery.data),
  })
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const listingFormRef = useRef<HTMLDivElement>(null)
  const [bankCode, setBankCode] = useState('')
  const [accountNumber, setAccountNumber] = useState('')
  const [listingDraft, setListingDraft] = useState<Record<string, string | number>>({
    title: '',
    description: '',
    category: '',
    price: '',
    unit: 'bird',
    quantity_available: 1,
    min_order_qty: 1,
    breed: '',
    age_weeks: '',
    state: '',
    lga: '',
    status: 'draft',
  })
  const [image, setImage] = useState<File | null>(null)

  useEffect(() => {
    if (showForm) {
      listingFormRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [showForm, editingId])

  const saveListing = useMutation({
    mutationFn: async () => {
      const payload = { ...listingDraft }
      if (payload.age_weeks === '') delete payload.age_weeks
      const listing = editingId
        ? await updateListing(editingId, payload)
        : await createListing(payload)
      if (image) await uploadListingImage(listing.id, image)
      return listing
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['seller-my-listings'] })
      setShowForm(false)
      setEditingId(null)
      setImage(null)
    },
  })

  const removeListing = useMutation({
    mutationFn: (id: string) => deleteListing(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['seller-my-listings'] }),
  })
  const saveBank = useMutation({
    mutationFn: () => saveBankDetails({ account_number: accountNumber, bank_code: bankCode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['seller-me'] })
      setAccountNumber('')
    },
  })

  if (profileQuery.isLoading) return <main className="grid min-h-screen place-items-center text-muted">Loading dashboard...</main>
  if (profileQuery.isError || !profileQuery.data) return <SellerProfileOnboarding />

  const profile = profileQuery.data
  const listings = listingsQuery.data?.results ?? []
  const listingCount = listings.length
  const orderCount = ordersQuery.isError ? '—' : String(ordersQuery.data?.count ?? 0)
  const toShipCount = toShipOrdersQuery.isError
    ? '—'
    : String(toShipOrdersQuery.data?.count ?? 0)
  return (
    <main className="mx-auto min-h-screen max-w-6xl px-4 py-7 pb-24">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge className={profile.status === 'verified' ? 'bg-trust-soft text-trust-ink' : 'bg-accent-soft text-accent-ink'}>{profile.status === 'verified' ? 'Verified Seller' : 'Pending Verification'}</Badge>
          <h1 className="mt-3 text-3xl font-semibold">{profile.farm_name}</h1>
          <p className="mt-1 text-muted">{profile.state}, {profile.lga}</p>
        </div>
        <div className="flex w-full gap-2 sm:w-auto">
          <Link to="/profile" className="flex flex-1 items-center justify-center rounded-lg border border-primary bg-surface px-4 py-2 text-center font-medium text-primary hover:bg-primary-soft sm:flex-none">Edit account profile</Link>
          <Button className="flex-1 sm:flex-none" onClick={() => { setEditingId(null); setShowForm(true) }}>+ New Listing</Button>
          <Button
            className="flex-1 sm:flex-none"
            variant="secondary"
            onClick={async () => {
              await logout()
              navigate('/login', { replace: true })
            }}
          >
            Logout
          </Button>
        </div>
      </section>

      <section className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        {[
          { label: 'Sales', value: '₦0', icon: ShoppingBag },
          { label: 'Orders', value: orderCount, icon: Boxes },
          { label: 'Listings', value: String(listingCount), icon: Package },
          { label: 'To ship', value: toShipCount, icon: Clock3 },
        ].map((item) => (
          <Card key={item.label} className="p-4">
            <item.icon className="text-primary" size={20} />
            <p className="mt-3 text-lg font-semibold">{item.value}</p>
            <p className="text-sm text-muted">{item.label}</p>
          </Card>
        ))}
      </section>
      <div className="mt-4">
        <Link
          to="/seller/orders"
          className="inline-flex rounded-lg border border-primary bg-surface px-4 py-2 font-medium text-primary hover:bg-primary-soft"
        >
          View seller orders
        </Link>
      </div>

      <section className="mt-6 grid gap-5 lg:grid-cols-2">
        <Card>
          <h2 className="text-xl font-semibold">Payout bank details</h2>
          {profile.status !== 'verified' ? (
            <p className="mt-3 rounded-lg bg-accent-soft p-3 text-sm text-accent-ink">
              Your seller profile must be verified before you can add a payout account.
            </p>
          ) : (
            <>
              {profile.bank_name && (
                <p className="mt-3 rounded-lg bg-trust-soft p-3 text-sm text-trust-ink">
                  {profile.bank_name} · {profile.account_number} · {profile.account_name}
                </p>
              )}
              <form
                className="mt-4 grid gap-3"
                onSubmit={(event) => {
                  event.preventDefault()
                  saveBank.mutate()
                }}
              >
                <label className="block text-sm font-medium">
                  Bank
                  <select
                    className="mt-1 w-full rounded-lg border border-line bg-surface px-3 py-3"
                    value={bankCode}
                    onChange={(event) => setBankCode(event.target.value)}
                    required
                  >
                    <option value="">Select a bank</option>
                    {banksQuery.data?.map((bank) => (
                      <option key={bank.code} value={bank.code}>{bank.name}</option>
                    ))}
                  </select>
                </label>
                <Input
                  label="10-digit account number"
                  inputMode="numeric"
                  maxLength={10}
                  value={accountNumber}
                  onChange={(event) => setAccountNumber(event.target.value.replace(/\D/g, ''))}
                  required
                />
                {banksQuery.isError && <p className="text-sm text-danger">Bank list is unavailable. Try again later.</p>}
                {saveBank.isError && (
                  <p className="text-sm text-danger">{getBankSetupError(saveBank.error)}</p>
                )}
                <Button type="submit" disabled={saveBank.isPending || banksQuery.isLoading}>
                  {saveBank.isPending ? 'Verifying account...' : 'Save payout account'}
                </Button>
              </form>
            </>
          )}
        </Card>

        <Card>
          <h2 className="text-xl font-semibold">Payout history</h2>
          {payoutsQuery.isLoading && <p className="mt-3 text-sm text-muted">Loading payouts...</p>}
          {payoutsQuery.isError && <p className="mt-3 text-sm text-danger">Could not load payout history.</p>}
          <div className="mt-3 space-y-3">
            {payoutsQuery.data?.results.map((payout) => (
              <div key={payout.id} className="flex items-center justify-between gap-3 border-b border-line pb-3 last:border-0">
                <div>
                  <p className="font-medium">{payout.order_reference}</p>
                  <p className="text-sm text-muted">{new Date(payout.created_at).toLocaleDateString()}</p>
                  {payout.failure_reason && <p className="mt-1 text-xs text-danger">{payout.failure_reason}</p>}
                </div>
                <div className="text-right">
                  <p className="font-semibold">₦{Number(payout.amount).toLocaleString()}</p>
                  <span className={`text-xs font-medium ${payout.status === 'success' ? 'text-primary' : payout.status === 'failed' ? 'text-danger' : 'text-accent-ink'}`}>
                    {payout.status}
                  </span>
                </div>
              </div>
            ))}
            {payoutsQuery.data?.results.length === 0 && (
              <p className="py-4 text-sm text-muted">No payouts yet.</p>
            )}
          </div>
        </Card>
      </section>

      <div ref={listingFormRef} className="scroll-mt-4">
        {showForm && (
          <Card className="mt-6 overflow-hidden p-4 sm:p-6">
            <h2 className="text-xl font-semibold">{editingId ? 'Edit Listing' : 'Create Listing'}</h2>
            {profile.status !== 'verified' && <p className="mt-2 rounded-lg bg-accent-soft p-3 text-sm text-accent-ink">Your profile is pending admin verification. Save your listing as a draft now.</p>}
            <form className="mt-5 grid min-w-0 gap-4 md:grid-cols-2" onSubmit={(event) => { event.preventDefault(); saveListing.mutate() }}>
              <label className="min-w-0 md:col-span-2"><span className="mb-1 block text-sm font-medium">Title</span><Input value={String(listingDraft.title)} onChange={(event) => setListingDraft({ ...listingDraft, title: event.target.value })} required /></label>
              <label className="min-w-0 md:col-span-2"><span className="mb-1 block text-sm font-medium">Description</span><textarea className="min-h-28 w-full min-w-0 max-w-full rounded-lg border border-line bg-surface p-3" value={String(listingDraft.description)} onChange={(event) => setListingDraft({ ...listingDraft, description: event.target.value })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Category</span><select className="w-full min-w-0 max-w-full rounded-lg border border-line bg-surface p-2.5" value={String(listingDraft.category)} onChange={(event) => setListingDraft({ ...listingDraft, category: event.target.value })} required><option value="">Select category</option>{categoriesQuery.data?.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Status</span><select className="w-full min-w-0 max-w-full rounded-lg border border-line bg-surface p-2.5" value={String(listingDraft.status)} onChange={(event) => setListingDraft({ ...listingDraft, status: event.target.value })}><option value="draft">Draft</option><option value="active" disabled={profile.status !== 'verified'}>Active</option><option value="paused">Paused</option><option value="sold_out">Sold out</option></select></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Price (₦)</span><Input type="number" min="0.01" step="0.01" value={String(listingDraft.price)} onChange={(event) => setListingDraft({ ...listingDraft, price: event.target.value })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Unit</span><select className="w-full min-w-0 max-w-full rounded-lg border border-line bg-surface p-2.5" value={String(listingDraft.unit)} onChange={(event) => setListingDraft({ ...listingDraft, unit: event.target.value })}>{['bird','crate','bag','kg','dozen'].map((unit) => <option key={unit} value={unit}>{unit}</option>)}</select></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Quantity available</span><Input type="number" min="0" value={String(listingDraft.quantity_available)} onChange={(event) => setListingDraft({ ...listingDraft, quantity_available: Number(event.target.value) })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Minimum order</span><Input type="number" min="1" value={String(listingDraft.min_order_qty)} onChange={(event) => setListingDraft({ ...listingDraft, min_order_qty: Number(event.target.value) })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">State</span><Input value={String(listingDraft.state)} onChange={(event) => setListingDraft({ ...listingDraft, state: event.target.value })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">LGA</span><Input value={String(listingDraft.lga)} onChange={(event) => setListingDraft({ ...listingDraft, lga: event.target.value })} required /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Breed (optional)</span><Input value={String(listingDraft.breed)} onChange={(event) => setListingDraft({ ...listingDraft, breed: event.target.value })} /></label>
              <label className="min-w-0"><span className="mb-1 block text-sm font-medium">Age in weeks (optional)</span><Input type="number" min="0" value={String(listingDraft.age_weeks)} onChange={(event) => setListingDraft({ ...listingDraft, age_weeks: event.target.value })} /></label>
              <label className="min-w-0 md:col-span-2"><span className="mb-1 block text-sm font-medium">Image (JPEG, PNG or WebP, max 5 MB)</span><input className="block w-full max-w-full text-sm" type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => setImage(event.target.files?.[0] ?? null)} /></label>
              {saveListing.isError && <p className="text-sm text-danger md:col-span-2">Could not save the listing.</p>}
              <div className="flex gap-3 md:col-span-2"><Button type="submit" disabled={saveListing.isPending}>{saveListing.isPending ? 'Saving...' : 'Save Listing'}</Button><Button type="button" variant="secondary" onClick={() => setShowForm(false)}>Cancel</Button></div>
            </form>
          </Card>
        )}
      </div>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">My Listings</h2>
        <div className="mt-4 grid gap-3">
          {listings.map((listing) => (
            <Card key={listing.id} className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
              <div className="h-28 w-full shrink-0 overflow-hidden rounded-lg bg-background sm:h-20 sm:w-20">
                {listing.images[0] && <img src={resolveMediaUrl(listing.images[0].url)} alt="" className="h-full w-full object-cover" />}
              </div>
              <div className="min-w-0 flex-1"><p className="truncate font-semibold">{listing.title}</p><p className="mt-1 text-sm text-muted">₦{Number(listing.price).toLocaleString()} · {listing.quantity_available} available</p><Badge className="mt-2 bg-background text-muted">{listing.status}</Badge></div>
              <div className="flex w-full gap-2 sm:w-auto">
                <Button className="flex-1 sm:flex-none" variant="secondary" onClick={() => {
                  setEditingId(listing.id)
                  setListingDraft({
                    title: listing.title,
                    description: listing.description,
                    category: listing.category.id,
                    price: listing.price,
                    unit: listing.unit,
                    quantity_available: listing.quantity_available,
                    min_order_qty: listing.min_order_qty,
                    breed: listing.breed,
                    age_weeks: listing.age_weeks ?? '',
                    state: listing.state,
                    lga: listing.lga,
                    status: listing.status,
                  })
                  setShowForm(true)
                }}>Edit</Button>
                <Button className="flex-1 sm:flex-none" variant="destructive" onClick={() => removeListing.mutate(listing.id)}>Delete</Button>
              </div>
            </Card>
          ))}
          {listings.length === 0 && <p className="rounded-xl border border-line bg-surface p-8 text-center text-muted">No listings yet.</p>}
        </div>
      </section>
    </main>
  )
}

function SellerProfileOnboarding() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [data, setData] = useState({
    farm_name: '',
    description: '',
    state: '',
    lga: '',
    address: '',
    phone: '',
  })
  const mutation = useMutation({
    mutationFn: (profile: typeof data) => createSellerProfile(profile),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['seller-me'] }),
  })
  const submit = (event: FormEvent) => {
    event.preventDefault()
    mutation.mutate(data)
  }
  return (
    <main className="mx-auto min-h-screen max-w-2xl px-4 py-10">
      <Card>
        <div className="flex items-start justify-between gap-4">
          <h1 className="text-2xl font-semibold">Become a Seller</h1>
          <div className="flex flex-wrap gap-2">
            <Link to="/profile" className="flex items-center rounded-lg border border-primary bg-surface px-4 py-2 font-medium text-primary hover:bg-primary-soft">Edit account profile</Link>
            <Button
              variant="secondary"
              onClick={async () => {
                await logout()
                navigate('/login', { replace: true })
              }}
            >
              Logout
            </Button>
          </div>
        </div>
        <p className="mt-2 text-muted">Create your farm profile. An admin must verify it before you can publish listings.</p>
        <form onSubmit={submit} className="mt-6 grid gap-4">
          <label><span className="mb-1 block text-sm font-medium">Farm name</span><Input value={data.farm_name} onChange={(event) => setData({ ...data, farm_name: event.target.value })} required /></label>
          <label><span className="mb-1 block text-sm font-medium">Description</span><textarea className="min-h-24 w-full rounded-lg border border-line bg-surface p-3" value={data.description} onChange={(event) => setData({ ...data, description: event.target.value })} /></label>
          <div className="grid gap-4 md:grid-cols-2">
            <label><span className="mb-1 block text-sm font-medium">State</span><Input value={data.state} onChange={(event) => setData({ ...data, state: event.target.value })} required /></label>
            <label><span className="mb-1 block text-sm font-medium">LGA</span><Input value={data.lga} onChange={(event) => setData({ ...data, lga: event.target.value })} required /></label>
          </div>
          <label><span className="mb-1 block text-sm font-medium">Address</span><Input value={data.address} onChange={(event) => setData({ ...data, address: event.target.value })} required /></label>
          <label><span className="mb-1 block text-sm font-medium">Phone</span><Input value={data.phone} onChange={(event) => setData({ ...data, phone: event.target.value })} required /></label>
          {mutation.isError && <p className="text-sm text-danger">Could not create the seller profile.</p>}
          <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? 'Creating...' : 'Create Seller Profile'}</Button>
        </form>
      </Card>
    </main>
  )
}
