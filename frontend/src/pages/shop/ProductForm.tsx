import { useEffect, useMemo, useState } from "react";

import { ImageUploader, type PendingImage } from "../../components/shop/ImageUploader";
import {
  VariantManager,
  type EditableVariant,
} from "../../components/shop/VariantManager";
import {
  createProduct,
  createVariant,
  deleteProductImage,
  deleteVariant,
  getMyProduct,
  getTags,
  reorderProductImages,
  updateProduct,
  updateVariant,
  uploadProductImage,
} from "../../services/products";
import type { Product, ProductImage, ProductVariant } from "../../types/product";
import type { Tag } from "../../types/tag";

function centsToEuroInput(value: number | null | undefined) {
  if (value == null) {
    return "";
  }
  return (value / 100).toFixed(2).replace(".", ",");
}

function euroInputToCents(value: string) {
  const normalized = value.replace(/\./g, "").replace(",", ".").trim();
  const parsed = Number(normalized);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return null;
  }
  return Math.round(parsed * 100);
}

function createPendingImage(file: File): PendingImage {
  return {
    id: crypto.randomUUID(),
    file,
    previewUrl: URL.createObjectURL(file),
  };
}

function createEditableVariant(variant?: ProductVariant): EditableVariant {
  return {
    id: variant?.id,
    clientId: crypto.randomUUID(),
    label: variant?.label || "",
    variant_type: variant?.variant_type || "size",
    price_eur: centsToEuroInput(variant?.price_cents_override),
    is_available: variant?.is_available ?? true,
  };
}

interface ProductFormProps {
  productId?: string;
  onBack: () => void;
  onSaved: (productId: string) => void;
}

