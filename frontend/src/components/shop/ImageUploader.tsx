import { useEffect } from "react";

import type { ProductImage } from "../../types/product";

export interface PendingImage {
  id: string;
  file: File;
  previewUrl: string;
}

interface ImageUploaderProps {
  existingImages: ProductImage[];
  pendingImages: PendingImage[];
  removedImageIds: string[];
  onAddFiles: (files: FileList | null) => void;
  onRemoveExisting: (imageId: string) => void;
  onRestoreExisting: (imageId: string) => void;
  onRemovePending: (pendingId: string) => void;
  onMoveExisting: (imageId: string, direction: -1 | 1) => void;
  onMovePending: (pendingId: string, direction: -1 | 1) => void;
}

export function ImageUploader({
  existingImages,
  pendingImages,
  removedImageIds,
  onAddFiles,
  onRemoveExisting,
  onRestoreExisting,
  onRemovePending,
  onMoveExisting,
  onMovePending,
}: ImageUploaderProps) {
  useEffect(() => {
    return () => {
      pendingImages.forEach((image) => URL.revokeObjectURL(image.previewUrl));
    };
  }, [pendingImages]);

  const visibleExisting = existingImages.filter(
    (image) => !removedImageIds.includes(image.id),
  );
  const totalImages = visibleExisting.length + pendingImages.length;

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold text-ink">1. Foto prodotto</h3>
          <p className="text-sm text-ink/60">
            Carica fino a 5 immagini. Da smartphone puoi aprire direttamente la
            fotocamera.
          </p>
        </div>
        <span className="rounded-full bg-clay px-3 py-1 text-xs font-semibold text-white">
          {totalImages}/5
        </span>
      </div>

      <label className="flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-[28px] border border-dashed border-ink/20 bg-white px-6 py-8 text-center transition hover:border-clay hover:bg-sand/70">
        <input
          type="file"
          accept="image/*"
          capture="environment"
          multiple
          className="hidden"
          onChange={(event) => {
            onAddFiles(event.target.files);
            event.currentTarget.value = "";
          }}
        />
        <span className="text-base font-semibold text-ink">Aggiungi foto</span>
        <span className="mt-2 text-sm text-ink/55">
          JPEG, PNG o WebP. Max 5 MB per immagine.
        </span>
      </label>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {existingImages.map((image, index) => {
          const removed = removedImageIds.includes(image.id);

          return (
            <div
              key={image.id}
              className={`overflow-hidden rounded-[24px] border bg-white ${
                removed ? "border-red-200 opacity-60" : "border-ink/10"
              }`}
            >
              <img
                src={image.image_url}
                alt=""
                className="aspect-square w-full object-cover"
              />
              <div className="space-y-3 p-3">
                <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                  <span>Foto {index + 1}</span>
                  <span>{removed ? "Da eliminare" : "Salvata"}</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="rounded-xl border border-ink/10 px-3 py-2 text-sm font-semibold text-ink disabled:opacity-40"
                    onClick={() => onMoveExisting(image.id, -1)}
                    disabled={removed}
                  >
                    Su
                  </button>
                  <button
                    type="button"
                    className="rounded-xl border border-ink/10 px-3 py-2 text-sm font-semibold text-ink disabled:opacity-40"
                    onClick={() => onMoveExisting(image.id, 1)}
                    disabled={removed}
                  >
                    Giu'
                  </button>
                  {removed ? (
                    <button
                      type="button"
                      className="rounded-xl border border-green-200 bg-green-50 px-3 py-2 text-sm font-semibold text-green-700"
                      onClick={() => onRestoreExisting(image.id)}
                    >
                      Ripristina
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm font-semibold text-red-700"
                      onClick={() => onRemoveExisting(image.id)}
                    >
                      Rimuovi
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}

        {pendingImages.map((image, index) => (
          <div
            key={image.id}
            className="overflow-hidden rounded-[24px] border border-amber-200 bg-white"
          >
            <img src={image.previewUrl} alt="" className="aspect-square w-full object-cover" />
            <div className="space-y-3 p-3">
              <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">
                <span>Nuova {index + 1}</span>
                <span>Da caricare</span>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="rounded-xl border border-ink/10 px-3 py-2 text-sm font-semibold text-ink"
                  onClick={() => onMovePending(image.id, -1)}
                >
                  Su
                </button>
                <button
                  type="button"
                  className="rounded-xl border border-ink/10 px-3 py-2 text-sm font-semibold text-ink"
                  onClick={() => onMovePending(image.id, 1)}
                >
                  Giu'
                </button>
                <button
                  type="button"
                  className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm font-semibold text-red-700"
                  onClick={() => onRemovePending(image.id)}
                >
                  Rimuovi
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
