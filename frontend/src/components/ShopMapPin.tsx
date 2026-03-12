interface ShopMapPinProps {
  active?: boolean;
  label?: string;
}

export function ShopMapPin({ active = false, label }: ShopMapPinProps) {
  return (
    <div className="pointer-events-none flex flex-col items-center">
      {label ? (
        <div className="mb-2 rounded-full bg-white px-3 py-1 text-xs font-semibold text-ink shadow-[0_10px_24px_rgba(24,33,39,0.12)]">
          {label}
        </div>
      ) : null}
      <div
        className={`h-4 w-4 rounded-full border-2 border-white shadow-[0_6px_18px_rgba(24,33,39,0.18)] ${
          active ? "bg-[#c73e2d]" : "bg-[#dd6b20]"
        }`}
      />
    </div>
  );
}
