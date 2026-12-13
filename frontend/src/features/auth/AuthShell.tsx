import type { ReactNode } from 'react'
import { Leaf, ShieldCheck, Truck, Handshake } from 'lucide-react'

export function AuthShell({
  title,
  children,
  reset = false,
}: {
  title: string
  children: ReactNode
  reset?: boolean
}) {
  return (
    <main className="min-h-screen bg-surface sm:bg-background sm:p-6">
      <div className="mx-auto grid min-h-screen bg-surface lg:min-h-[calc(100vh-3rem)] lg:max-w-6xl lg:overflow-hidden lg:rounded-2xl lg:border lg:border-line lg:shadow-sm lg:grid-cols-[0.92fr_1.08fr]">
        <aside className="relative hidden min-h-[620px] overflow-hidden bg-primary p-10 text-white lg:block">
          <div
            className="absolute inset-0 opacity-70"
            style={{
              backgroundImage:
                "linear-gradient(180deg, rgba(36,92,58,.72), rgba(36,92,58,.18)), url('https://images.unsplash.com/photo-1548550023-2bdb3c5beed7?auto=format&fit=crop&w=1200&q=85')",
              backgroundSize: 'cover',
              backgroundPosition: 'center',
            }}
          />
          <div className="relative z-10 flex h-full flex-col">
            <a href="/" className="flex items-center gap-2 text-2xl font-bold">
              <span className="grid size-10 place-items-center rounded-full bg-white/15">
                <Leaf className="size-6" />
              </span>
              <span>FarmLink</span>
            </a>
            <div className="mt-auto max-w-sm pb-4">
              <h2 className="text-4xl font-semibold leading-tight">
                {reset ? (
                  <>Reset Your <span className="text-accent">Password</span></>
                ) : (
                  <>Your Trusted <span className="text-accent">Agricultural</span> Marketplace</>
                )}
              </h2>
              <p className="mt-4 text-sm leading-6 text-white/90">
                Connect with reliable farmers and suppliers for quality, live poultry and more.
              </p>
              <ul className="mt-6 space-y-3 text-sm">
                <li className="flex items-center gap-2"><ShieldCheck className="size-5 text-accent" /> Quality Products</li>
                <li className="flex items-center gap-2"><Handshake className="size-5 text-accent" /> Trusted Sellers</li>
                <li className="flex items-center gap-2"><Truck className="size-5 text-accent" /> Secure Transactions</li>
              </ul>
            </div>
          </div>
        </aside>

        <section className="flex items-center justify-center px-5 py-10 sm:px-12">
          <div className="w-full max-w-md">
            <div className="mb-8 lg:hidden">
              <a href="/" className="flex items-center gap-2 text-xl font-bold text-primary">
                <Leaf className="size-7" /> FarmLink
              </a>
            </div>
            <h1 className="text-3xl font-semibold text-ink">{title}</h1>
            <div className="mt-6">{children}</div>
          </div>
        </section>
      </div>
    </main>
  )
}
