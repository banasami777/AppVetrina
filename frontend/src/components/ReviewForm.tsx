import { useState } from "react";


interface ReviewFormProps {
  loading?: boolean;
  onSubmit: (payload: { rating: number; comment?: string }) => Promise<void>;
}

export function ReviewForm({ loading = false, onSubmit }: ReviewFormProps) {
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    try {
      await onSubmit({
        rating,
        comment: comment.trim() || undefined,
      });
      setComment("");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Invio recensione fallito");
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-[24px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]"
    >
      <p className="text-sm font-semibold text-ink">Lascia una recensione</p>
      <div className="mt-4 flex flex-wrap gap-2">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setRating(value)}
            className={`rounded-2xl px-4 py-3 text-sm font-semibold ${
              value <= rating ? "bg-clay text-white" : "border border-ink/10 bg-sand text-ink"
            }`}
          >
            {value}★
          </button>
        ))}
      </div>
      <textarea
        rows={4}
        value={comment}
        onChange={(event) => setComment(event.target.value)}
        placeholder="Com'e' andato il ritiro?"
        className="mt-4 w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
      />
      {error ? (
        <div className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}
      <button
        type="submit"
        disabled={loading}
        className="mt-4 rounded-2xl bg-clay px-5 py-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? "Invio..." : "Invia recensione"}
      </button>
    </form>
  );
}
