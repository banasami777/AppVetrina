import { Suspense, lazy, useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import type { MapMarker } from "../../components/Map";
import { CountdownTimer } from "../../components/CountdownTimer";
import { OrderTimeline } from "../../components/OrderTimeline";
import { ReviewForm } from "../../components/ReviewForm";
import { StatusBadge } from "../../components/StatusBadge";
import { usePolling } from "../../hooks/usePolling";
import { ApiError } from "../../services/api";
import { cancelOrder, getOrderDetail, submitOrderReview } from "../../services/orders";
import { getPublicShop } from "../../services/shops";
import { useAuthStore } from "../../stores/authStore";
import type { RequestDetail, ShopProfile } from "../../types";


const LazyMap = lazy(async () => {
  const module = await import("../../components/Map");
  return { default: module.Map };
});

function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
}

export function OrderDetailPage() {
  const navigate = useNavigate();
  const { requestId } = useParams<{ requestId: string }>();
  const profile = useAuthStore((state) => state.profile);
  const [request, setRequest] = useState<RequestDetail | null>(null);
  const [shop, setShop] = useState<ShopProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const isActiveOrder = useMemo(
    () => request?.status === "pending" || request?.status === "confirmed",
    [request?.status],
  );

  const mapsUrl = useMemo(() => {
    if (!request) {
      return "#";
    }

    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
      [request.shop.address, request.shop.city].filter(Boolean).join(", "),
    )}`;
  }, [request]);

  const mapMarkers = useMemo<MapMarker[]>(() => {
    const markers: MapMarker[] = [];

    if (shop?.latitude && shop?.longitude) {
      markers.push({
        id: shop.id,
        lat: shop.latitude,
        lng: shop.longitude,
        title: shop.shop_name,
        kind: "shop",
        content: {
          subtitle: [shop.address, shop.city].filter(Boolean).join(", "),
          href: mapsUrl,
          actionLabel: "Apri su Google Maps",
        },
      });
    }

    if (profile && "latitude" in profile && profile.latitude && profile.longitude) {
      markers.push({
        id: "user-location",
        lat: profile.latitude,
        lng: profile.longitude,
        title: "La tua posizione",
        kind: "user",
      });
    }

    return markers;
  }, [mapsUrl, profile, shop]);

  const loadRequest = useCallback(async () => {
    if (!requestId) {
      setError("Ordine non trovato.");
      setLoading(false);
      return;
    }

    try {
      const response = await getOrderDetail(requestId);
      setRequest(response);
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento ordine");
    } finally {
      setLoading(false);
    }
  }, [requestId]);

  useEffect(() => {
    void loadRequest();
  }, [loadRequest]);

  useEffect(() => {
    if (!request || request.status !== "confirmed") {
      setShop(null);
      return;
    }

    let active = true;

    async function loadShop() {
      try {
        const response = await getPublicShop(request.shop.id);
        if (active) {
          setShop(response);
        }
      } catch {
        if (active) {
          setShop(null);
        }
      }
    }

    void loadShop();
    return () => {
      active = false;
    };
  }, [request]);

  usePolling(loadRequest, 30000, Boolean(requestId) && isActiveOrder);

  async function handleCancel() {
    if (!request || request.status !== "pending") {
      return;
    }

    setActionLoading(true);
    try {
      await cancelOrder(request.id);
      await loadRequest();
    } catch (cancelError) {
      setError(cancelError instanceof ApiError ? cancelError.message : "Annullamento fallito");
    } finally {
      setActionLoading(false);
    }
  }

  async function handleReviewSubmit(payload: { rating: number; comment?: string }) {
    if (!request) {
      return;
    }

    setActionLoading(true);
    try {
      await submitOrderReview(request.id, payload);
      await loadRequest();
    } catch (submitError) {
      throw submitError instanceof ApiError
        ? submitError
        : new Error("Impossibile inviare la recensione");
    } finally {
      setActionLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        Caricamento ordine...
      </div>
    );
  }

  if (error || !request) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error || "Ordine non trovato"}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate("/user/dashboard")}
        className="text-sm font-semibold text-clay"
      >
        &larr; Vai ai miei ordini
      </button>

      <section className="rounded-[30px] bg-gradient-to-br from-[#2f7a4a] via-[#3a8d58] to-[#5b9d68] p-6 text-white shadow-[0_24px_70px_rgba(58,141,88,0.22)]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
              Dettaglio ordine
            </p>
            <h2 className="mt-3 text-3xl font-semibold">{request.product.name}</h2>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
              Stato aggiornato in tempo reale per tutta la fase attiva della prenotazione.
            </p>
          </div>
          <StatusBadge status={request.status} />
        </div>
      </section>

      <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-clay">Prodotto</p>
            <h3 className="mt-2 text-2xl font-semibold text-ink">{request.product.name}</h3>
            <p className="mt-2 text-sm text-ink/65">{request.shop.shop_name}</p>
            <p className="mt-2 text-lg font-semibold text-clay">
              {formatPrice(request.product.price_cents)}
            </p>
            <div className="mt-4 space-y-2 text-sm text-ink/70">
              <p>Quantita': {request.quantity}</p>
              {request.variant ? <p>Variante: {request.variant.label}</p> : null}
              {request.notes ? <p>Note: {request.notes}</p> : null}
              {request.decline_reason ? <p>Motivo rifiuto: {request.decline_reason}</p> : null}
              {request.alternative_text ? <p>Alternativa: {request.alternative_text}</p> : null}
            </div>
          </div>
          <div className="space-y-4 rounded-[24px] bg-sand p-4">
            <div>
              <p className="text-sm font-semibold text-ink">Stato attuale</p>
              <p className="mt-2 text-sm text-ink/65">
                Creato il {new Date(request.created_at).toLocaleString("it-IT")}
              </p>
              <p className="mt-1 text-sm text-ink/65">
                Risposta attesa entro {new Date(request.response_deadline).toLocaleString("it-IT")}
              </p>
              {request.transaction ? (
                <p className="mt-1 text-sm text-ink/65">
                  Deposito: {formatPrice(request.transaction.amount_cents)}
                </p>
              ) : null}
            </div>

            {request.status === "pending" ? (
              <CountdownTimer targetDate={request.response_deadline} label="Tempo residuo" />
            ) : null}

            {request.status === "confirmed" ? (
              <div className="rounded-[22px] bg-white px-4 py-4">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#2f7a4a]">
                  Codice ritiro
                </p>
                <p className="mt-2 text-4xl font-semibold tracking-[0.28em] text-[#1f5c37]">
                  {request.pickup_code}
                </p>
                {request.pickup_deadline ? (
                  <div className="mt-3">
                    <CountdownTimer targetDate={request.pickup_deadline} label="Ritira entro" />
                  </div>
                ) : null}
              </div>
            ) : null}

            <div className="flex flex-wrap gap-3">
              <a
                href={mapsUrl}
                target="_blank"
                rel="noreferrer"
                className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink"
              >
                Come arrivarci
              </a>
              {request.status === "pending" ? (
                <button
                  type="button"
                  onClick={() => void handleCancel()}
                  disabled={actionLoading}
                  className="rounded-2xl bg-rose-600 px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {actionLoading ? "Annullamento..." : "Annulla richiesta"}
                </button>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <section className="rounded-[24px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          <p className="text-sm font-semibold text-ink">Negozio</p>
          <h3 className="mt-2 text-xl font-semibold text-ink">{request.shop.shop_name}</h3>
          <p className="mt-2 text-sm text-ink/65">
            {[request.shop.address, request.shop.city].filter(Boolean).join(", ")}
          </p>
          {request.shop.phone ? (
            <p className="mt-1 text-sm text-ink/65">Telefono: {request.shop.phone}</p>
          ) : null}
          {request.status === "confirmed" && mapMarkers.length > 0 ? (
            <div className="mt-4">
              <Suspense
                fallback={<div className="h-[250px] animate-pulse rounded-[24px] border border-ink/10 bg-sand" />}
              >
                <LazyMap
                  markers={mapMarkers}
                  heightClassName="h-[250px] md:h-[320px]"
                  activeMarkerId={request.shop.id}
                  center={
                    shop?.latitude && shop.longitude
                      ? { lat: shop.latitude, lng: shop.longitude }
                      : undefined
                  }
                  zoom={15}
                />
              </Suspense>
            </div>
          ) : null}
        </section>

        <OrderTimeline order={request} />
      </div>

      {request.status === "picked_up" && !request.has_review ? (
        <ReviewForm loading={actionLoading} onSubmit={handleReviewSubmit} />
      ) : null}
    </div>
  );
}
