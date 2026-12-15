import { ArrowRight, ChartNoAxesCombined, ShieldCheck, ShoppingCart } from 'lucide-react'
import { Link } from 'react-router-dom'

const features = [
  {
    icon: ShoppingCart,
    title: 'Buy & Sell Easily',
    description: 'Find buyers or sellers near you.',
  },
  {
    icon: ShieldCheck,
    title: 'Trade with Trust',
    description: 'Your money is held securely until you confirm delivery.',
  },
  {
    icon: ChartNoAxesCombined,
    title: 'Grow Your Business',
    description: 'Reach more customers and expand your poultry business.',
  },
]

function BrandMark() {
  return (
    <div className="flex items-center">
      <svg viewBox="0 0 64 64" className="h-12 w-12 shrink-0" aria-label="Poultry Link">
        <circle cx="32" cy="32" r="27" fill="none" stroke="#DDAA54" strokeWidth="5" />
        <path d="M8 35c3 13 11 19 23 22C27 45 22 37 8 35Z" fill="#245C3A" />
        <path d="M56 36c-14 1-23 8-27 20 13-2 23-8 27-20Z" fill="#287C80" />
        <path d="M19 44c5-15 15-23 28-23-2 12-11 21-28 23Z" fill="#245C3A" />
        <path d="M23 29c1-10 7-16 16-18-1 10-6 16-16 18Z" fill="#287C80" />
        <circle cx="36" cy="31" r="3" fill="#26372C" />
      </svg>
      <span className="ml-1 text-[29px] font-black leading-[0.82] tracking-tight text-primary">
        Poultry
        <br />
        Link
      </span>
    </div>
  )
}

export function OnboardingPage() {
  return (
    <main className="min-h-svh bg-surface text-ink">
      <div className="mx-auto flex min-h-svh max-w-[480px] flex-col overflow-hidden bg-surface">
        <section className="relative">
          <header className="flex h-[88px] items-center justify-between px-5">
            <BrandMark />
            <div className="mb-2 flex h-8 items-center border-l-2 border-accent pl-3 text-[14px] italic text-ink">
              <span>Buy. Sell. Grow.</span>
            </div>
          </header>

          <div className="relative h-[220px] overflow-hidden">
            <img
              src="/onboarding-hero.png"
              alt="A poultry farmer using a phone beside his birds"
              className="h-full w-full object-cover"
            />
            <div className="absolute inset-x-0 bottom-[-1px] h-14 rounded-[50%_50%_0_0/100%_100%_0_0] bg-surface" />
          </div>
        </section>

        <section className="-mt-1 flex-1 px-7 pb-5">
          <h1 className="max-w-[420px] text-[40px] font-black leading-[0.92] tracking-tight text-primary">
            Your Poultry
            <br />
            Marketplace
          </h1>
          <p className="mt-3 max-w-[420px] text-[18px] leading-[1.25] text-ink">
            Buy quality poultry, sell with confidence,
            <br className="hidden min-[390px]:block" /> and grow your business.
          </p>

          <div className="mt-4 space-y-2.5">
            {features.map((feature) => {
              const Icon = feature.icon
              return (
                <div key={feature.title} className="flex items-center gap-5">
                  <div className="grid h-[68px] w-[68px] shrink-0 place-items-center rounded-[16px] border border-line bg-surface shadow-sm">
                    <Icon
                      size={32}
                      strokeWidth={2.2}
                      className={feature.title === 'Trade with Trust' ? 'text-trust' : 'text-primary'}
                    />
                  </div>
                  <div>
                    <h2 className="text-[17px] font-bold leading-tight text-ink">{feature.title}</h2>
                    <p className="mt-1 max-w-[270px] text-[15px] leading-[1.12] text-ink">
                      {feature.description}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="mt-3 flex items-center justify-center gap-2.5" aria-label="Slide 2 of 4">
            <span className="h-2 w-4 rounded-full bg-primary" />
            <span className="h-2 w-5 rounded-full bg-line" />
            <span className="h-2 w-2 rounded-full bg-line" />
            <span className="h-2 w-2 rounded-full bg-line" />
          </div>
        </section>

        <section className="px-6 pb-5">
          <Link
            to="/register"
            className="flex h-[52px] w-full items-center justify-center gap-3 rounded-full bg-primary text-[19px] font-bold text-white hover:bg-primary-dark"
          >
            Get Started
            <ArrowRight size={25} strokeWidth={2.5} />
          </Link>
          <Link
            to="/login"
            className="mt-2 flex h-[52px] w-full items-center justify-center rounded-full border-2 border-primary bg-surface text-[18px] font-bold text-primary"
          >
            Skip for Now
          </Link>
        </section>
      </div>
    </main>
  )
}
