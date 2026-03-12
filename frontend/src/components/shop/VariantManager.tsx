import type { ProductVariant } from "../../types/product";

export interface EditableVariant {
  id?: string;
  clientId: string;
  label: string;
  variant_type: "size" | "color" | "other";
  price_eur: string;
  is_available: boolean;
  markedForDeletion?: boolean;
}

interface VariantManagerProps {
  enabled: boolean;
  variants: EditableVariant[];
  onToggleEnabled: (enabled: boolean) => void;
  onAddVariant: () => void;
  onChangeVariant: (
    clientId: string,
    field: keyof EditableVariant,
    value: string | boolean,
  ) => void;
  onRemoveVariant: (clientId: string) => void;
}

const typeLabels: Record<ProductVariant["variant_type"], string> = {
  size: "Taglia",
  color: "Colore",
  other: "Altro",
};

export function VariantManager({
  enabled,
  variants,
  onToggleEnabled,
  onAddVariant,
  onChangeVariant,
  onRemoveVariant,
}: VariantManagerProps) {
  return (
    <section className="space-y-4 rounded-[28px] border border-ink/10 bg-white p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold text-ink">4. Varianti</h3>
          <p className="text-sm text-ink/60">
            Usa questa sezione se il prodotto ha taglie, colori o altre opzioni.
          </p>
        </div>
        <label className="inline-flex items-center gap-3 rounded-full bg-sand px-4 py-2 text-sm font-semibold text-ink">
          <span>Ha taglie/colori?</span>
          <input
            type="checkbox"
            checked={enabled}
            onChange={(event) => onToggleEnabled(event.target.checked)}
            className="h-4 w-4 rounded border-ink/20"
          />
        </label>
      </div>

      {enabled ? (
        <div className="space-y-4">
          {variants.filter((variant) => !variant.markedForDeletion).length === 0 ? (
            <div className="rounded-2xl bg-sand px-4 py-4 text-sm text-ink/60">
              Nessuna variante aggiunta.
            </div>
          ) : null}

          {variants
            .filter((variant) => !variant.markedForDeletion)
            .map((variant, index) => (
              <div
                key={variant.clientId}
                className="grid gap-3 rounded-[24px] border border-ink/10 bg-sand p-4 md:grid-cols-[1.3fr_0.9fr_0.9fr_auto]"
              >
                <div>
                  <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    Variante {index + 1}
                  </label>
                  <input
                    value={variant.label}
                    onChange={(event) =>
                      onChangeVariant(variant.clientId, "label", event.target.value)
                    }
                    placeholder="Es. XL, Blu, Set da 3"
                    className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm text-ink outline-none focus:border-clay"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    Tipo
                  </label>
                  <select
                    value={variant.variant_type}
                    onChange={(event) =>
                      onChangeVariant(variant.clientId, "variant_type", event.target.value)
                    }
                    className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm text-ink outline-none focus:border-clay"
                  >
                    {Object.entries(typeLabels).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    Prezzo extra
                  </label>
                  <input
                    value={variant.price_eur}
                    onChange={(event) =>
                      onChangeVariant(variant.clientId, "price_eur", event.target.value)
                    }
                    placeholder="0,00"
                    inputMode="decimal"
                    className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm text-ink outline-none focus:border-clay"
                  />
                </div>

                <div className="flex items-end gap-2">
                  <label className="inline-flex items-center gap-2 rounded-2xl bg-white px-3 py-3 text-sm font-medium text-ink">
                    <input
                      type="checkbox"
                      checked={variant.is_available}
                      onChange={(event) =>
                        onChangeVariant(
                          variant.clientId,
                          "is_available",
                          event.target.checked,
                        )
                      }
                    />
                    Attiva
                  </label>
                  <button
                    type="button"
                    onClick={() => onRemoveVariant(variant.clientId)}
                    className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700"
                  >
                    X
                  </button>
                </div>
              </div>
            ))}

          <button
            type="button"
            onClick={onAddVariant}
            className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink transition hover:border-clay"
          >
            + Aggiungi variante
          </button>
        </div>
      ) : null}
    </section>
  );
}
