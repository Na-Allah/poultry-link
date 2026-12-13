import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import type { Listing } from '../catalog/catalog'

export type CartItem = {
  listing: Listing
  quantity: number
}

type CartContextValue = {
  items: CartItem[]
  addItem: (listing: Listing, quantity: number) => boolean
  updateQuantity: (listingId: string, quantity: number) => void
  removeItem: (listingId: string) => void
  clear: () => void
}

const STORAGE_KEY = 'poultry_link_cart'
const CartContext = createContext<CartContextValue | null>(null)

function readCart(): CartItem[] {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return value ? (JSON.parse(value) as CartItem[]) : []
  } catch {
    return []
  }
}

export function CartProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<CartItem[]>(readCart)

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items))
  }, [items])

  const addItem = useCallback((listing: Listing, quantity: number) => {
    if (items.length && items[0].listing.seller.id !== listing.seller.id) {
      return false
    }
    setItems((current) => {
      const existing = current.find((item) => item.listing.id === listing.id)
      if (existing) {
        return current.map((item) =>
          item.listing.id === listing.id
            ? { ...item, quantity: Math.min(listing.quantity_available, item.quantity + quantity) }
            : item,
        )
      }
      return [...current, { listing, quantity: Math.min(listing.quantity_available, quantity) }]
    })
    return true
  }, [items])

  const updateQuantity = useCallback((listingId: string, quantity: number) => {
    setItems((current) =>
      current.map((item) =>
        item.listing.id === listingId
          ? { ...item, quantity: Math.min(item.listing.quantity_available, Math.max(item.listing.min_order_qty, quantity)) }
          : item,
      ),
    )
  }, [])

  const removeItem = useCallback((listingId: string) => {
    setItems((current) => current.filter((item) => item.listing.id !== listingId))
  }, [])

  const clear = useCallback(() => setItems([]), [])
  const value = useMemo(
    () => ({ items, addItem, updateQuantity, removeItem, clear }),
    [items, addItem, updateQuantity, removeItem, clear],
  )
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const context = useContext(CartContext)
  if (!context) throw new Error('useCart must be used within CartProvider')
  return context
}
