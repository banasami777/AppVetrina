import type { RequestDetail } from "../types";


interface TimelineItem {
  title: string;
  date?: string | null;
  description: string;
}

function formatDate(value?: string | null) {
  if (!value) {
    return "In attesa";
  }

  return new Date(value).toLocaleString("it-IT");
}

export function OrderTimeline({ order }: { order: RequestDetail }) {
  const items: TimelineItem[] = [
    {
      title: "Richiesta inviata",
      date: order.created_at,
      description: "Deposito avviato e richiesta inviata al negozio.",
    },
    {
      title: "Risposta negozio",
      date: order.responded_at || order.response_deadline,
      description:
        order.status === "pending"
          ? "Il negozio ha ancora tempo per rispondere."
          : order.status === "confirmed"
            ? "Il negozio ha confermato la prenotazione."
            : order.status === "declined"
              ? "Il negozio ha rifiutato la prenotazione."
              : "La richiesta e' uscita dalla fase di risposta.",
    },
  ];

  if (order.pickup_deadline) {
    items.push({
      title: "Finestra di ritiro",
      date: order.pickup_deadline,
      description: "Termine indicativo entro cui ritirare il prodotto.",
    });
  }

  if (order.picked_up_at) {
    items.push({
      title: "Ritiro completato",
      date: order.picked_up_at,
      description: "Il negozio ha confermato il ritiro in presenza.",
    });
  }

  return (
    <section className="rounded-[24px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <p className="text-sm font-semibold text-ink">Timeline ordine</p>
      <div className="mt-5 space-y-4">
        {items.map((item, index) => (
          <div key={`${item.title}-${index}`} className="flex gap-4">
            <div className="mt-1 h-3 w-3 rounded-full bg-clay" />
            <div>
              <p className="text-sm font-semibold text-ink">{item.title}</p>
              <p className="text-xs uppercase tracking-[0.12em] text-clay">{formatDate(item.date)}</p>
              <p className="mt-1 text-sm text-ink/65">{item.description}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
