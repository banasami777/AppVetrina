import type { FeedShopItem } from "../types";


interface ShopCardProps {
  shop: FeedShopItem;
  onOpen: (shopId: string) => void;
}

function formatDistance(distanceKm?: number | null) {
  if (distanceKm == null) {
    return "Distanza non disponibile";
  }
  if (distanceKm < 1) {
    return `${Math.round(distanceKm * 1000)} m`;
  }
  return `${distanceKm.toFixed(1).replace(".", ",")} km`;
}

function stars(rating: number) {
  const rounded = Math.max(0, Math.min(5, Math.round(rating)));
  return `${"★".repeat(rounded)}${"☆".repeat(5 - rounded)}`;
}

export function ShopCard({ shop, onOpen }: ShopCardProps) {
  return (
    <button
      type="button"
      onClick={() => onOpen(shop.id)}
      className="min-w-[248px] snap-start overflow-hidden rounded-[28px] border border-ink/8 bg-white text-left shadow-[0_14px_36px_rgba(24,33,39,0.06)] transition hover:-translate-y-0.5"
    >
      {shop.logo_url ? (
        <img
          src={shop.logo_url}
          alt={shop.shop_name}
          loading="lazy"
          className="h-40 w-full object-cover"
        />
      ) : (
        <div className="flex h-40 items-center justify-center bg-sand text-sm font-semibold text-ink/45">
          Logo negozio
        </div>
      )}

      <div className="space-y-2 p-4">
        <h3 className="line-clamp-2 text-lg font-semibold text-ink">{shop.shop_name}</h3>
        <p className="text-sm font-semibold text-clay">
          {stars(shop.rating_avg)} {shop.rating_avg.toFixed(1).replace(".", ",")}
        </p>
        <p className="text-sm text-ink/70">{formatDistance(shop.distance_km)}</p>
        <p className="text-sm text-ink/55">{shop.product_count} prodotti</p>
      </div>
    </button>
  );
}
