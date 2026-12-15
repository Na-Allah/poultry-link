import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './features/auth/AuthContext'
import { LoginPage } from './features/auth/LoginPage'
import { RegisterPage } from './features/auth/RegisterPage'
import { VerifyOtpPage } from './features/auth/VerifyOtpPage'
import { ForgotPasswordPage } from './features/auth/ForgotPasswordPage'
import { ResetPasswordPage } from './features/auth/ResetPasswordPage'
import { ProtectedRoute } from './routes/ProtectedRoute'
import { BrowsePage } from './features/catalog/BrowsePage'
import { ListingDetailPage } from './features/catalog/ListingDetailPage'
import { SellerProfilePage } from './features/seller/SellerProfilePage'
import { SellerDashboardPage } from './features/seller/SellerDashboardPage'
import { CartProvider } from './features/orders/CartContext'
import { CartPage } from './features/orders/CartPage'
import { CheckoutPage } from './features/orders/CheckoutPage'
import { OrdersPage } from './features/orders/OrdersPage'
import { OrderDetailPage } from './features/orders/OrderDetailPage'
import { PaymentReturnPage } from './features/payments/PaymentReturnPage'
import { ProfileEditPage } from './features/auth/ProfileEditPage'
import { OnboardingPage } from './features/onboarding/OnboardingPage'
import { useAuth } from './features/auth/AuthContext'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}

function AppRoutes() {
  const { user, loading } = useAuth()

  return (
    <CartProvider>
      <Routes>
        <Route element={<ProtectedRoute />}>
          <Route path="/profile" element={<ProfileEditPage />} />
          <Route path="/seller/dashboard" element={<SellerDashboardPage />} />
          <Route path="/checkout" element={<CheckoutPage />} />
          <Route path="/orders" element={<OrdersPage role="buyer" />} />
          <Route path="/seller/orders" element={<OrdersPage role="seller" />} />
          <Route path="/orders/:id" element={<OrderDetailPage />} />
          <Route path="/payments/return" element={<PaymentReturnPage />} />
        </Route>
        <Route
          path="/"
          element={
            loading ? (
              <div className="grid min-h-svh place-items-center text-muted">Loading...</div>
            ) : user ? (
              <BrowsePage />
            ) : (
              <OnboardingPage />
            )
          }
        />
        <Route path="/listings/:id" element={<ListingDetailPage />} />
        <Route path="/sellers/:id" element={<SellerProfilePage />} />
        <Route path="/cart" element={<CartPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify" element={<VerifyOtpPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </CartProvider>
  )
}


export default App
