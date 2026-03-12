import { useState } from "react";


interface RequestActionButtonsProps {
  loading?: boolean;
  onConfirm: () => Promise<void>;
  onDecline: (payload: { reason?: string; alternative_text?: string }) => Promise<void>;
}

export function RequestActionButtons({
  loading = false,
  onConfirm,
  onDecline,
}: RequestActionButtonsProps) {
  const [showDeclineForm, setShowDeclineForm] = useState(false);
  const [reason, setReason] = useState("");
  const [alternative, setAlternative] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleConfirm() {
    setError(null);
    try {
      await onConfirm();
    } catch (confirmError) {
      setError(confirmError instanceof Error ? confirmError.message : "Conferma fallita");
    }
  }

  async function handleDecline() {
    setError(null);
    try {
      await onDecline({
        reason: reason.trim() || undefined,
        alternative_text: alternative.trim() || undefined,
      });
      setShowDeclineForm(false);
      setReason("");
      setAlternative("");
    } catch (declineError) {
      setError(declineError instanceof Error ? declineError.message : "Rifiuto fallito");
    }
  }

  return (
    <div className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <button
          type="button"
          disabled={loading}
          onClick={() => void handleConfirm()}
          className="min-h-[60px] rounded-[24px] bg-[#2f7a4a] px-4 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
        >
          CE L'HO
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => setShowDeclineForm((current) => !current)}
          className="min-h-[60px] rounded-[24px] bg-[#c73e2d] px-4 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
        >
          NON CE L'HO
        </button>
      </div>

      {showDeclineForm ? (
        <div className="rounded-[24px] border border-ink/10 bg-sand p-4">
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Motivo</span>
            <input
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Es. venduto in negozio"
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-base text-ink outline-none focus:border-clay"
            />
          </label>
          <label className="mt-3 block">
            <span className="mb-2 block text-sm font-semibold text-ink">Alternativa</span>
            <input
              value={alternative}
              onChange={(event) => setAlternative(event.target.value)}
              placeholder="Es. disponibile una variante simile"
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-base text-ink outline-none focus:border-clay"
            />
          </label>
          <button
            type="button"
            disabled={loading}
            onClick={() => void handleDecline()}
            className="mt-4 min-h-[56px] w-full rounded-2xl bg-[#c73e2d] px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
          >
            Conferma rifiuto
          </button>
        </div>
      ) : null}

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}
    </div>
  );
}
