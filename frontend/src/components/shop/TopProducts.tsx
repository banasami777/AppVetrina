import type { ShopTopProductItem } from "../../types";


interface TopProductsProps {
  title: string;
  emptyText: string;
  products: ShopTopProductItem[];
}

export function TopProducts({ title, emptyText, products }: TopProductsProps) {
  return (
    <section className="rounded-[24px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      {products.length === 0 ? (
        <p className="mt-4 text-sm text-ink/65">{emptyText}</p>
      ) : (
        <div className="mt-4 space-y-3">
          {products.map((product, index) => (
            <article key={product.product_id} className="flex items-center gap-4 rounded-[20px] bg-sand p-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-clay text-sm font-semibold text-white">
                {index + 1}
              </div>
              <img
                src={product.image_url || "https://placehold.co/120x120/f3ece3/7c4d2f?text=Prodotto"}
                alt={product.product_name}
                className="h-16 w-16 rounded-2xl object-cover"
                loading="lazy"
              />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-ink">{product.product_name}</p>
                <p className="mt-1 text-sm text-ink/65">
                  {product.booking_count} prenotazioni
                </p>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
