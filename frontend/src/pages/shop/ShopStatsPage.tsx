import { useEffect, useState } from "react";

import { MetricIndicator } from "../../components/shop/MetricIndicator";
import { TagDistributionChart } from "../../components/shop/TagDistributionChart";
import { TopProducts } from "../../components/shop/TopProducts";
import { WeeklyChart } from "../../components/shop/WeeklyChart";
import { ApiError } from "../../services/api";
import { getShopStats, getShopWeeklyStats } from "../../services/shopRequests";
import type {
  ShopStatsSummary,
  ShopTagDistributionItem,
  ShopTopProductItem,
  ShopWeeklyStatsItem,
} from "../../types";


function percent(value: number) {
  return `${value.toFixed(0)}%`;
}

function minutes(value: number) {
  return `${value.toFixed(0)} min`;
}

function rateTone(value: number) {
  if (value >= 70) {
    return "good" as const;
  }
  if (value >= 40) {
    return "medium" as const;
  }
  return "bad" as const;
}

function responseTone(value: number) {
  if (value <= 30) {
    return "good" as const;
  }
  if (value <= 60) {
    return "medium" as const;
  }
  return "bad" as const;
}

export function ShopStatsPage() {
  const [stats, setStats] = useState<ShopStatsSummary | null>(null);
  const [weekly, setWeekly] = useState<ShopWeeklyStatsItem[]>([]);
  const [tagDistribution, setTagDistribution] = useState<ShopTagDistributionItem[]>([]);
  const [topProducts, setTopProducts] = useState<ShopTopProductItem[]>([]);
  const [zeroBookingProducts, setZeroBookingProducts] = useState<ShopTopProductItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadStats() {
      try {
        const [statsResponse, weeklyResponse] = await Promise.all([
          getShopStats(),
          getShopWeeklyStats(),
        ]);
        if (!active) {
          return;
        }
        setStats(statsResponse);
        setWeekly(weeklyResponse.items);
        setTagDistribution(weeklyResponse.tag_distribution);
        setTopProducts(weeklyResponse.top_products);
        setZeroBookingProducts(weeklyResponse.zero_booking_products);
        setError(null);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento statistiche");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadStats();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <section className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        Caricamento statistiche...
      </section>
    );
  }

  if (error || !stats) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error || "Statistiche non disponibili"}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="rounded-[30px] bg-gradient-to-br from-[#1f4b52] via-[#2a6b67] to-[#4b8a6c] p-6 text-white shadow-[0_24px_70px_rgba(42,107,103,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Statistiche negozio
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Numeri chiave della vetrina</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Indicatori essenziali per capire velocita' di risposta, conversione e andamento richieste.
        </p>
      </section>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricIndicator label="Richieste totali" value={String(stats.total_requests)} tone="neutral" />
        <MetricIndicator label="Pending" value={String(stats.pending_requests)} tone={stats.pending_requests > 0 ? "medium" : "good"} />
        <MetricIndicator label="Tempo risposta" value={minutes(stats.avg_response_minutes)} tone={responseTone(stats.avg_response_minutes)} />
        <MetricIndicator label="Conferma" value={percent(stats.confirm_rate)} tone={rateTone(stats.confirm_rate)} />
        <MetricIndicator label="Ritiri" value={String(stats.total_completed)} tone="neutral" />
        <MetricIndicator label="Pickup rate" value={percent(stats.pickup_rate)} tone={rateTone(stats.pickup_rate)} />
        <MetricIndicator label="Rating" value={stats.rating_count ? `${stats.rating_avg.toFixed(1)} / 5` : "Nessuno"} tone={stats.rating_count ? "good" : "neutral"} />
        <MetricIndicator label="Recensioni" value={String(stats.rating_count)} tone="neutral" />
      </div>

      <WeeklyChart data={weekly} />

      <TagDistributionChart data={tagDistribution} />

      <div className="grid gap-6 lg:grid-cols-2">
        <TopProducts
          title="Top prodotti"
          products={topProducts}
          emptyText="Dati disponibili dopo le prime richieste."
        />
        <TopProducts
          title="Prodotti senza prenotazioni"
          products={zeroBookingProducts}
          emptyText="Tutti i prodotti hanno gia' ricevuto almeno una richiesta."
        />
      </div>
    </div>
  );
}
