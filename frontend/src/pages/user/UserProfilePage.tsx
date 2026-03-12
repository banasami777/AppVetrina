import { useEffect, useState } from "react";

import { ApiError } from "../../services/api";
import { getMyUserProfile, updateMyLocation, updateMyUserProfile } from "../../services/users";
import { useAuthStore } from "../../stores/authStore";
import type { UserProfile } from "../../types";


export function UserProfilePage() {
  const profile = useAuthStore((state) => state.profile);
  const setProfile = useAuthStore((state) => state.setProfile);

  const [form, setForm] = useState({
    fullName: "",
    phone: "",
    avatarUrl: "",
    latitude: "",
    longitude: "",
  });
  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingLocation, setSavingLocation] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  function syncForm(nextProfile: UserProfile) {
    setForm({
      fullName: nextProfile.full_name || "",
      phone: nextProfile.phone || "",
      avatarUrl: nextProfile.avatar_url || "",
      latitude: nextProfile.latitude != null ? String(nextProfile.latitude) : "",
      longitude: nextProfile.longitude != null ? String(nextProfile.longitude) : "",
    });
  }

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      try {
        const response = await getMyUserProfile();
        if (!active) {
          return;
        }
        setProfile(response);
        syncForm(response);
        setError(null);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento profilo");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    if (profile && "full_name" in profile) {
      syncForm(profile);
      setLoading(false);
    } else {
      void loadProfile();
    }

    return () => {
      active = false;
    };
  }, [profile, setProfile]);

  async function handleProfileSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSavingProfile(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await updateMyUserProfile({
        full_name: form.fullName.trim(),
        phone: form.phone.trim() || null,
        avatar_url: form.avatarUrl.trim() || null,
      });
      setProfile(response);
      syncForm(response);
      setSuccess("Profilo aggiornato.");
    } catch (saveError) {
      setError(saveError instanceof ApiError ? saveError.message : "Errore salvataggio profilo");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleLocationSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSavingLocation(true);
    setError(null);
    setSuccess(null);

    const latitude = Number(form.latitude.replace(",", "."));
    const longitude = Number(form.longitude.replace(",", "."));

    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
      setError("Inserisci coordinate valide.");
      setSavingLocation(false);
      return;
    }

    try {
      const response = await updateMyLocation(latitude, longitude);
      setProfile(response);
      syncForm(response);
      setSuccess("Posizione aggiornata.");
    } catch (saveError) {
      setError(saveError instanceof ApiError ? saveError.message : "Errore salvataggio posizione");
    } finally {
      setSavingLocation(false);
    }
  }

  if (loading) {
    return (
      <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        Caricamento profilo...
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <section className="rounded-[30px] bg-gradient-to-br from-[#5d5a2e] via-[#8a7c38] to-[#b08d41] p-6 text-white shadow-[0_24px_70px_rgba(138,124,56,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Profilo utente
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Dati personali e posizione</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Aggiorna i dati base del profilo e le coordinate usate per suggerimenti e distanza.
        </p>
      </section>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      {success ? (
        <div className="rounded-2xl bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
          {success}
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleProfileSubmit}
          className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]"
        >
          <h3 className="text-lg font-semibold text-ink">Anagrafica</h3>
          <div className="mt-4 space-y-4">
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Nome completo</span>
              <input
                value={form.fullName}
                onChange={(event) => setForm((current) => ({ ...current, fullName: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Telefono</span>
              <input
                value={form.phone}
                onChange={(event) => setForm((current) => ({ ...current, phone: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Avatar URL</span>
              <input
                value={form.avatarUrl}
                onChange={(event) => setForm((current) => ({ ...current, avatarUrl: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>
          </div>
          <button
            type="submit"
            disabled={savingProfile}
            className="mt-5 rounded-2xl bg-clay px-5 py-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
          >
            {savingProfile ? "Salvataggio..." : "Salva profilo"}
          </button>
        </form>

        <form
          onSubmit={handleLocationSubmit}
          className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]"
        >
          <h3 className="text-lg font-semibold text-ink">Posizione</h3>
          <div className="mt-4 space-y-4">
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Latitudine</span>
              <input
                value={form.latitude}
                onChange={(event) => setForm((current) => ({ ...current, latitude: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Longitudine</span>
              <input
                value={form.longitude}
                onChange={(event) => setForm((current) => ({ ...current, longitude: event.target.value }))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>
          </div>
          <button
            type="submit"
            disabled={savingLocation}
            className="mt-5 rounded-2xl bg-[#315f68] px-5 py-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
          >
            {savingLocation ? "Salvataggio..." : "Salva posizione"}
          </button>
        </form>
      </div>
    </div>
  );
}
