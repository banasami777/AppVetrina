import type { Product } from "../../types/product";

function formatPrice(priceCents: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(priceCents / 100);
}

interface ProductCardProps {
  product: Product;
  onEdit: (productId: string) => void;
  onDelete: (product: Product) => void;
  onToggleAvailability: (product: Product) => void;
}

export function ProductCard({
  product,
  onEdit,
  onDelete,
  onToggleAvailability,
}: ProductCardProps) {
  const coverImage = product.images[0]?.thumbnail_url || product.images[0]?.image_url;

  return (
    <article className="overflow-hidden rounded-[28px] border border-ink/10 bg-white shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
      <div className="relative aspect-square bg-ink/5">
        {coverImage ? (
          <img
            src={coverImage}
            alt={product.name}
            className="h-full w-full object-cover"
            loading="lazy"
          />
        ) : (
          <div className="flex h-full items-center justify-center text-sm font-semibold text-ink/45">
            Nessuna foto
          </div>
        )}
        <div className="absolute left-4 top-4 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-ink shadow-sm">
          {product.tag.name_it}
        </div>
        <button
          type="button"
          onClick={() => onToggleAvailability(product)}
          className={`absolute right-4 top-4 rounded-full px-3 py-1 text-xs font-semibold shadow-sm ${
            product.is_available
              ? "bg-green-100 text-green-800"
              : "bg-amber-100 text-amber-800"
          }`}
        >
          {product.is_available ? "Disponibile" : "Non disponibile"}
        </button>
      </div>

      <div className="space-y-4 p-5">
        <div className="space-y-1">
          <p className="text-lg font-semibold text-ink">{product.name}</p>
          <div className="flex items-center justify-between gap-3">
            <p className="text-base font-semibold text-ink/80">
              {formatPrice(product.price_cents)}
            </p>
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-ink/45">
              #{product.sort_order}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2 rounded-2xl bg-sand px-3 py-3 text-sm text-ink/75">
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-ink/45">Visualizzazioni</p>
            <p className="mt-1 font-semibold text-ink">{product.view_count}</p>
          </div>
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-ink/45">Prenotazioni</p>
            <p className="mt-1 font-semibold text-ink">{product.booking_count}</p>
          </div>
        </div>

        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => onEdit(product.id)}
            className="flex-1 rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink transition hover:border-ink/30"
          >
            Modifica
          </button>
          <button
            type="button"
            onClick={() => onDelete(product)}
            className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700 transition hover:bg-red-100"
          >
            Elimina
          </button>
        </div>
      </div>
    </article>
  );
}
