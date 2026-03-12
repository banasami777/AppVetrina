import { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import type { MapMarker } from "../../components/Map";
import { ProductGrid } from "../../components/ProductGrid";
import { SkeletonCard } from "../../components/SkeletonCard";
import { ApiError } from "../../services/api";
import { getPublicShop, getPublicShopProducts, getPublicShopReviews } from "../../services/shops";
import { getTags } from "../../services/tags";
import { useAuthStore } from "../../stores/authStore";
import type { PublicProductListItem, ReviewItem, ShopProfile, Tag } from "../../types";

const LazyMap = lazy(async () => {
  const module = await import("../../components/Map");
  return { default: module.Map };
});

export function ShopStorefrontPage() {
  const navigate = useNavigate();
  const { shopId } = useParams<{ shopId: string }>();
  const profile = useAuthStore((state) => state.profile);

  const [shop, setShop] = useState<ShopProfile | null>(null);
  const [products, setProducts] = useState<PublicProductListItem[]>([]);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [selectedTag, setSelectedTag] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const mapMarkers = useMemo<MapMarker[]>(() => {
    const markers: MapMarker[] = [];

    if (shop?.latitude && shop?.longitude) {
      markers.push({
        id: shop.id,
        lat: shop.latitude,
        lng: shop.longitude,
        title: shop.shop_name,
        kind: "shop",
        content: {
          subtitle: [shop.address, shop.city].filter(Boolean).join(", "),
          meta: `Rating ${shop.rating_avg.toFixed(1).replace(".", ",")}`,
        },
      });
    }

    if (profile && "latitude" in profile && profile.latitude && profile.longitude) {
      markers.push({
        id: "user-location",
        lat: profile.latitude,
        lng: profile.longitude,
        title: "La tua posizione",
        kind: "user",
      });
    }

    return markers;
  }, [profile, shop]);

  useEffect(() => {
    if (!shopId) {
      return;
    }

    let active = true;

    async function loadStorefront() {
      setLoading(true);
      setError(null);
      try {
        const [shopResponse, productsResponse, reviewsResponse, tagResponse] = await Promise.all([
          getPublicShop(shopId),
          getPublicShopProducts(shopId, {
            tag: selectedTag || undefined,
            search: search || undefined,
            limit: 24,
            offset: 0,
          }),
          getPublicShopReviews(shopId, { limit: 3, offset: 0 }),
          getTags(),
        ]);
        if (!active) {
          return;
        }
        setShop(shopResponse);
        setProducts(productsResponse.items);
        setReviews(reviewsResponse.items);
        setTags(tagResponse);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento negozio");
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadStorefront();
    return () => {
      active = false;
    };
  }, [shopId, selectedTag, search]);

  if (loading) {
    return (
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, index) => (
          <SkeletonCard key={index} />
        ))}
      </div>
    );
  }

  if (error || !shop) {
    return (
      <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
        {error || "Negozio non trovato"}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="text-sm font-semibold text-clay"
      >
        &larr; Torna indietro
      </button>

      <section className="rounded-[32px] bg-gradient-to-br from-[#153038] via-[#254851] to-[#436b65] p-6 text-white shadow-[0_24px_70px_rgba(37,72,81,0.26)]">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-3xl">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
              Vetrina pubblica
            </p>
            <h2 className="mt-3 text-3xl font-semibold">{shop.shop_name}</h2>
            {shop.description ? (
              <p className="mt-3 text-sm leading-7 text-white/80">{shop.description}</p>
            ) : null}
            <div className="mt-4 grid gap-2 text-sm text-white/80">
              <p>{shop.address}{shop.city ? `, ${shop.city}` : ""}</p>
              {shop.phone ? <p>{shop.phone}</p> : null}
              <p>Rating {shop.rating_avg.toFixed(1).replace(".", ",")} · {shop.product_count} prodotti</p>
              <p>Tempo medio risposta {shop.avg_response_minutes.toFixed(0)} min</p>
            </div>
          </div>
          <div className="rounded-[24px] bg-white/10 p-4 text-sm text-white/80">
            <p className="font-semibold text-white">Categorie</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {shop.tags.map((tag) => (
                <span key={tag.id} className="rounded-full bg-white/10 px-3 py-2 text-xs font-semibold">
                  {tag.name_it}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {mapMarkers.length > 0 ? (
        <Suspense
          fallback={<div className="h-[250px] animate-pulse rounded-[24px] border border-ink/10 bg-sand" />}
        >
          <LazyMap
            markers={mapMarkers}
            heightClassName="h-[250px] md:h-[320px]"
            activeMarkerId={shop.id}
            center={
              shop.latitude && shop.longitude
                ? { lat: shop.latitude, lng: shop.longitude }
                : undefined
            }
            zoom={15}
          />
        </Suspense>
      ) : null}

      <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_14px_36px_rgba(24,33,39,0.06)]">
        <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
          <label className="block">
            <span className="mb-2 block text-sm font-semibold text-ink">Cerca nel negozio</span>
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Cerca prodotti della vetrina..."
              className="w-full rounded-2xl border border-ink/10 bg-sand px-4 py-4 text-base text-ink outline-none focus:border-clay"
            />
          </label>
          <div className="flex flex-wrap gap-2 lg:justify-end lg:self-end">
            <button
              type="button"
              onClick={() => setSelectedTag("")}
              className={`rounded-full px-4 py-3 text-sm font-semibold ${
                !selectedTag ? "bg-clay text-white" : "border border-ink/10 bg-sand text-ink"
              }`}
            >
              Tutti
            </button>
            {tags
              .filter((tag) => shop.tags.some((shopTag) => shopTag.id === tag.id))
              .map((tag) => (
                <button
                  key={tag.id}
                  type="button"
                  onClick={() => setSelectedTag(selectedTag === tag.slug ? "" : tag.slug)}
                  className={`rounded-full px-4 py-3 text-sm font-semibold ${
                    selectedTag === tag.slug
                      ? "bg-clay text-white"
                      : "border border-ink/10 bg-sand text-ink"
                  }`}
                >
                  {tag.name_it}
                </button>
              ))}
          </div>
        </div>
      </section>

      <ProductGrid
        products={products}
        onOpen={(productId) => navigate(`/user/product/${productId}`)}
      />

      <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_14px_36px_rgba(24,33,39,0.06)]">
        <h3 className="text-xl font-semibold text-ink">Ultime recensioni</h3>
        <div className="mt-4 space-y-3">
          {reviews.length === 0 ? (
            <p className="text-sm text-ink/60">Nessuna recensione disponibile.</p>
          ) : (
            reviews.map((review) => (
              <article key={review.id} className="rounded-2xl bg-sand p-4">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-ink">{review.user_name}</p>
                  <p className="text-sm font-semibold text-clay">
                    {"★".repeat(review.rating)}{"☆".repeat(5 - review.rating)}
                  </p>
                </div>
                {review.comment ? (
                  <p className="mt-2 text-sm leading-6 text-ink/70">{review.comment}</p>
                ) : null}
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
