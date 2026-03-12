import { Link } from "react-router-dom";

import type { RequestSummary } from "../types";
import { CountdownTimer } from "./CountdownTimer";
import { StatusBadge } from "./StatusBadge";


function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
}

function buildMapsUrl(address: string, city?: string | null) {
  const query = [address, city].filter(Boolean).join(", ");
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;
}

interface OrderCardProps {
  order: RequestSummary;
  onReview?: (orderId: string) => void;
}

export function OrderCard({ order, onReview }: OrderCardProps) {
  const isActive = order.status === "pending" || order.status === "confirmed";

  return (
    <article className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <div className="flex flex-col gap-5 md:flex-row">
        <img
          src={order.product.image_url || "https://placehold.co/320x320/f3ece3/7c4d2f?text=Prodotto"}
          alt={order.product.name}
          className="aspect-square w-full rounded-[24px] object-cover md:w-36"
          loading="lazy"
        />

        <div className="flex-1 space-y-3">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-clay">
                {order.shop.shop_name}
              </p>
              <h3 className="mt-1 text-xl font-semibold text-ink">{order.product.name}</h3>
              <p className="mt-1 text-sm text-ink/65">
                {formatPrice(order.product.price_cents)} · Quantita' {order.quantity}
                {order.variant ? ` · ${order.variant.label}` : ""}
              </p>
            </div>
            <StatusBadge status={order.status} />
          </div>

          {order.status === "pending" ? (
            <CountdownTimer targetDate={order.response_deadline} label="Risposta entro" />
          ) : null}

          {order.status === "confirmed" && order.pickup_deadline ? (
            <div className="rounded-[22px] bg-[#eef8f1] px-4 py-4">
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#2f7a4a]">
                Codice ritiro
              </p>
              <p className="mt-2 text-3xl font-semibold tracking-[0.24em] text-[#1f5c37]">
                {order.pickup_code}
              </p>
              <div className="mt-3 flex flex-wrap gap-3">
                <CountdownTimer targetDate={order.pickup_deadline} label="Ritira entro" />
                <a
                  href={buildMapsUrl(order.shop.address, order.shop.city)}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-2xl border border-[#2f7a4a]/15 bg-white px-4 py-2 text-sm font-semibold text-[#1f5c37]"
                >
                  Come arrivarci
                </a>
              </div>
            </div>
          ) : null}

          {order.status === "picked_up" && !order.has_review && onReview ? (
            <button
              type="button"
              onClick={() => onReview(order.id)}
              className="rounded-2xl bg-clay px-4 py-3 text-sm font-semibold text-white"
            >
              Lascia recensione
            </button>
          ) : null}

          <div className="flex flex-wrap gap-3">
            <Link
              to={`/user/dashboard/${order.id}`}
              className="rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-sm font-semibold text-ink"
            >
              Dettaglio ordine
            </Link>
            {isActive && order.status !== "confirmed" ? (
              <span className="text-sm text-ink/55">Aggiornamento automatico ogni 30 secondi.</span>
            ) : null}
          </div>
        </div>
      </div>
    </article>
  );
}
