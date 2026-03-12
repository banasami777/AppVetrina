import { Outlet } from "react-router-dom";

import { Header } from "../../components/Header";


export function ShopLayout() {
  return (
    <main className="min-h-screen bg-app-gradient text-ink">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <Header
          role="shop"
          title="Area negoziante"
          subtitle="Gestisci vetrina, richieste e numeri chiave del negozio. Le sezioni non ancora sviluppate sono gia' predisposte nel menu."
          links={[
            { label: "Vetrina", to: "/shop/storefront" },
            { label: "Richieste", to: "/shop/requests" },
            { label: "Statistiche", to: "/shop/stats" },
          ]}
        />
        <Outlet />
      </div>
    </main>
  );
}
