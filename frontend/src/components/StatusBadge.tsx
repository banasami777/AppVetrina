const statusMap: Record<
  string,
  { label: string; className: string }
> = {
  pending: {
    label: "In attesa",
    className: "bg-amber-100 text-amber-800",
  },
  confirmed: {
    label: "Confermato",
    className: "bg-emerald-100 text-emerald-800",
  },
  declined: {
    label: "Rifiutato",
    className: "bg-rose-100 text-rose-800",
  },
  expired: {
    label: "Scaduto",
    className: "bg-slate-200 text-slate-700",
  },
  picked_up: {
    label: "Ritirato",
    className: "bg-sky-100 text-sky-800",
  },
  cancelled: {
    label: "Annullato",
    className: "bg-stone-200 text-stone-700",
  },
  no_show: {
    label: "No show",
    className: "bg-fuchsia-100 text-fuchsia-800",
  },
};

interface StatusBadgeProps {
  status: string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const config = statusMap[status] || {
    label: status,
    className: "bg-stone-200 text-stone-700",
  };

  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.12em] ${config.className}`}
    >
      {config.label}
    </span>
  );
}
