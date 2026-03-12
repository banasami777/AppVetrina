import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { registerShop } from "../../services/auth";
import { ApiError } from "../../services/api";
import { getTags } from "../../services/tags";
import { useAuthStore } from "../../stores/authStore";
import type { Tag } from "../../types";


export function RegisterShopPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((state) => state.setSession);

  const [tags, setTags] = useState<Tag[]>([]);
  const [selectedTagIds, setSelectedTagIds] = useState<string[]>([]);
  const [loadingTags, setLoadingTags] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    shop_name: "",
    email: "",
    password: "",
    address: "",
    city: "Bracciano",
    zip_code: "",
    phone: "",
  });

  useEffect(() => {
    let active = true;

    async function loadTags() {
      try {
        const response = await getTags();
        if (!active) {
          return;
        }
        setTags(response);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Errore caricamento categorie");
      } finally {
        if (active) {
          setLoadingTags(false);
        }
      }
    }

    void loadTags();
    return () => {
      active = false;
    };
  }, []);

  function toggleTag(tagId: string) {
    setSelectedTagIds((current) =>
      current.includes(tagId)
        ? current.filter((value) => value !== tagId)
        : [...current, tagId],
    );
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const session = await registerShop({
        ...form,
        tag_ids: selectedTagIds,
      });
      setSession(session);
      navigate("/shop/storefront", { replace: true });
    } catch (submitError) {
      setError(
        submitError instanceof ApiError ? submitError.message : "Registrazione negozio non riuscita",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-2xl items-center px-4 py-10">
      <div className="w-full rounded-[32px] border border-white/70 bg-white/85 p-6 shadow-[0_24px_80px_rgba(24,33,39,0.10)] backdrop-blur">
        <p className="text-xs font-semibold uppercase tracking-[0.24em] text-clay">
          Prenota Locale
        </p>
        <h1 className="mt-3 text-3xl font-semibold text-ink">Registra il tuo negozio</h1>
        <p className="mt-2 text-sm leading-6 text-ink/65">
          Form pensato per essere compilato velocemente da smartphone. Inserisci i dati
          essenziali e scegli le categorie principali della tua vetrina.
        </p>

        <form className="mt-6 space-y-4" onSubmit={(event) => void handleSubmit(event)}>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="block md:col-span-2">
              <span className="mb-2 block text-sm font-semibold text-ink">Nome negozio</span>
              <input
                value={form.shop_name}
                onChange={(event) => setForm((current) => ({ ...current, shop_name: event.target.value }))}
                required
                minLength={2}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
                placeholder="Cartoleria Bracciano Centro"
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
              />
            </label>

            <label className="block md:col-span-2">
              <span className="mb-2 block text-sm font-semibold text-ink">Indirizzo</span>
              <input
                value={form.address}
                onChange={(event) => setForm((current) => ({ ...current, address: event.target.value }))}
                required
                minLength={5}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
                placeholder="Via Roma 10"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Citta'</span>
              <input
                value={form.city}
                onChange={(event) => setForm((current) => ({ ...current, city: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">CAP</span>
              <input
                value={form.zip_code}
                onChange={(event) => setForm((current) => ({ ...current, zip_code: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>

            <label className="block md:col-span-2">
              <span className="mb-2 block text-sm font-semibold text-ink">Telefono</span>
              <input
                value={form.phone}
                onChange={(event) => setForm((current) => ({ ...current, phone: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
                placeholder="+39 ..."
              />
            </label>
          </div>

          <div>
            <p className="mb-2 text-sm font-semibold text-ink">Categorie del negozio</p>
            <p className="mb-3 text-sm text-ink/60">
              Scegli una o piu' categorie. Questo aiuta gli utenti a trovarti meglio.
            </p>
            {loadingTags ? (
              <div className="rounded-2xl bg-sand px-4 py-4 text-sm text-ink/60">
                Caricamento categorie...
              </div>
            ) : (
              <div className="flex flex-wrap gap-2">
                {tags.map((tag) => {
                  const selected = selectedTagIds.includes(tag.id);
                  return (
                    <button
                      key={tag.id}
                      type="button"
                      onClick={() => toggleTag(tag.id)}
                      className={`rounded-full px-4 py-3 text-sm font-semibold transition ${
                        selected
                          ? "bg-clay text-white"
                          : "border border-ink/10 bg-sand text-ink"
                      }`}
                    >
                      {tag.name_it}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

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
            {submitting ? "Registrazione in corso..." : "Apri la tua vetrina"}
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
