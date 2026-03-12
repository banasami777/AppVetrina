import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { ImageCarousel } from "../../components/ImageCarousel";
import { VariantSelector } from "../../components/VariantSelector";
import { SkeletonCard } from "../../components/SkeletonCard";
import { useGeolocation } from "../../hooks/useGeolocation";
import { ApiError } from "../../services/api";
import { getPublicProduct } from "../../services/products";
import { useAuthStore } from "../../stores/authStore";
import type { PublicProductDetail } from "../../types";


function formatPrice(value: number) {
  return new Intl.NumberFormat("it-IT", {
    style: "currency",
    currency: "EUR",
  }).format(value / 100);
}

function formatDistanceMeters(distanceMeters?: number | null) {
  if (distanceMeters == null) {
    return "Distanza non disponibile";
  }
  if (distanceMeters < 1000) {
    return `${Math.round(distanceMeters)} m`;
  }
  return `${(distanceMeters / 1000).toFixed(1).replace(".", ",")} km`;
}

export function ProductDetailPage() {
  const navigate = useNavigate();
  const { productId } = useParams<{ productId: string }>();
  const profile = useAuthStore((state) => state.profile);
  const initialCoordinates =
    profile && "latitude" in profile && profile.latitude && profile.longitude
      ? { latitude: profile.latitude, longitude: profile.longitude }
      : null;
  const { coordinates } = useGeolocation(initialCoordinates);

  const [product, setProduct] = useState<PublicProductDetail | null>(null);
  const [selectedVariantId, setSelectedVariantId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!productId) {
      return;
    }

    let active = true;

    async function loadProduct() {
      setLoading(true);
      setError(null);
      try {
        const response = await getPublicProduct(productId, {
          lat: coordinates?.latitude,
          lng: coordinates?.longitude,
        });
        if (!active) {
          return;
        }
        setProduct(response);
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
  }, [productId, coordinates?.latitude, coordinates?.longitude]);

  const selectedVariant = useMemo(
    () => product?.variants.find((variant) => variant.id === selectedVariantId) || null,
    [product?.variants, selectedVariantId],
  );
  const displayPrice = selectedVariant?.price_cents_override || product?.price_cents || 0;

  if (loading) {
    return (
      <div className="space-y-5">
        <SkeletonCard />
        <SkeletonCard />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error || "Prodotto non trovato"}
      </div>
    );
  }

  const mustSelectVariant = product.has_variants && !selectedVariantId;

  return (
    <div className="space-y-6 pb-28">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="text-sm font-semibold text-clay"
      >
        &larr; Torna indietro
      </button>

      <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
        <ImageCarousel images={product.images} alt={product.name} />

        <section className="space-y-5 rounded-[30px] border border-ink/10 bg-white p-5 shadow-[0_18px_50px_rgba(24,33,39,0.06)]">
          <div className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <span className="rounded-full bg-sand px-3 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-clay">
                {product.tag.name_it}
              </span>
              {product.brand ? (
                <span className="rounded-full bg-sand px-3 py-2 text-xs font-semibold text-ink">
                  {product.brand}
                </span>
              ) : null}
              {product.is_handmade ? (
                <span className="rounded-full bg-[#e8f4ec] px-3 py-2 text-xs font-semibold text-[#2f7a4a]">
                  Artigianale
                </span>
              ) : null}
            </div>
            <h2 className="text-3xl font-semibold text-ink">{product.name}</h2>
            <p className="text-3xl font-semibold text-clay">{formatPrice(displayPrice)}</p>
            {product.description ? (
              <p className="text-sm leading-7 text-ink/70">{product.description}</p>
            ) : null}
          </div>

          {product.variants.length ? (
            <VariantSelector
              variants={product.variants}
              selectedVariantId={selectedVariantId}
              onSelect={setSelectedVariantId}
            />
          ) : null}

          <div className="rounded-[24px] bg-sand p-4">
            <p className="text-sm font-semibold text-ink">Negozio</p>
            <Link
              to={`/user/shop/${product.shop.id}`}
              className="mt-2 block text-lg font-semibold text-clay"
            >
              {product.shop.shop_name}
            </Link>
            <p className="mt-2 text-sm leading-6 text-ink/65">
              {product.shop.address}
              {product.shop.city ? `, ${product.shop.city}` : ""}
            </p>
            <div className="mt-3 flex flex-wrap gap-4 text-sm text-ink/65">
              <span>Rating {product.shop.rating_avg.toFixed(1).replace(".", ",")}</span>
              <span>{product.shop.product_count} prodotti</span>
              <span>{formatDistanceMeters(product.distance_meters)}</span>
            </div>
          </div>
        </section>
      </div>

      <div className="fixed bottom-0 left-0 right-0 border-t border-ink/10 bg-white/95 px-4 py-4 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center gap-3">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-ink">{product.name}</p>
            <p className="text-lg font-semibold text-clay">{formatPrice(displayPrice)}</p>
            {mustSelectVariant ? (
              <p className="text-xs font-semibold text-red-700">Seleziona prima una variante</p>
            ) : null}
          </div>
          <button
            type="button"
            disabled={mustSelectVariant}
            onClick={() =>
              navigate(
                `/user/request/new?product_id=${product.id}${
                  selectedVariantId ? `&variant_id=${selectedVariantId}` : ""
                }`,
              )
            }
            className="rounded-2xl bg-clay px-5 py-4 text-base font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            Prenota
          </button>
        </div>
      </div>
    </div>
  );
}
