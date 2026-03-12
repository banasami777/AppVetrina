import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { StatusBadge } from "../../components/StatusBadge";
import { CountdownTimer } from "../../components/shop/CountdownTimer";
import { PickupCodeInput } from "../../components/shop/PickupCodeInput";
import { RequestActionButtons } from "../../components/shop/RequestActionButtons";
import { usePolling } from "../../hooks/usePolling";
import { ApiError } from "../../services/api";
import {
  confirmShopRequest,
  declineShopRequest,
  getShopRequestDetail,
  pickupShopRequest,
} from "../../services/shopRequests";
import type { RequestDetail } from "../../types";


function formatDate(value?: string | null) {
  return value ? new Date(value).toLocaleString("it-IT") : "Non disponibile";
}

export function ShopRequestDetailPage() {
  const navigate = useNavigate();
  const { requestId } = useParams<{ requestId: string }>();
  const [request, setRequest] = useState<RequestDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [pickupCode, setPickupCode] = useState("");

  const isPending = request?.status === "pending";

  const loadRequest = useCallback(async () => {
    if (!requestId) {
      setError("Richiesta non trovata.");
      setLoading(false);
      return;
    }

    try {
      const response = await getShopRequestDetail(requestId);
      setRequest(response);
      setPickupCode(response.status === "confirmed" ? response.pickup_code : "");
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento richiesta");
    } finally {
      setLoading(false);
    }
  }, [requestId]);

  useEffect(() => {
    void loadRequest();
  }, [loadRequest]);

  usePolling(loadRequest, 30000, Boolean(requestId) && Boolean(isPending));

  async function handleConfirm() {
    if (!requestId) {
      return;
    }
    setActionLoading(true);
    try {
      await confirmShopRequest(requestId);
      await loadRequest();
    } catch (actionError) {
      throw actionError instanceof ApiError ? actionError : new Error("Conferma fallita");
    } finally {
      setActionLoading(false);
    }
  }

  async function handleDecline(payload: { reason?: string; alternative_text?: string }) {
    if (!requestId) {
      return;
    }
    setActionLoading(true);
    try {
      await declineShopRequest(requestId, payload);
      await loadRequest();
    } catch (actionError) {
      throw actionError instanceof ApiError ? actionError : new Error("Rifiuto fallito");
    } finally {
      setActionLoading(false);
    }
  }

  async function handlePickup() {
    if (!requestId) {
      return;
    }
    setActionLoading(true);
    setError(null);
    try {
      await pickupShopRequest(requestId, pickupCode);
      await loadRequest();
    } catch (actionError) {
      setError(actionError instanceof ApiError ? actionError.message : "Conferma ritiro fallita");
    } finally {
      setActionLoading(false);
    }
  }

  const mapsUrl = useMemo(() => {
    if (!request) {
      return "#";
    }
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
      [request.shop.address, request.shop.city].filter(Boolean).join(", "),
    )}`;
  }, [request]);

  if (loading) {
    return (
      <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        Caricamento richiesta...
      </section>
    );
  }

  if (error && !request) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error}
      </div>
    );
  }

  if (!request) {
    return null;
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate("/shop/requests")}
        className="text-sm font-semibold text-clay"
      >
        &larr; Torna alla lista richieste
      </button>

      <section className="rounded-[30px] bg-gradient-to-br from-[#5a2c36] via-[#7f364a] to-[#a25b42] p-6 text-white shadow-[0_24px_70px_rgba(127,54,74,0.24)]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
              Dettaglio richiesta
            </p>
            <h2 className="mt-3 text-3xl font-semibold">{request.product.name}</h2>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
              Gestisci conferma, rifiuto o ritiro con il minimo numero di tap.
            </p>
          </div>
          <StatusBadge status={request.status} />
        </div>
      </section>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        <div className="grid gap-5 lg:grid-cols-[0.9fr_1.1fr]">
          <img
            src={request.product.image_url || "https://placehold.co/640x640/f3ece3/7c4d2f?text=Prodotto"}
            alt={request.product.name}
            className="aspect-square w-full rounded-[24px] object-cover"
          />
          <div className="space-y-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-clay">
                {request.shop.shop_name}
              </p>
              <h3 className="mt-1 text-2xl font-semibold text-ink">{request.product.name}</h3>
              <p className="mt-2 text-sm text-ink/65">
                {request.variant ? `${request.variant.label} · ` : ""}Quantita' {request.quantity}
              </p>
            </div>

            {request.notes ? (
              <div className="rounded-[22px] bg-sand px-4 py-4 text-sm text-ink/70">
                Note utente: {request.notes}
              </div>
            ) : null}

            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-[22px] bg-sand px-4 py-4">
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-clay">Creata</p>
                <p className="mt-2 text-sm text-ink/70">{formatDate(request.created_at)}</p>
              </div>
              <div className="rounded-[22px] bg-sand px-4 py-4">
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-clay">Risposta entro</p>
                <p className="mt-2 text-sm text-ink/70">{formatDate(request.response_deadline)}</p>
              </div>
            </div>

            {request.status === "pending" ? (
              <div className="space-y-4">
                <CountdownTimer targetDate={request.response_deadline} />
                <RequestActionButtons
                  loading={actionLoading}
                  onConfirm={handleConfirm}
                  onDecline={handleDecline}
                />
              </div>
            ) : null}

            {request.status === "declined" ? (
              <div className="rounded-[22px] bg-[#fff1ef] px-4 py-4 text-sm text-[#8b2a1e]">
                <p className="font-semibold">Rifiuto registrato</p>
                <p className="mt-2">Motivo: {request.decline_reason || "Non specificato"}</p>
                <p className="mt-1">Alternativa: {request.alternative_text || "Nessuna"}</p>
              </div>
            ) : null}

            {request.status === "confirmed" ? (
              <div className="space-y-4 rounded-[22px] bg-[#eef8f1] px-4 py-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2f7a4a]">
                    Codice atteso
                  </p>
                  <p className="mt-2 text-4xl font-semibold tracking-[0.28em] text-[#1f5c37]">
                    {request.pickup_code}
                  </p>
                  {request.pickup_deadline ? (
                    <p className="mt-2 text-sm text-[#1f5c37]/80">
                      Ritiro entro {formatDate(request.pickup_deadline)}
                    </p>
                  ) : null}
                </div>
                <div>
                  <p className="mb-2 text-sm font-semibold text-ink">Inserisci il codice mostrato dal cliente</p>
                  <PickupCodeInput
                    value={pickupCode}
                    onChange={setPickupCode}
                    disabled={actionLoading}
                  />
                </div>
                <button
                  type="button"
                  onClick={() => void handlePickup()}
                  disabled={actionLoading || pickupCode.length !== 6}
                  className="min-h-[60px] w-full rounded-[24px] bg-[#2f7a4a] px-4 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {actionLoading ? "Conferma ritiro..." : "Conferma ritiro"}
                </button>
              </div>
            ) : null}

            {request.status === "picked_up" ? (
              <div className="rounded-[22px] bg-[#edf7ff] px-4 py-4 text-sm text-[#14507a]">
                <p className="font-semibold">Ritiro completato</p>
                <p className="mt-2">Codice validato: {request.pickup_code}</p>
                <p className="mt-1">Confermato il {formatDate(request.picked_up_at)}</p>
              </div>
            ) : null}

            <a
              href={mapsUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink"
            >
              Apri posizione negozio
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
