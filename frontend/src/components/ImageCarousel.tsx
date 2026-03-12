import { useState } from "react";

import type { PublicProductImage } from "../types";


interface ImageCarouselProps {
  images: PublicProductImage[];
  alt: string;
}

export function ImageCarousel({ images, alt }: ImageCarouselProps) {
  const [index, setIndex] = useState(0);
  const safeImages = images.length ? images : [];
  const current = safeImages[index];

  if (!current) {
    return (
      <div className="flex aspect-[4/3] items-center justify-center rounded-[28px] bg-sand text-sm font-semibold text-ink/45">
        Nessuna immagine disponibile
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="overflow-hidden rounded-[28px] bg-white shadow-[0_16px_40px_rgba(24,33,39,0.08)]">
        <img
          src={current.image_url}
          alt={alt}
          className="max-h-[420px] w-full object-contain bg-[#fbf8f3]"
        />
      </div>
      {safeImages.length > 1 ? (
        <div className="flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          {safeImages.map((image, imageIndex) => (
            <button
              key={image.id}
              type="button"
              onClick={() => setIndex(imageIndex)}
              className={`h-16 w-16 shrink-0 overflow-hidden rounded-2xl border ${
                imageIndex === index ? "border-clay" : "border-ink/10"
              }`}
            >
              <img
                src={image.thumbnail_url || image.image_url}
                alt={`${alt} ${imageIndex + 1}`}
                loading="lazy"
                className="h-full w-full object-cover"
              />
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
