import type { FeedProductItem, PublicProductListItem } from "../types";


interface ProductCardProps {
  product: FeedProductItem | PublicProductListItem;
  onOpen: (productId: string) => void;
  compact?: boolean;
}

function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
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

export function ProductCard({ product, onOpen, compact = false }: ProductCardProps) {
  const coverImage =
    "images" in product ? product.images[0]?.image_url : product.image?.image_url;

  return (
    <button
      type="button"
      onClick={() => onOpen(product.id)}
      className={`${compact ? "w-full min-w-0" : "min-w-[248px] snap-start"} overflow-hidden rounded-[28px] border border-ink/8 bg-white text-left shadow-[0_14px_36px_rgba(24,33,39,0.06)] transition hover:-translate-y-0.5`}
    >
      {coverImage ? (
        <img
          src={coverImage}
          alt={product.name}
          loading="lazy"
          className={`${compact ? "aspect-square" : "h-44"} w-full object-cover`}
        />
      ) : (
        <div className={`flex ${compact ? "aspect-square" : "h-44"} items-center justify-center bg-sand text-sm font-semibold text-ink/45`}>
          Nessuna immagine
        </div>
      )}

      <div className="space-y-2 p-4">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-clay">
          {product.tag.name_it}
        </p>
        <h3 className="line-clamp-2 text-lg font-semibold text-ink">{product.name}</h3>
        <p className="text-lg font-semibold text-ink">{formatPrice(product.price_cents)}</p>
        <p className="text-sm text-ink/70">{product.shop.shop_name}</p>
        <p className="text-sm text-ink/55">
          {"distance_km" in product.shop
            ? formatDistance(product.shop.distance_km)
            : formatDistance(
                typeof product.distance_meters === "number"
                  ? product.distance_meters / 1000
                  : undefined,
              )}
        </p>
      </div>
    </button>
  );
}
