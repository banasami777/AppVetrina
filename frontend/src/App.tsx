export default function App() {
  return (
    <main className="min-h-screen bg-sand text-ink">
      <section className="mx-auto flex min-h-screen max-w-5xl flex-col justify-center px-6 py-16">
        <p className="text-sm uppercase tracking-[0.25em] text-moss">
          MVP Setup
        </p>
        <h1 className="mt-4 max-w-3xl text-4xl font-semibold tracking-tight sm:text-6xl">
          Prenota Locale
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-8 text-ink/80">
          Frontend inizializzato con React, Vite, TypeScript e Tailwind.
          Le aree utente e negoziante verranno costruite nei moduli successivi.
        </p>
        <div className="mt-10 inline-flex w-fit rounded-full bg-clay px-5 py-2 text-sm font-semibold text-white">
          Placeholder attivo su porta 5173
        </div>
      </section>
    </main>
  );
}
