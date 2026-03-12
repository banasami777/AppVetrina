import type { ReactNode } from "react";


interface SectionCarouselProps {
  title: string;
  actionLabel?: string;
  onAction?: () => void;
  children: ReactNode;
}

export function SectionCarousel({
  title,
  actionLabel = "Vedi tutti",
  onAction,
  children,
}: SectionCarouselProps) {
  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-xl font-semibold text-ink">{title}</h2>
        {onAction ? (
          <button
            type="button"
            onClick={onAction}
            className="text-sm font-semibold text-clay"
          >
            {actionLabel} &#9654;
          </button>
        ) : null}
      </div>
      <div className="-mx-4 overflow-x-auto px-4 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        <div className="flex snap-x snap-mandatory gap-4 pb-2">{children}</div>
      </div>
    </section>
  );
}
