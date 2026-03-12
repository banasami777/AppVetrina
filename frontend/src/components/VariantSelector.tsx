import type { PublicProductVariant } from "../types";


interface VariantSelectorProps {
  variants: PublicProductVariant[];
  selectedVariantId: string | null;
  onSelect: (variantId: string) => void;
}

export function VariantSelector({
  variants,
  selectedVariantId,
  onSelect,
}: VariantSelectorProps) {
  return (
    <div className="space-y-3">
      <div>
        <p className="text-sm font-semibold text-ink">Seleziona variante</p>
        <p className="text-sm text-ink/60">
          Se il prodotto ha varianti, devi sceglierne una prima di prenotare.
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        {variants.map((variant) => (
          <button
            key={variant.id}
            type="button"
            disabled={!variant.is_available}
            onClick={() => onSelect(variant.id)}
            className={`rounded-full px-4 py-3 text-sm font-semibold transition ${
              selectedVariantId === variant.id
                ? "bg-clay text-white"
                : "border border-ink/10 bg-sand text-ink"
            } ${!variant.is_available ? "cursor-not-allowed opacity-45" : ""}`}
          >
            {variant.label}
          </button>
        ))}
      </div>
    </div>
  );
}
