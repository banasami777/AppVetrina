import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { RequestActionButtons } from "../../components/shop/RequestActionButtons";
import { CountdownTimer } from "../../components/shop/CountdownTimer";
import { StatusBadge } from "../../components/StatusBadge";
import { usePolling } from "../../hooks/usePolling";
import { ApiError } from "../../services/api";
import {
  confirmShopRequest,
  declineShopRequest,
  getShopRequests,
} from "../../services/shopRequests";
import type { RequestSummary } from "../../types";


function formatCreatedAt(value: string) {
  return new Date(value).toLocaleString("it-IT");
}

export function ShopRequestsPage() {
  const [requests, setRequests] = useState<RequestSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionTarget, setActionTarget] = useState<string | null>(null);

  const loadRequests = useCallback(async () => {
    try {
      const response = await getShopRequests();
      setRequests(response.items);
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento richieste");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRequests();
  }, [loadRequests]);

  const hasPending = useMemo(
    () => requests.some((request) => request.status === "pending"),
    [requests],
  );

  usePolling(loadRequests, 30000, hasPending);

  async function handleConfirm(requestId: string) {
    setActionTarget(requestId);
    try {
      await confirmShopRequest(requestId);
      await loadRequests();
    } catch (actionError) {
      throw actionError instanceof ApiError
        ? actionError
        : new Error("Conferma richiesta fallita");
    } finally {
      setActionTarget(null);
    }
  }

  async function handleDecline(
    requestId: string,
    payload: { reason?: string; alternative_text?: string },
  ) {
    setActionTarget(requestId);
    try {
      await declineShopRequest(requestId, payload);
      await loadRequests();
    } catch (actionError) {
      throw actionError instanceof ApiError ? actionError : new Error("Rifiuto richiesta fallito");
    } finally {
      setActionTarget(null);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-[30px] bg-gradient-to-br from-[#4c2f5f] via-[#74418d] to-[#935066] p-6 text-white shadow-[0_24px_70px_rgba(116,65,141,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Richieste negozio
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Rispondi velocemente da telefono</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Le richieste in attesa restano in cima e si aggiornano ogni 30 secondi finche' ci sono pending.
        </p>
      </section>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      {loading ? (
        <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          Caricamento richieste...
        </section>
      ) : requests.length === 0 ? (
        <section className="rounded-[28px] border border-dashed border-ink/15 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-clay">Nessuna richiesta</p>
          <h3 className="mt-3 text-2xl font-semibold text-ink">La coda e' vuota</h3>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-ink/65">
            Quando un utente prenota un prodotto lo vedrai qui con timer e azioni rapide.
          </p>
        </section>
      ) : (
        <div className="space-y-4">
          {requests.map((request) => (
            <article
              key={request.id}
              className={`rounded-[28px] border p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)] ${
                request.status === "pending"
                  ? "border-amber-200 bg-[#fff8eb]"
                  : "border-ink/10 bg-white"
              }`}
            >
              <div className="flex flex-col gap-5 md:flex-row">
                <img
                  src={request.product.image_url || "https://placehold.co/320x320/f3ece3/7c4d2f?text=Prodotto"}
                  alt={request.product.name}
                  className="aspect-square w-full rounded-[24px] object-cover md:w-32"
                  loading="lazy"
                />

                <div className="flex-1 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-clay">
                        {request.shop.shop_name}
                      </p>
                      <h3 className="mt-1 text-xl font-semibold text-ink">{request.product.name}</h3>
                      <p className="mt-1 text-sm text-ink/65">
                        {request.variant ? `${request.variant.label} · ` : ""}Quantita' {request.quantity}
                      </p>
                    </div>
                    <StatusBadge status={request.status} />
                  </div>

                  {request.notes ? (
                    <p className="rounded-2xl bg-white/80 px-4 py-3 text-sm text-ink/70">
                      Note utente: {request.notes}
                    </p>
                  ) : null}

                  <div className="flex flex-wrap items-center gap-3 text-sm text-ink/65">
                    <span>Creata: {formatCreatedAt(request.created_at)}</span>
                    {request.status === "pending" ? <CountdownTimer targetDate={request.response_deadline} /> : null}
                    {request.status === "confirmed" ? <span>Codice: {request.pickup_code}</span> : null}
                  </div>

                  {request.status === "pending" ? (
                    <RequestActionButtons
                      loading={actionTarget === request.id}
                      onConfirm={() => handleConfirm(request.id)}
                      onDecline={(payload) => handleDecline(request.id, payload)}
                    />
                  ) : null}

                  <Link
                    to={`/shop/requests/${request.id}`}
                    className="inline-flex rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink"
                  >
                    Apri dettaglio
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
