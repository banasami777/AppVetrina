import { PaymentElement, useElements, useStripe } from "@stripe/react-stripe-js";
import { useState } from "react";


interface StripePaymentProps {
  disabled?: boolean;
  onSuccess: () => void;
}

export function StripePayment({ disabled = false, onSuccess }: StripePaymentProps) {
  const stripe = useStripe();
  const elements = useElements();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!stripe || !elements) {
      return;
    }

    setSubmitting(true);
    setError(null);

    const result = await stripe.confirmPayment({
      elements,
      redirect: "if_required",
    });

    if (result.error) {
      setError(result.error.message || "Pagamento non riuscito. Riprova.");
      setSubmitting(false);
      return;
    }

    setSubmitting(false);
    onSuccess();
  }

  return (
    <form className="space-y-4" onSubmit={(event) => void handleSubmit(event)}>
      <div className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        <PaymentElement />
      </div>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      <button
        type="submit"
        disabled={disabled || submitting || !stripe || !elements}
        className="w-full rounded-2xl bg-clay px-5 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        {submitting ? "Pagamento in corso..." : "Prenota e paga 1€ di deposito"}
      </button>
    </form>
  );
}
