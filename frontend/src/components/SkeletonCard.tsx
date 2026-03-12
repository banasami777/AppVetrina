interface SkeletonCardProps {
  kind?: "product" | "shop";
}

export function SkeletonCard({ kind = "product" }: SkeletonCardProps) {
  return (
    <div className="min-w-[240px] snap-start overflow-hidden rounded-[28px] border border-ink/8 bg-white p-4 shadow-[0_14px_36px_rgba(24,33,39,0.06)]">
      <div className="h-40 animate-pulse rounded-[22px] bg-sand" />
      <div className="mt-4 space-y-3">
        <div className="h-4 w-24 animate-pulse rounded-full bg-sand" />
        <div className="h-5 w-4/5 animate-pulse rounded-full bg-sand" />
        <div className="h-4 w-3/5 animate-pulse rounded-full bg-sand" />
        {kind === "shop" ? <div className="h-4 w-1/2 animate-pulse rounded-full bg-sand" /> : null}
      </div>
    </div>
  );
}
