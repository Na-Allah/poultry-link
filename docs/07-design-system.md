# 07 — Design system ("Harvest & Trust")

Minimal agricultural-commerce look: calm greens, warm gold highlights, teal for anything about trust and payments. Clean, lots of white space, no decoration for its own sake.

## Palette (given)
| Token | Hex | Name | Use |
|---|---|---|---|
| `primary` | `#245C3A` | Forest Green | Brand, navbar, primary buttons, links |
| `background` | `#F5F7F1` | Soft Organic | Page background, section bands |
| `accent` | `#DDAA54` | Harvest Gold | Highlights, promo badges, ratings stars, product accents |
| `ink` | `#26372C` | Deep Charcoal | Headings, body text, icons |
| `trust` | `#287C80` | Trust Teal | Payment status, verified badges, info messages |
| `surface` | `#FFFFFF` | Pure White | Cards, forms, modals, inputs |

## Supporting tokens (added — not in the original palette)
Needed for states the palette doesn't cover. Tune later if you want.
| Token | Hex | Use |
|---|---|---|
| `primary-dark` | `#1B4A2E` | Button hover/pressed |
| `primary-soft` | `#E4EFE8` | Selected/tinted green backgrounds, success badge bg |
| `trust-soft` | `#E3F1F1` | Info/payment badge background |
| `trust-ink` | `#1F6366` | Text on `trust-soft` |
| `accent-soft` | `#FBF1DC` | Warning/pending badge background |
| `accent-ink` | `#7A5208` | Text on `accent-soft` |
| `danger` | `#B42318` | Errors, destructive actions, refund/failed |
| `danger-soft` | `#FDECEA` | Error backgrounds |
| `line` | `#DCE3D6` | Borders, dividers |
| `muted` | `#5B6B60` | Secondary text (≥4.5:1 on `background`/`surface`) |

## Tailwind setup (Tailwind v4, Vite)
In `frontend/src/index.css`:
```css
@import "tailwindcss";

@theme {
  --color-primary: #245C3A;
  --color-primary-dark: #1B4A2E;
  --color-primary-soft: #E4EFE8;
  --color-background: #F5F7F1;
  --color-surface: #FFFFFF;
  --color-ink: #26372C;
  --color-muted: #5B6B60;
  --color-line: #DCE3D6;
  --color-accent: #DDAA54;
  --color-accent-soft: #FBF1DC;
  --color-accent-ink: #7A5208;
  --color-trust: #287C80;
  --color-trust-soft: #E3F1F1;
  --color-trust-ink: #1F6366;
  --color-danger: #B42318;
  --color-danger-soft: #FDECEA;
}

body { @apply bg-background text-ink; }
```
Use as `bg-primary`, `text-ink`, `border-line`, `bg-trust-soft`, etc. **Never write raw hex or default Tailwind colours (`green-600`, `gray-500`) in components.**
(If the project ends up on Tailwind v3, put the same names under `theme.extend.colors` in `tailwind.config.js`.)

## Contrast rules (checked, WCAG)
| Pair | Ratio | Rule |
|---|---|---|
| White on `primary` | 7.9 | OK for buttons/navbar |
| `ink` on `background` / `surface` | 11.7 / 12.6 | OK for all body text |
| `primary` on `background` / `surface` | 7.3 / 7.9 | OK for links |
| White on `trust` | 4.9 | OK for buttons/badges |
| `ink` on `accent` | 6.0 | **Use dark `ink` text on gold** |
| White on `accent` | 2.1 | **Never. Fails contrast.** |
| `accent` on white/background | 2.1 | **Never use gold as text or thin icons on light backgrounds.** Fill/shape only |
| `danger` on white | 6.6 | OK |

## Components
- **Primary button:** `bg-primary text-white hover:bg-primary-dark rounded-lg px-4 py-2 font-medium`
- **Secondary button:** `border border-primary text-primary bg-surface hover:bg-primary-soft`
- **Gold button (rare, promos only):** `bg-accent text-ink hover:brightness-95`
- **Destructive:** `bg-danger text-white`
- **Card:** `bg-surface border border-line rounded-xl shadow-sm` on `bg-background` page
- **Input:** `bg-surface border border-line rounded-lg focus:ring-2 focus:ring-primary/40 focus:border-primary`; error → `border-danger` + `text-danger` message
- **Navbar:** `bg-primary text-white`; active link underlined in `accent`
- **Focus ring:** always visible, `ring-primary/40` (or `ring-white/60` on primary backgrounds)

## Status badges
Pill: `rounded-full px-2.5 py-0.5 text-xs font-medium`.
| Status | Classes |
|---|---|
| PENDING_PAYMENT | `bg-accent-soft text-accent-ink` |
| PAID (funds held) | `bg-trust-soft text-trust-ink` |
| SHIPPED | `bg-trust-soft text-trust-ink` |
| COMPLETED | `bg-primary-soft text-primary` |
| DISPUTED | `bg-accent-soft text-accent-ink` + warning icon |
| CANCELLED | `bg-background text-muted border border-line` |
| REFUNDED | `bg-danger-soft text-danger` |
| Seller verified | `bg-trust-soft text-trust-ink` with check icon |
| Seller pending | `bg-accent-soft text-accent-ink` |

Payment-protection messaging ("Your money is held securely until you confirm delivery") uses a `bg-trust-soft text-trust-ink` info banner with a shield icon.

## Typography & layout (keep simple)
- Font: **Inter** (or system UI stack). Headings semibold, `text-ink`; body `text-base`; secondary `text-muted`.
- Container `max-w-6xl mx-auto px-4`; mobile-first (many users are on phones); product grid 1 / 2 / 3–4 columns.
- Radius: `rounded-lg` controls, `rounded-xl` cards. One shadow level (`shadow-sm`).
- Icons: `lucide-react`, `text-ink` or `text-primary`.
- Product images: 4:3 crop, `object-cover`, neutral `bg-background` placeholder.

## Agent rules
1. Only tokens above; no new colours without updating this file.
2. Reusable pieces (`Button`, `Input`, `Card`, `Badge`, `Banner`) live in `src/components/` and carry these styles; features compose them, not re-style.
3. `OrderStatusBadge` is the single place mapping status → classes.
