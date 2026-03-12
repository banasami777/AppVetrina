import { Outlet } from "react-router-dom";

import { Header } from "../../components/Header";


export function UserLayout() {
  return (
    <main className="min-h-screen bg-app-gradient text-ink">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <Header
          role="user"
          title="Area cliente"
          subtitle="Qui trovi home personalizzata, ordini attivi, cronologia e profilo personale."
          links={[
            { label: "Home", to: "/user/home" },
            { label: "Ordini", to: "/user/dashboard" },
            { label: "Profilo", to: "/user/profile" },
          ]}
        />
        <Outlet />
      </div>
    </main>
  );
}
