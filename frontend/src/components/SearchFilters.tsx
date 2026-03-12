import type { Tag } from "../types";


export interface SearchFilterState {
  search: string;
  tag: string;
  priceMin: string;
  priceMax: string;
  brand: string;
  isHandmade: boolean;
  sortBy: "distance" | "price_asc" | "price_desc" | "popular";
}

interface SearchFiltersProps {
  tags: Tag[];
  value: SearchFilterState;
  onChange: (next: SearchFilterState) => void;
}

export function SearchFilters({ tags, value, onChange }: SearchFiltersProps) {
  return (
    <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_14px_36px_rgba(24,33,39,0.06)]">
      <div className="grid gap-4 lg:grid-cols-[2fr_1fr_1fr]">
        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Cerca prodotto</span>
          <input
            value={value.search}
            onChange={(event) => onChange({ ...value, search: event.target.value })}
            placeholder="Libri, cancelleria, elettronica..."
            className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
          />
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Ordina per</span>
          <select
            value={value.sortBy}
            onChange={(event) =>
              onChange({
                ...value,
                sortBy: event.target.value as SearchFilterState["sortBy"],
              })
            }
            className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
          >
            <option value="distance">Distanza</option>
            <option value="popular">Popolari</option>
            <option value="price_asc">Prezzo crescente</option>
            <option value="price_desc">Prezzo decrescente</option>
          </select>
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Marca</span>
          <input
            value={value.brand}
            onChange={(event) => onChange({ ...value, brand: event.target.value })}
            placeholder="Es. Moleskine"
            className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
          />
        </label>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Prezzo minimo €</span>
          <input
            value={value.priceMin}
            onChange={(event) => onChange({ ...value, priceMin: event.target.value })}
            placeholder="0"
            className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
          />
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-semibold text-ink">Prezzo massimo €</span>
          <input
            value={value.priceMax}
            onChange={(event) => onChange({ ...value, priceMax: event.target.value })}
            placeholder="100"
            className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
          />
        </label>

        <label className="flex items-center gap-3 rounded-2xl border border-ink/10 bg-sand px-4 py-4">
          <input
            type="checkbox"
            checked={value.isHandmade}
            onChange={(event) => onChange({ ...value, isHandmade: event.target.checked })}
            className="h-5 w-5 rounded border-ink/20 text-clay focus:ring-clay"
          />
          <span className="text-sm font-semibold text-ink">Solo artigianale</span>
        </label>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => onChange({ ...value, tag: "" })}
          className={`rounded-full px-4 py-3 text-sm font-semibold ${
            !value.tag ? "bg-clay text-white" : "border border-ink/10 bg-sand text-ink"
          }`}
        >
          Tutti
        </button>
        {tags.map((tag) => (
          <button
            key={tag.id}
            type="button"
            onClick={() => onChange({ ...value, tag: value.tag === tag.slug ? "" : tag.slug })}
            className={`rounded-full px-4 py-3 text-sm font-semibold ${
              value.tag === tag.slug
                ? "bg-clay text-white"
                : "border border-ink/10 bg-sand text-ink"
            }`}
          >
            {tag.name_it}
          </button>
        ))}
      </div>
    </section>
  );
}
