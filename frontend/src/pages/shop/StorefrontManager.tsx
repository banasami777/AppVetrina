import { useEffect, useMemo, useState } from "react";

import { ProductCard } from "../../components/shop/ProductCard";
import { deleteProduct, getMyProducts, getTags, updateProduct } from "../../services/products";
import type { Product } from "../../types/product";
import type { Tag } from "../../types/tag";

interface StorefrontManagerProps {
  onCreateNew: () => void;
  onEditProduct: (productId: string) => void;
}

export function StorefrontManager({
  onCreateNew,
  onEditProduct,
}: StorefrontManagerProps) {
  const [products, setProducts] = useState<Product[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [tagFilter, setTagFilter] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<Product | null>(null);

  async function loadProducts() {
    try {
      setLoading(true);
      setError(null);
      const [tagsResponse, productsResponse] = await Promise.all([
        getTags(),
        getMyProducts({
          search: search || undefined,
          tag: tagFilter || undefined,
          limit: 100,
          offset: 0,
        }),
      ]);
      setTags(tagsResponse);
      setProducts(productsResponse.items);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Errore caricamento prodotti");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadProducts();
  }, [search, tagFilter]);

  const activeProducts = useMemo(
    () => products.filter((product) => product.is_active),
    [products],
  );

  async function handleToggleAvailability(product: Product) {
    try {
      const updated = await updateProduct(product.id, {
        is_available: !product.is_available,
      });
      setProducts((current) =>
        current.map((item) => (item.id === product.id ? updated : item)),
      );
    } catch (toggleError) {
      setError(toggleError instanceof Error ? toggleError.message : "Errore aggiornamento disponibilita'");
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) {
      return;
    }
    try {
      await deleteProduct(deleteTarget.id);
      setDeleteTarget(null);
      await loadProducts();
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "Errore eliminazione prodotto");
    }
  }

  const totalViews = activeProducts.reduce((sum, product) => sum + product.view_count, 0);
  const totalBookings = activeProducts.reduce((sum, product) => sum + product.booking_count, 0);

  return (
    <div className="space-y-6">
      <section className="rounded-[34px] bg-gradient-to-br from-clay via-clay to-[#7c4d2f] p-6 text-white shadow-[0_28px_80px_rgba(124,77,47,0.28)]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.26em] text-white/70">
              Vetrina negoziante
            </p>
            <h1 className="mt-2 text-3xl font-semibold">Gestisci i tuoi prodotti</h1>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
              Catalogo rapido, toggle disponibilita' e form ottimizzato per caricare
              un prodotto in pochi minuti anche da smartphone.
            </p>
          </div>

          <button
            type="button"
            onClick={onCreateNew}
            className="rounded-2xl bg-white px-5 py-4 text-sm font-semibold text-clay shadow-sm transition hover:bg-sand"
          >
            + Aggiungi prodotto
          </button>
        </div>

        <div className="mt-6 grid gap-3 md:grid-cols-3">
          <div className="rounded-[24px] bg-white/10 px-4 py-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/65">Prodotti attivi</p>
            <p className="mt-2 text-2xl font-semibold">{activeProducts.length}</p>
          </div>
          <div className="rounded-[24px] bg-white/10 px-4 py-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/65">Visualizzazioni</p>
            <p className="mt-2 text-2xl font-semibold">{totalViews}</p>
          </div>
          <div className="rounded-[24px] bg-white/10 px-4 py-4">
            <p className="text-xs uppercase tracking-[0.2em] text-white/65">Prenotazioni</p>
            <p className="mt-2 text-2xl font-semibold">{totalBookings}</p>
          </div>
        </div>
      </section>

      <section className="rounded-[32px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
        <div className="flex flex-wrap items-end gap-4">
          <label className="min-w-[240px] flex-1">
            <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
              Cerca per nome
            </span>
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Es. diario, auricolari, penna..."
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
            />
          </label>

          <label className="w-full md:w-64">
            <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
              Filtro tag
            </span>
            <select
              value={tagFilter}
              onChange={(event) => setTagFilter(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
            >
              <option value="">Tutti i tag</option>
              {tags.map((tag) => (
                <option key={tag.id} value={tag.slug}>
                  {tag.name_it}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="rounded-[32px] border border-ink/10 bg-white p-8 text-sm text-ink/60 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
          Caricamento prodotti...
        </div>
      ) : activeProducts.length === 0 ? (
        <div className="rounded-[32px] border border-dashed border-ink/15 bg-white p-10 text-center shadow-[0_18px_50px_rgba(24,33,39,0.05)]">
          <p className="text-lg font-semibold text-ink">La vetrina e' vuota</p>
          <p className="mt-2 text-sm text-ink/60">
            Carica il primo prodotto con una foto, nome, prezzo e tag.
          </p>
          <button
            type="button"
            onClick={onCreateNew}
            className="mt-5 rounded-2xl bg-clay px-5 py-3 text-sm font-semibold text-white"
          >
            Crea primo prodotto
          </button>
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {activeProducts.map((product) => (
            <ProductCard
              key={product.id}
              product={product}
              onEdit={onEditProduct}
              onDelete={setDeleteTarget}
              onToggleAvailability={handleToggleAvailability}
            />
          ))}
        </div>
      )}

      {deleteTarget ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 px-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-[28px] bg-white p-6 shadow-[0_24px_80px_rgba(24,33,39,0.22)]">
            <p className="text-lg font-semibold text-ink">Eliminare questo prodotto?</p>
            <p className="mt-3 text-sm leading-7 text-ink/65">
              "{deleteTarget.name}" verra' nascosto dalla vetrina. Il backend esegue una
              soft delete.
            </p>
            <div className="mt-6 flex gap-3">
              <button
                type="button"
                onClick={() => setDeleteTarget(null)}
                className="flex-1 rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink"
              >
                Annulla
              </button>
              <button
                type="button"
                onClick={() => void handleConfirmDelete()}
                className="flex-1 rounded-2xl bg-red-600 px-4 py-3 text-sm font-semibold text-white"
              >
                Elimina
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
