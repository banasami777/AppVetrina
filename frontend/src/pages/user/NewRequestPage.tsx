import { Elements } from "@stripe/react-stripe-js";
import { loadStripe } from "@stripe/stripe-js";
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { OrderSummary } from "../../components/OrderSummary";
import { StripePayment } from "../../components/StripePayment";
import { ApiError } from "../../services/api";
import { getPublicProduct } from "../../services/products";
import { createRequest } from "../../services/requests";
import { useAuthStore } from "../../stores/authStore";
import type { PublicProductDetail } from "../../types";


const stripePublishableKey = import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY as string | undefined;
const stripePromise = stripePublishableKey ? loadStripe(stripePublishableKey) : null;

function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
}

export function NewRequestPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const profile = useAuthStore((state) => state.profile);
  const productId = params.get("product_id");
  const initialVariantId = params.get("variant_id");

  const [product, setProduct] = useState<PublicProductDetail | null>(null);
  const [selectedVariantId, setSelectedVariantId] = useState<string | null>(initialVariantId);
  const [quantity, setQuantity] = useState(1);
  const [notes, setNotes] = useState("");
  const [requestId, setRequestId] = useState<string | null>(null);
  const [clientSecret, setClientSecret] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [creatingRequest, setCreatingRequest] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!productId) {
      setError("Prodotto mancante nella richiesta.");
      setLoading(false);
      return;
    }

    let active = true;

    async function loadProduct() {
      setLoading(true);
      setError(null);
      try {
        const response = await getPublicProduct(productId, {
          lat:
            profile && "latitude" in profile ? profile.latitude || undefined : undefined,
          lng:
            profile && "longitude" in profile ? profile.longitude || undefined : undefined,
        });
        if (!active) {
          return;
        }
        setProduct(response);
        if (!initialVariantId && response.variants.length === 1) {
          setSelectedVariantId(response.variants[0].id);
        }
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento prodotto");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadProduct();
    return () => {
      active = false;
    };
  }, [productId, initialVariantId]);

  const selectedVariant = useMemo(
    () => product?.variants.find((variant) => variant.id === selectedVariantId) || null,
    [product?.variants, selectedVariantId],
  );
  const totalPrice = (selectedVariant?.price_cents_override || product?.price_cents || 0) * quantity;

  async function handlePreparePayment() {
    if (!product) {
      return;
    }
    if (product.has_variants && !selectedVariantId) {
      setError("Seleziona una variante prima di procedere.");
      return;
    }

    setCreatingRequest(true);
    setError(null);
    try {
      const request = await createRequest({
        product_id: product.id,
        variant_id: selectedVariantId || undefined,
        quantity,
        notes: notes || undefined,
      });
      if (!request.transaction?.stripe_client_secret) {
        throw new Error("Client secret Stripe mancante");
      }
      setRequestId(request.id);
      setClientSecret(request.transaction.stripe_client_secret);
    } catch (createError) {
      setError(
        createError instanceof ApiError ? createError.message : "Impossibile iniziare il pagamento",
      );
    } finally {
      setCreatingRequest(false);
    }
  }

  if (loading) {
    return (
      <div className="rounded-[28px] border border-ink/10 bg-white p-8 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
        Caricamento riepilogo ordine...
      </div>
    );
  }

  if (error && !product) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error}
      </div>
    );
  }

  if (!product) {
    return null;
  }

  return (
    <div className="space-y-6 pb-10">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="text-sm font-semibold text-clay"
      >
        &larr; Torna al prodotto
      </button>

      <section className="rounded-[30px] bg-gradient-to-br from-[#214049] via-[#315f68] to-[#476f67] p-6 text-white shadow-[0_24px_70px_rgba(49,95,104,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Prenotazione
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Conferma e paga il deposito</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Paghi solo 1€ online come deposito. Il resto si salda in negozio al ritiro.
        </p>
      </section>

      <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <OrderSummary
          product={product}
          quantity={quantity}
          notes={notes}
          selectedVariantId={selectedVariantId}
        />

        <section className="space-y-4 rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="block">
              <span className="mb-2 block text-sm font-semibold text-ink">Quantita'</span>
              <input
                type="number"
                min={1}
                max={10}
                value={quantity}
                disabled={Boolean(clientSecret)}
                onChange={(event) => setQuantity(Math.min(10, Math.max(1, Number(event.target.value) || 1)))}
                className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              />
            </label>

            {product.variants.length ? (
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-ink">Variante</span>
                <select
                  value={selectedVariantId || ""}
                  disabled={Boolean(clientSecret)}
                  onChange={(event) => setSelectedVariantId(event.target.value || null)}
                  className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
                >
                  <option value="">Seleziona</option>
                  {product.variants.map((variant) => (
                    <option key={variant.id} value={variant.id} disabled={!variant.is_available}>
                      {variant.label}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>

          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Note per il negozio</span>
            <textarea
              rows={4}
              value={notes}
              disabled={Boolean(clientSecret)}
              onChange={(event) => setNotes(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
              placeholder="Esempio: me lo tenete da parte fino a domani pomeriggio?"
            />
          </label>

          <div className="rounded-2xl bg-sand px-4 py-4 text-sm text-ink/70">
            <p className="font-semibold text-ink">Totale in negozio: {formatPrice(totalPrice)}</p>
            <p className="mt-1">Deposito online oggi: 1,00 €</p>
          </div>

          {error ? (
            <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
              {error}
            </div>
          ) : null}

          {!clientSecret ? (
            <button
              type="button"
              disabled={creatingRequest || !stripePromise}
              onClick={() => void handlePreparePayment()}
              className="w-full rounded-2xl bg-clay px-5 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              {creatingRequest ? "Preparazione pagamento..." : "Continua al pagamento del deposito"}
            </button>
          ) : stripePromise ? (
            <Elements stripe={stripePromise} options={{ clientSecret: clientSecret }}>
              <StripePayment
                onSuccess={() => {
                  if (requestId) {
                    navigate(`/user/dashboard/${requestId}`, { replace: true });
                  }
                }}
              />
            </Elements>
          ) : (
            <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
              Configurazione Stripe mancante: imposta <code>VITE_STRIPE_PUBLISHABLE_KEY</code>.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
