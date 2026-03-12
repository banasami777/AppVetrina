import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { registerUser } from "../../services/auth";
import { ApiError } from "../../services/api";
import { useAuthStore } from "../../stores/authStore";


export function RegisterUserPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((state) => state.setSession);

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const session = await registerUser(form);
      setSession(session);
      navigate("/user/home", { replace: true });
    } catch (submitError) {
      setError(
        submitError instanceof ApiError ? submitError.message : "Registrazione non riuscita",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-md items-center px-4 py-10">
      <div className="w-full rounded-[32px] border border-white/70 bg-white/85 p-6 shadow-[0_24px_80px_rgba(24,33,39,0.10)] backdrop-blur">
        <p className="text-xs font-semibold uppercase tracking-[0.24em] text-clay">
          Prenota Locale
        </p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Crea account utente</h1>
        <p className="mt-2 text-sm leading-6 text-ink/65">
          Registrazione semplice, pensata per chi vuole cercare e prenotare prodotti
          locali dal telefono.
        </p>

        <form className="mt-6 space-y-4" onSubmit={(event) => void handleSubmit(event)}>
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Nome e cognome</span>
            <input
              value={form.full_name}
              onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))}
              required
              minLength={2}
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              placeholder="Mario Rossi"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Email</span>
            <input
              type="email"
              value={form.email}
              onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
              required
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              placeholder="nome@esempio.it"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Password</span>
            <input
              type="password"
              value={form.password}
              onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
              required
              minLength={8}
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              placeholder="Almeno 8 caratteri"
            />
          </label>

          {error ? (
            <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
              {error}
            </div>
          ) : null}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-2xl bg-clay px-5 py-4 text-base font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? "Creazione account..." : "Crea account"}
          </button>
        </form>

        <p className="mt-6 text-sm text-ink/70">
          Hai gia' un account?{" "}
          <Link to="/login" className="font-semibold text-clay">
            Accedi
          </Link>
        </p>
      </div>
    </div>
  );
}
