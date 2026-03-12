import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { login } from "../../services/auth";
import { ApiError } from "../../services/api";
import { useAuthStore } from "../../stores/authStore";


export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const setSession = useAuthStore((state) => state.setSession);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const session = await login({ email, password });
      setSession(session);
      const destination =
        session.role === "shop"
          ? "/shop/storefront"
          : typeof location.state?.from === "string"
            ? location.state.from
            : "/user/home";
      navigate(destination, { replace: true });
    } catch (submitError) {
      setError(
        submitError instanceof ApiError ? submitError.message : "Accesso non riuscito",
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
        <h1 className="mt-3 text-3xl font-semibold text-ink">Accedi</h1>
        <p className="mt-2 text-sm leading-6 text-ink/65">
          Usa la tua email e password. Se sei un negoziante, dopo il login andrai
          direttamente alla vetrina.
        </p>

        <form className="mt-6 space-y-4" onSubmit={(event) => void handleSubmit(event)}>
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Email</span>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              placeholder="nome@esempio.it"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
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
            {submitting ? "Accesso in corso..." : "Entra"}
          </button>
        </form>

        <div className="mt-6 space-y-3 text-sm text-ink/70">
          <p>
            Nuovo cliente?{" "}
            <Link to="/register/user" className="font-semibold text-clay">
              Crea account utente
            </Link>
          </p>
          <p>
            Hai un negozio?{" "}
            <Link to="/register/shop" className="font-semibold text-clay">
              Registra la tua vetrina
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
