import { useQuery } from '@tanstack/react-query'
import { Grid2X2, Home, Menu, MessageCircle, PackageCheck, Search, ShoppingCart, User } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { useCart } from '../orders/CartContext'
import { fetchCategories, fetchListings } from './catalog'
import { ListingCard } from './ListingCard'

export function BrowsePage() {
  const { user, logout } = useAuth()
  const { items: cartItems } = useCart()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const [query, setQuery] = useState(params.get('q') ?? '')
  const cartCount = cartItems.reduce((total, item) => total + item.quantity, 0)
  const categoriesQuery = useQuery({ queryKey: ['categories'], queryFn: fetchCategories })
  const listingsQuery = useQuery({
    queryKey: ['listings', Object.fromEntries(params)],
    queryFn: () => fetchListings(Object.fromEntries(params)),
  })

  const applySearch = (event: FormEvent) => {
    event.preventDefault()
    const next = new URLSearchParams(params)
    if (query.trim()) next.set('q', query.trim())
    else next.delete('q')
    setParams(next)
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-30 border-b border-line bg-surface md:border-0 md:bg-primary md:text-white">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
          <a href="/" className="flex shrink-0 items-center gap-2 text-lg font-bold text-primary md:text-white">
            <svg viewBox="0 0 24 24" className="h-7 w-7 fill-current" aria-hidden="true">
              <path d="M20.8 3.2c-5.7.2-9.7 2-11.8 5.3-1.7 2.7-1.3 5.6-.8 7.2l2.1-2.1c.6-.6 1.2-1.1 1.9-1.5l1.2 1.2c-.7.4-1.3.9-1.9 1.5l-2.1 2.1c1.7.5 4.6.9 7.3-.8 3.3-2.1 5.1-6.1 5.3-11.8-.3-.7-.7-1.1-1.2-1.1ZM4.1 9.1c1.8-.2 3.3.2 4.4 1.3-.1 1-.1 2.1.1 3.1-1.2-.7-2.6-1-4.2-.8C2.8 12.9 2.3 11.1 2 9.2c.7 0 1.4-.1 2.1-.1Zm3.7 5.8c-1.3.2-2.4.7-3.3 1.6-.9.9-1.4 2-1.6 3.3 1.3-.2 2.4-.7 3.3-1.6.9-.9 1.4-2 1.6-3.3Z" />
            </svg>
            <span>FarmLink</span>
          </a>
          <form onSubmit={applySearch} className="mx-auto hidden w-full max-w-lg md:flex">
            <label className="flex w-full">
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search products..."
                className="w-full rounded-l-lg bg-white px-4 py-2 text-ink"
              />
              <button className="grid w-12 place-items-center rounded-r-lg bg-accent text-ink" aria-label="Search">
                <Search size={18} />
              </button>
            </label>
          </form>
          <nav className="ml-auto flex items-center gap-3">
            {user ? (
              <>
                <Link to="/profile" className="hidden rounded-lg border border-white/40 px-3 py-2 md:inline">Profile</Link>
                <a href="/seller/dashboard" className="hidden rounded-lg border border-white/40 px-3 py-2 md:inline">Dashboard</a>
                <button
                  type="button"
                  className="hidden rounded-lg border border-white/40 px-3 py-2 md:inline"
                  onClick={async () => {
                    await logout()
                    navigate('/login', { replace: true })
                  }}
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <a href="/login" className="hidden text-sm md:inline">Login</a>
                <a href="/register" className="hidden rounded-lg bg-white px-3 py-2 text-primary md:inline">Register</a>
              </>
            )}
            <Link
              to="/cart"
              aria-label={`Cart${cartCount ? `, ${cartCount} item${cartCount === 1 ? '' : 's'}` : ''}`}
              className="relative text-accent md:text-white"
            >
              <ShoppingCart size={22} />
              {cartCount > 0 && (
                <span className="absolute -right-2 -top-2 grid h-4 min-w-4 place-items-center rounded-full bg-danger px-1 text-[10px] font-semibold leading-none text-white">
                  {cartCount > 99 ? '99+' : cartCount}
                </span>
              )}
            </Link>
            <button type="button" aria-label="Menu" className="grid h-9 w-9 place-items-center text-ink md:hidden"><Menu size={22} /></button>
          </nav>
        </div>
        <form onSubmit={applySearch} className="mx-auto flex max-w-6xl px-4 pb-3 md:hidden">
          <label className="flex w-full items-center rounded-lg border border-line bg-background px-3">
            <Search size={17} className="shrink-0 text-muted" />
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search products..." className="w-full bg-transparent px-2 py-2.5 text-sm outline-none" />
          </label>
        </form>
      </header>

      <main className="mx-auto max-w-6xl px-2 pb-24 md:px-4 md:pb-12">
        <section className="mt-5 hidden overflow-hidden rounded-2xl bg-primary text-white md:grid md:grid-cols-[1.1fr_.9fr]">
          <div className="p-7 md:p-10">
            <p className="text-accent font-semibold">Nigeria&apos;s trusted agricultural marketplace</p>
            <h1 className="mt-3 max-w-xl text-3xl font-bold leading-tight md:text-5xl">Quality farm products, directly from trusted farmers.</h1>
            <p className="mt-4 max-w-lg text-white/85">Discover poultry, livestock and feed products from verified local sellers.</p>
            <a href="#products" className="mt-6 inline-flex rounded-lg bg-accent px-5 py-3 text-ink font-semibold">Explore Products →</a>
          </div>
          <div className="min-h-64 bg-cover bg-center" style={{ backgroundImage: 'url(/src/assets/hero.png)' }} />
        </section>

        <section className="mt-3 md:mt-7">
          <h2 className="hidden text-xl font-semibold md:block">Browse Categories</h2>
          <div className="flex gap-2 overflow-x-auto pb-1 md:grid md:grid-cols-4 md:overflow-visible">
            <button
              onClick={() => setParams(new URLSearchParams())}
              className={`shrink-0 rounded-full border px-3 py-2 text-xs font-medium md:rounded-xl md:px-5 md:text-left md:text-base ${params.has('category') ? 'border-line bg-surface text-ink' : 'border-primary bg-primary text-white'}`}
            >
              All
            </button>
            {categoriesQuery.data?.filter((category) => !category.parent).slice(0, 3).map((category) => (
              <button
                key={category.id}
                onClick={() => {
                  const next = new URLSearchParams(params)
                  next.set('category', category.id)
                  setParams(next)
                }}
                className={`shrink-0 rounded-full border px-3 py-2 text-xs font-medium md:rounded-xl md:p-5 md:text-left md:text-base ${params.get('category') === category.id ? 'border-primary bg-primary text-white' : 'border-line bg-surface text-ink hover:border-primary'}`}
              >
                {category.name}
              </button>
            ))}
          </div>
        </section>

        <section id="products" className="mt-2 md:mt-8">
          <div className="hidden items-center justify-between md:flex">
            <h2 className="text-xl font-semibold">Featured Products</h2>
            <button
              onClick={() => setParams(new URLSearchParams())}
              className="text-sm font-medium text-primary"
            >
              View All
            </button>
          </div>
          {listingsQuery.isLoading && <p className="mt-6 text-muted">Loading listings...</p>}
          {listingsQuery.isError && <p className="mt-6 text-danger">Could not load listings.</p>}
          {listingsQuery.data && listingsQuery.data.results.length === 0 && (
            <p className="mt-6 rounded-xl border border-line bg-surface p-8 text-center text-muted">No listings found.</p>
          )}
          <div className="mt-2 grid grid-cols-2 items-stretch gap-3 md:mt-4 md:gap-3 lg:grid-cols-4">
            {listingsQuery.data?.results.map((listing) => (
              <ListingCard key={listing.id} listing={listing} />
            ))}
          </div>
        </section>
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-line bg-surface px-1 pb-[env(safe-area-inset-bottom)] pt-2 md:hidden">
        <a href="/" className="grid place-items-center gap-0.5 text-[11px] text-primary"><Home size={20} /><span>Home</span></a>
        <a href="#products" className="grid place-items-center gap-0.5 text-[11px] text-muted"><Grid2X2 size={20} /><span>Categories</span></a>
        <Link to="/orders" className="grid place-items-center gap-0.5 text-[11px] text-muted"><PackageCheck size={20} /><span>Orders</span></Link>
        <button type="button" className="grid place-items-center gap-0.5 text-[11px] text-muted"><MessageCircle size={20} /><span>Messages</span></button>
        <Link to="/seller/dashboard" className="grid place-items-center gap-0.5 text-[11px] text-muted"><User size={20} /><span>Profile</span></Link>
      </nav>
    </div>
  )
}
