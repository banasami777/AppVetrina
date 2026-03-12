import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { OrderCard } from "../../components/OrderCard";
import { ReviewForm } from "../../components/ReviewForm";
import { usePolling } from "../../hooks/usePolling";
import { ApiError } from "../../services/api";
import { getActiveOrders, getOrderHistory, submitOrderReview } from "../../services/orders";
import type { RequestSummary } from "../../types";


type DashboardTab = "active" | "history";

export function DashboardPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const initialTab = useMemo<DashboardTab>(() => {
    const query = new URLSearchParams(location.search);
    return query.get("tab") === "history" ? "history" : "active";
  }, [location.search]);

  const [activeTab, setActiveTab] = useState<DashboardTab>(initialTab);
  const [activeOrders, setActiveOrders] = useState<RequestSummary[]>([]);
  const [historyOrders, setHistoryOrders] = useState<RequestSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reviewTarget, setReviewTarget] = useState<string | null>(null);
  const [submittingReview, setSubmittingReview] = useState(false);

  const loadActiveOrders = useCallback(async () => {
    try {
      const response = await getActiveOrders();
      setActiveOrders(response.items);
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento ordini attivi");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistoryOrders = useCallback(async () => {
    try {
      const response = await getOrderHistory();
      setHistoryOrders(response.items);
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento storico");
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadActiveOrders();
    void loadHistoryOrders();
  }, [loadActiveOrders, loadHistoryOrders]);

  usePolling(loadActiveOrders, 30000, activeTab === "active");
  usePolling(loadHistoryOrders, 30000, activeTab === "history");

  useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  async function handleReviewSubmit(payload: { rating: number; comment?: string }) {
    if (!reviewTarget) {
      return;
    }

    setSubmittingReview(true);
    try {
      await submitOrderReview(reviewTarget, payload);
      setHistoryOrders((current) =>
        current.map((order) =>
          order.id === reviewTarget ? { ...order, has_review: true } : order,
        ),
      );
      setReviewTarget(null);
    } catch (submitError) {
      throw submitError instanceof ApiError
        ? submitError
        : new Error("Impossibile salvare la recensione");
    } finally {
      setSubmittingReview(false);
    }
  }

  function switchTab(tab: DashboardTab) {
    setActiveTab(tab);
    navigate(tab === "history" ? "/user/dashboard?tab=history" : "/user/dashboard", {
      replace: true,
    });
  }

  const currentItems = activeTab === "active" ? activeOrders : historyOrders;
  const isLoading = activeTab === "active" ? loading : historyLoading;

  return (
    <div className="space-y-6">
      <section className="rounded-[30px] bg-gradient-to-br from-[#214049] via-[#315f68] to-[#476f67] p-6 text-white shadow-[0_24px_70px_rgba(49,95,104,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Dashboard ordini
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Monitora prenotazioni e cronologia</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Qui trovi richieste in corso, ordini confermati, ritiri e recensioni post-acquisto.
        </p>
      </section>

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => switchTab("active")}
          className={`rounded-2xl px-5 py-3 text-sm font-semibold ${
            activeTab === "active" ? "bg-clay text-white" : "border border-ink/10 bg-white text-ink"
          }`}
        >
          In corso
        </button>
        <button
          type="button"
          onClick={() => switchTab("history")}
          className={`rounded-2xl px-5 py-3 text-sm font-semibold ${
            activeTab === "history" ? "bg-clay text-white" : "border border-ink/10 bg-white text-ink"
          }`}
        >
          Storico
        </button>
      </div>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      {isLoading ? (
        <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          Caricamento ordini...
        </section>
      ) : currentItems.length === 0 ? (
        <section className="rounded-[28px] border border-dashed border-ink/15 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-clay">
            {activeTab === "active" ? "In corso" : "Storico"}
          </p>
          <h3 className="mt-3 text-2xl font-semibold text-ink">
            {activeTab === "active" ? "Nessun ordine attivo" : "Nessun ordine nello storico"}
          </h3>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-ink/65">
            {activeTab === "active"
              ? "Quando invierai una prenotazione la troverai qui con aggiornamenti automatici."
              : "Ordini ritirati, scaduti o rifiutati compariranno qui con l'eventuale recensione."}
          </p>
        </section>
      ) : (
        <div className="space-y-4">
          {currentItems.map((order) => (
            <OrderCard
              key={order.id}
              order={order}
              onReview={activeTab === "history" ? setReviewTarget : undefined}
            />
          ))}
        </div>
      )}

      {reviewTarget ? (
        <ReviewForm loading={submittingReview} onSubmit={handleReviewSubmit} />
      ) : null}
    </div>
  );
}