export function ProductForm({ productId, onBack, onSaved }: ProductFormProps) {
  const isEditing = Boolean(productId);

  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const [existingProduct, setExistingProduct] = useState<Product | null>(null);
  const [name, setName] = useState("");
  const [priceEur, setPriceEur] = useState("");
  const [tagId, setTagId] = useState("");
  const [description, setDescription] = useState("");
  const [brand, setBrand] = useState("");
  const [isHandmade, setIsHandmade] = useState(false);
  const [isbn, setIsbn] = useState("");
  const [ean, setEan] = useState("");
  const [isAvailable, setIsAvailable] = useState(true);
  const [sortOrder, setSortOrder] = useState("0");
  const [existingImages, setExistingImages] = useState<ProductImage[]>([]);
  const [pendingImages, setPendingImages] = useState<PendingImage[]>([]);
  const [removedImageIds, setRemovedImageIds] = useState<string[]>([]);
  const [variantsEnabled, setVariantsEnabled] = useState(false);
  const [variants, setVariants] = useState<EditableVariant[]>([]);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        setLoading(true);
        const [loadedTags, loadedProduct] = await Promise.all([
          getTags(),
          productId ? getMyProduct(productId) : Promise.resolve(null),
        ]);
        if (!active) {
          return;
        }

        setTags(loadedTags);

        if (loadedProduct) {
          setExistingProduct(loadedProduct);
          setName(loadedProduct.name);
          setPriceEur(centsToEuroInput(loadedProduct.price_cents));
          setTagId(loadedProduct.tag.id);
          setDescription(loadedProduct.description || "");
          setBrand(loadedProduct.brand || "");
          setIsHandmade(loadedProduct.is_handmade);
          setIsbn(loadedProduct.isbn || "");
          setEan(loadedProduct.ean || "");
          setIsAvailable(loadedProduct.is_available);
          setSortOrder(String(loadedProduct.sort_order));
          setExistingImages(loadedProduct.images);
          setVariantsEnabled(loadedProduct.has_variants || loadedProduct.variants.length > 0);
          setVariants(loadedProduct.variants.map((variant) => createEditableVariant(variant)));
        } else if (loadedTags[0]) {
          setTagId(loadedTags[0].id);
        }
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "Errore caricamento form");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void load();

    return () => {
      active = false;
    };
  }, [productId]);

  const visibleExistingImages = useMemo(
    () => existingImages.filter((image) => !removedImageIds.includes(image.id)),
    [existingImages, removedImageIds],
  );

  function addPendingFiles(files: FileList | null) {
    if (!files) {
      return;
    }
    const nextFiles = Array.from(files);
    const availableSlots = 5 - visibleExistingImages.length - pendingImages.length;
    const accepted = nextFiles.slice(0, Math.max(0, availableSlots));
    const created = accepted.map(createPendingImage);
    setPendingImages((current) => [...current, ...created]);
  }

  function moveItem<T extends { id?: string; clientId?: string }>(
    items: T[],
    key: string,
    direction: -1 | 1,
  ) {
    const index = items.findIndex((item) => item.id === key || item.clientId === key);
    if (index < 0) {
      return items;
    }
    const nextIndex = index + direction;
    if (nextIndex < 0 || nextIndex >= items.length) {
      return items;
    }
    const next = [...items];
    const [moved] = next.splice(index, 1);
    next.splice(nextIndex, 0, moved);
    return next;
  }

  async function syncVariants(nextProductId: string) {
    const currentVariantsById = new Map(
      (existingProduct?.variants || []).map((variant) => [variant.id, variant]),
    );

    for (let index = 0; index < variants.length; index += 1) {
      const variant = variants[index];
      const payload = {
        label: variant.label.trim(),
        variant_type: variant.variant_type,
        price_cents_override: euroInputToCents(variant.price_eur) || undefined,
        is_available: variant.is_available,
        sort_order: index,
      };

      if (variant.markedForDeletion && variant.id) {
        await deleteVariant(nextProductId, variant.id);
        continue;
      }
      if (variant.markedForDeletion) {
        continue;
      }
      if (!payload.label) {
        continue;
      }

      if (!variant.id) {
        await createVariant(nextProductId, payload);
        continue;
      }

      const original = currentVariantsById.get(variant.id);
      if (!original) {
        continue;
      }

      const originalPrice = original.price_cents_override ?? null;
      const changed =
        original.label !== payload.label ||
        original.variant_type !== payload.variant_type ||
        original.is_available !== payload.is_available ||
        original.sort_order !== payload.sort_order ||
        originalPrice !== (payload.price_cents_override ?? null);

      if (changed) {
        await updateVariant(nextProductId, variant.id, payload);
      }
    }
  }

  async function syncImages(nextProductId: string) {
    for (const removedImageId of removedImageIds) {
      await deleteProductImage(nextProductId, removedImageId);
    }

    for (const pendingImage of pendingImages) {
      await uploadProductImage(nextProductId, pendingImage.file);
    }

    const reloadedProduct = await getMyProduct(nextProductId);
    const remainingExistingIds = existingImages
      .filter((image) => !removedImageIds.includes(image.id))
      .map((image) => image.id);
    const uploadedIds = reloadedProduct.images
      .filter((image) => !remainingExistingIds.includes(image.id))
      .map((image) => image.id);
    const orderedIds = [...remainingExistingIds, ...uploadedIds];
    if (orderedIds.length > 1) {
      await reorderProductImages(nextProductId, orderedIds);
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccessMessage(null);

    if (!name.trim()) {
      setError("Il nome prodotto e' obbligatorio.");
      return;
    }

    const priceCents = euroInputToCents(priceEur);
    if (!priceCents) {
      setError("Inserisci un prezzo valido in euro.");
      return;
    }

    if (!tagId) {
      setError("Seleziona un tag.");
      return;
    }

    if (visibleExistingImages.length + pendingImages.length === 0) {
      setError("Aggiungi almeno una foto del prodotto.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        name: name.trim(),
        tag_id: tagId,
        price_cents: priceCents,
        description: description.trim() || undefined,
        brand: isHandmade ? undefined : brand.trim() || undefined,
        is_handmade: isHandmade,
        has_variants: variantsEnabled,
        isbn: isbn.trim() || undefined,
        ean: ean.trim() || undefined,
        is_available: isAvailable,
        sort_order: Number(sortOrder) || 0,
      };

      const saved = isEditing && productId
        ? await updateProduct(productId, {
            ...payload,
            brand: isHandmade ? null : brand.trim() || null,
            isbn: isbn.trim() || null,
            ean: ean.trim() || null,
          })
        : await createProduct(payload);

      await syncImages(saved.id);
      await syncVariants(saved.id);
      setSuccessMessage(
        isEditing ? "Prodotto aggiornato correttamente." : "Prodotto pubblicato in vetrina.",
      );
      onSaved(saved.id);
    } catch (submitError) {
      setError(
        submitError instanceof Error ? submitError.message : "Errore salvataggio prodotto",
      );
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="rounded-[32px] border border-ink/10 bg-white p-8 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
        <p className="text-sm font-medium text-ink/60">Caricamento form prodotto...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.24em] text-clay">
            {isEditing ? "Modifica prodotto" : "Nuovo prodotto"}
          </p>
          <h1 className="mt-2 text-3xl font-semibold text-ink">
            {isEditing ? "Aggiorna la tua scheda" : "Pubblica in vetrina"}
          </h1>
        </div>
        <button
          type="button"
          onClick={onBack}
          className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink"
        >
          Torna alla vetrina
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="rounded-[32px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
          <ImageUploader
            existingImages={existingImages}
            pendingImages={pendingImages}
            removedImageIds={removedImageIds}
            onAddFiles={addPendingFiles}
            onRemoveExisting={(imageId) =>
              setRemovedImageIds((current) => [...new Set([...current, imageId])])
            }
            onRestoreExisting={(imageId) =>
              setRemovedImageIds((current) => current.filter((id) => id !== imageId))
            }
            onRemovePending={(pendingId) =>
              setPendingImages((current) => {
                const target = current.find((item) => item.id === pendingId);
                if (target) {
                  URL.revokeObjectURL(target.previewUrl);
                }
                return current.filter((item) => item.id !== pendingId);
              })
            }
            onMoveExisting={(imageId, direction) =>
              setExistingImages((current) => moveItem(current, imageId, direction))
            }
            onMovePending={(pendingId, direction) =>
              setPendingImages((current) => moveItem(current, pendingId, direction))
            }
          />
        </div>

        <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
          <div className="rounded-[32px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
            <div className="mb-4">
              <h3 className="text-lg font-semibold text-ink">2. Info base</h3>
              <p className="text-sm text-ink/60">
                Nome, prezzo e categoria sono i tre campi indispensabili.
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <label className="block md:col-span-2">
                <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  Nome prodotto
                </span>
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={200}
                  required
                  className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                  placeholder="Es. Quaderno ad anelli A4"
                />
              </label>

              <label className="block">
                <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  Prezzo in euro
                </span>
                <div className="relative">
                  <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-ink/45">
                    €
                  </span>
                  <input
                    value={priceEur}
                    onChange={(event) => setPriceEur(event.target.value)}
                    required
                    inputMode="decimal"
                    className="w-full rounded-2xl border border-ink/10 bg-sand px-9 py-3 text-base text-ink outline-none focus:border-clay"
                    placeholder="19,90"
                  />
                </div>
              </label>

              <label className="block">
                <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  Tag
                </span>
                <select
                  value={tagId}
                  onChange={(event) => setTagId(event.target.value)}
                  className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                >
                  {tags.map((tag) => (
                    <option key={tag.id} value={tag.id}>
                      {tag.name_it}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>

          <div className="rounded-[32px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
            <div className="mb-4">
              <h3 className="text-lg font-semibold text-ink">3. Dettagli</h3>
              <p className="text-sm text-ink/60">
                Marca oppure artigianale, descrizione e codici opzionali.
              </p>
            </div>

            <div className="space-y-4">
              <label className="inline-flex items-center gap-3 rounded-full bg-sand px-4 py-3 text-sm font-semibold text-ink">
                <input
                  type="checkbox"
                  checked={isHandmade}
                  onChange={(event) => {
                    const checked = event.target.checked;
                    setIsHandmade(checked);
                    if (checked) {
                      setBrand("");
                    }
                  }}
                />
                Artigianale
              </label>

              <label className="block">
                <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  Marca
                </span>
                <input
                  value={brand}
                  onChange={(event) => setBrand(event.target.value)}
                  disabled={isHandmade}
                  className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none disabled:cursor-not-allowed disabled:opacity-50 focus:border-clay"
                  placeholder="Es. Moleskine"
                />
              </label>

              <label className="block">
                <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  Descrizione
                </span>
                <textarea
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  rows={5}
                  className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                  placeholder="Aggiungi note utili per il cliente."
                />
              </label>

              <div className="grid gap-4 md:grid-cols-2">
                <label className="block">
                  <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    ISBN
                  </span>
                  <input
                    value={isbn}
                    onChange={(event) => setIsbn(event.target.value)}
                    className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                  />
                </label>

                <label className="block">
                  <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    EAN
                  </span>
                  <input
                    value={ean}
                    onChange={(event) => setEan(event.target.value)}
                    className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                  />
                </label>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <label className="inline-flex items-center gap-3 rounded-2xl bg-sand px-4 py-3 text-sm font-semibold text-ink">
                  <input
                    type="checkbox"
                    checked={isAvailable}
                    onChange={(event) => setIsAvailable(event.target.checked)}
                  />
                  Disponibile in vetrina
                </label>

                <label className="block">
                  <span className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                    Ordine manuale
                  </span>
                  <input
                    value={sortOrder}
                    onChange={(event) => setSortOrder(event.target.value)}
                    inputMode="numeric"
                    className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-base text-ink outline-none focus:border-clay"
                  />
                </label>
              </div>
            </div>
          </div>
        </section>

        <VariantManager
          enabled={variantsEnabled}
          variants={variants}
          onToggleEnabled={(enabled) => {
            setVariantsEnabled(enabled);
            if (!enabled) {
              setVariants((current) =>
                current.map((variant) => ({
                  ...variant,
                  markedForDeletion: true,
                })),
              );
            } else if (variants.every((variant) => variant.markedForDeletion)) {
              setVariants([createEditableVariant()]);
            }
          }}
          onAddVariant={() =>
            setVariants((current) => [...current, createEditableVariant()])
          }
          onChangeVariant={(clientId, field, value) =>
            setVariants((current) =>
              current.map((variant) =>
                variant.clientId === clientId
                  ? {
                      ...variant,
                      [field]: value,
                      markedForDeletion: false,
                    }
                  : variant,
              ),
            )
          }
          onRemoveVariant={(clientId) =>
            setVariants((current) =>
              current.map((variant) =>
                variant.clientId === clientId
                  ? { ...variant, markedForDeletion: true }
                  : variant,
              ),
            )
          }
        />

        {(error || successMessage) && (
          <div
            className={`rounded-2xl px-4 py-3 text-sm font-medium ${
              error
                ? "bg-red-50 text-red-700"
                : "bg-green-50 text-green-700"
            }`}
          >
            {error || successMessage}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-4 rounded-[32px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.08)]">
          <div className="text-sm text-ink/60">
            Obiettivo M7: pubblicare un prodotto con 1 foto, nome, prezzo e tag
            in meno di 2 minuti.
          </div>
          <button
            type="submit"
            disabled={saving}
            className="rounded-2xl bg-clay px-6 py-4 text-sm font-semibold text-white transition hover:bg-clay/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {saving
              ? "Salvataggio..."
              : isEditing
                ? "Salva modifiche"
                : "Pubblica in vetrina"}
          </button>
        </div>
      </form>
    </div>
  );
}
