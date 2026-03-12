import type { PublicProductDetail } from "../types";


interface OrderSummaryProps {
  product: PublicProductDetail;
  quantity: number;
  notes: string;
  selectedVariantId: string | null;
}

function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
}

export function OrderSummary({
  product,
  quantity,
  notes,
  selectedVariantId,
}: OrderSummaryProps) {
  const selectedVariant = product.variants.find((variant) => variant.id === selectedVariantId) || null;
  const price = selectedVariant?.price_cents_override || product.price_cents;
  const imageUrl = product.images[0]?.image_url;

  return (
    <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] text-clay">
        Riepilogo ordine
      </p>
      <div className="mt-4 flex gap-4">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={product.name}
            className="h-24 w-24 rounded-[20px] object-cover"
          />
        ) : (
          <div className="flex h-24 w-24 items-center justify-center rounded-[20px] bg-sand text-xs font-semibold text-ink/45">
            Nessuna immagine
          </div>
        )}
        <div className="min-w-0 flex-1 space-y-2">
          <h2 className="text-xl font-semibold text-ink">{product.name}</h2>
          <p className="text-sm text-ink/65">{product.shop.shop_name}</p>
          <p className="text-lg font-semibold text-clay">{formatPrice(price)}</p>
        </div>
      </div>

      <div className="mt-5 grid gap-3 text-sm text-ink/70">
        <p>
          <span className="font-semibold text-ink">Variante:</span>{" "}
          {selectedVariant ? selectedVariant.label : "Nessuna"}
        </p>
        <p>
          <span className="font-semibold text-ink">Quantita':</span> {quantity}
        </p>
        <p>
          <span className="font-semibold text-ink">Deposito online:</span> 1,00 €
        </p>
        <p>
          <span className="font-semibold text-ink">Saldo in negozio:</span>{" "}
          {formatPrice(price * quantity)}
        </p>
        {notes ? (
          <p>
            <span className="font-semibold text-ink">Note:</span> {notes}
          </p>
        ) : null}
      </div>
    </section>
  );
}
