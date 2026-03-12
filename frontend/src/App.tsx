import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "./components/ProtectedRoute";
import { LoginPage } from "./pages/auth/LoginPage";
import { RegisterShopPage } from "./pages/auth/RegisterShopPage";
import { RegisterUserPage } from "./pages/auth/RegisterUserPage";
import { ShopLayout } from "./pages/shop/ShopLayout";
import { ShopRequestDetailPage } from "./pages/shop/ShopRequestDetailPage";
import { ShopRequestsPage } from "./pages/shop/ShopRequestsPage";
import {
  StorefrontCreatePage,
  StorefrontEditPage,
  StorefrontListPage,
} from "./pages/shop/StorefrontRoutes";
import { HomePage } from "./pages/user/HomePage";
import { DashboardPage } from "./pages/user/DashboardPage";
import { NewRequestPage } from "./pages/user/NewRequestPage";
import { OrderDetailPage } from "./pages/user/OrderDetailPage";
import { ProductDetailPage } from "./pages/user/ProductDetailPage";
import { SearchPage } from "./pages/user/SearchPage";
import { ShopStorefrontPage } from "./pages/user/ShopStorefrontPage";
import { UserLayout } from "./pages/user/UserLayout";
import { UserProfilePage } from "./pages/user/UserProfilePage";
import { useAuthStore } from "./stores/authStore";

const ShopStatsPage = lazy(async () => {
  const module = await import("./pages/shop/ShopStatsPage");
  return { default: module.ShopStatsPage };
});

function PageFallback() {
  return (
    <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      Caricamento pagina...
    </section>
  );
}

function RootRedirect() {
  const role = useAuthStore((state) => state.role);
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  if (!isAuthenticated || !role) {
    return <Navigate to="/login" replace />;
  }

  return <Navigate to={role === "shop" ? "/shop/storefront" : "/user/home"} replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<RootRedirect />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register/user" element={<RegisterUserPage />} />
        <Route path="/register/shop" element={<RegisterShopPage />} />

        <Route element={<ProtectedRoute role="user" />}>
          <Route path="/user" element={<UserLayout />}>
            <Route index element={<Navigate to="/user/home" replace />} />
            <Route path="home" element={<HomePage />} />
            <Route path="orders" element={<Navigate to="/user/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="dashboard/:requestId" element={<OrderDetailPage />} />
            <Route path="profile" element={<UserProfilePage />} />
            <Route path="search" element={<SearchPage />} />
            <Route path="product/:productId" element={<ProductDetailPage />} />
            <Route path="shop/:shopId" element={<ShopStorefrontPage />} />
            <Route path="request/new" element={<NewRequestPage />} />
          </Route>
        </Route>

        <Route element={<ProtectedRoute role="shop" />}>
          <Route path="/shop" element={<ShopLayout />}>
            <Route index element={<Navigate to="/shop/storefront" replace />} />
            <Route path="storefront" element={<StorefrontListPage />} />
            <Route path="storefront/new" element={<StorefrontCreatePage />} />
            <Route path="storefront/:productId/edit" element={<StorefrontEditPage />} />
            <Route path="requests" element={<ShopRequestsPage />} />
            <Route path="requests/:requestId" element={<ShopRequestDetailPage />} />
            <Route
              path="stats"
              element={(
                <Suspense fallback={<PageFallback />}>
                  <ShopStatsPage />
                </Suspense>
              )}
            />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
