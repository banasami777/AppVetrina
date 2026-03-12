import { Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import type { MapMarker } from "../../components/Map";
import { ProductGrid } from "../../components/ProductGrid";
import { SearchFilters, type SearchFilterState } from "../../components/SearchFilters";
import { SkeletonCard } from "../../components/SkeletonCard";
import { useGeolocation } from "../../hooks/useGeolocation";
import { ApiError } from "../../services/api";
import { listPublicProducts } from "../../services/products";
import { getTags } from "../../services/tags";
import { useAuthStore } from "../../stores/authStore";
import type { PublicProductListItem, Tag } from "../../types";


const PAGE_SIZE = 20;
const LazyMap = lazy(async () => {
  const module = await import("../../components/Map");
  return { default: module.Map };
});

function eurosToCents(value: string) {
  if (!value.trim()) {
    return undefined;
  }
  const normalized = Number(value.replace(",", "."));
  if (!Number.isFinite(normalized)) {
    return undefined;
  }
  return Math.round(normalized * 100);
}

export function SearchPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const profile = useAuthStore((state) => state.profile);
  const coordinates =
    profile && "latitude" in profile && profile.latitude && profile.longitude
      ? { latitude: profile.latitude, longitude: profile.longitude }
      : null;
  const { coordinates: liveCoordinates } = useGeolocation(coordinates);

  const params = useMemo(() => new URLSearchParams(location.search), [location.search]);

  const [tags, setTags] = useState<Tag[]>([]);
  const [items, setItems] = useState<PublicProductListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<"list" | "map">("list");
  const [filters, setFilters] = useState<SearchFilterState>({
    search: params.get("search") || "",
    tag: params.get("tag") || "",
    priceMin: "",
    priceMax: "",
    brand: "",
    isHandmade: false,
    sortBy:
      (params.get("sort") as SearchFilterState["sortBy"] | null) || "distance",
  });
  const [debouncedSearch, setDebouncedSearch] = useState(filters.search);
  const sentinelRef = useRef<HTMLDivElement | null>(null);

  const mapMarkers = useMemo<MapMarker[]>(() => {
    const markers = new Map<string, MapMarker>();

    items.forEach((product) => {
      const shop = product.shop;
      if (!shop.latitude || !shop.longitude || markers.has(shop.id)) {
        return;
      }

      markers.set(shop.id, {
        id: shop.id,
        lat: shop.latitude,
        lng: shop.longitude,
        title: shop.shop_name,
        kind: "shop",
        content: {
          subtitle: `Rating ${shop.rating_avg.toFixed(1).replace(".", ",")}`,
          meta:
            product.distance_meters != null
              ? `${Math.round(product.distance_meters)} m da te`
              : `${shop.product_count} prodotti`,
          href: `/user/shop/${shop.id}`,
          actionLabel: "Apri negozio",
        },
      });
    });

    if (liveCoordinates) {
      markers.set("user-location", {
        id: "user-location",
        lat: liveCoordinates.latitude,
        lng: liveCoordinates.longitude,
        title: "La tua posizione",
        kind: "user",
        content: {
          subtitle: "Punto di riferimento per distanza e vicinanza",
        },
      });
    }

    return Array.from(markers.values());
  }, [items, liveCoordinates]);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedSearch(filters.search), 300);
    return () => window.clearTimeout(timer);
  }, [filters.search]);

  useEffect(() => {
    let active = true;

    async function loadTagsList() {
      try {
        const response = await getTags();
        if (active) {
          setTags(response);
        }
      } catch {
        // Tag list failure should not block the page.
      }
    }

    void loadTagsList();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;

    async function loadFirstPage() {
      setLoading(true);
      setError(null);

      try {
        const response = await listPublicProducts({
          search: debouncedSearch || undefined,
          tag: filters.tag || undefined,
          price_min: eurosToCents(filters.priceMin),
          price_max: eurosToCents(filters.priceMax),
          brand: filters.brand || undefined,
          is_handmade: filters.isHandmade || undefined,
          sort_by: filters.sortBy,
          lat: liveCoordinates?.latitude,
          lng: liveCoordinates?.longitude,
          limit: PAGE_SIZE,
          offset: 0,
        });
        if (!active) {
          return;
        }
        setItems(response.items);
        setTotal(response.total);
      } catch (loadError) {
        if (!active) {
          return;
        }
        setError(loadError instanceof ApiError ? loadError.message : "Errore ricerca prodotti");
        setItems([]);
        setTotal(0);
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadFirstPage();
    return () => {
      active = false;
    };
  }, [
    debouncedSearch,
    filters.tag,
    filters.priceMin,
    filters.priceMax,
    filters.brand,
    filters.isHandmade,
    filters.sortBy,
    liveCoordinates?.latitude,
    liveCoordinates?.longitude,
  ]);

  useEffect(() => {
    const node = sentinelRef.current;
    if (!node || loading || loadingMore || items.length >= total) {
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const first = entries[0];
        if (!first?.isIntersecting) {
          return;
        }

        setLoadingMore(true);
        void listPublicProducts({
          search: debouncedSearch || undefined,
          tag: filters.tag || undefined,
          price_min: eurosToCents(filters.priceMin),
          price_max: eurosToCents(filters.priceMax),
          brand: filters.brand || undefined,
          is_handmade: filters.isHandmade || undefined,
          sort_by: filters.sortBy,
          lat: liveCoordinates?.latitude,
          lng: liveCoordinates?.longitude,
          limit: PAGE_SIZE,
          offset: items.length,
        })
          .then((response) => {
            setItems((current) => [...current, ...response.items]);
            setTotal(response.total);
          })
          .catch((loadError) => {
            setError(loadError instanceof ApiError ? loadError.message : "Errore caricamento altri risultati");
          })
          .finally(() => setLoadingMore(false));
      },
      { rootMargin: "240px" },
    );

    observer.observe(node);
    return () => observer.disconnect();
  }, [
    debouncedSearch,
    filters.tag,
    filters.priceMin,
    filters.priceMax,
    filters.brand,
    filters.isHandmade,
    filters.sortBy,
    items.length,
    total,
    loading,
    loadingMore,
    liveCoordinates?.latitude,
    liveCoordinates?.longitude,
  ]);

  return (
    <div className="space-y-6">
      <section className="rounded-[30px] bg-gradient-to-br from-[#214049] via-[#315f68] to-[#476f67] p-6 text-white shadow-[0_24px_70px_rgba(49,95,104,0.24)]">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
          Ricerca
        </p>
        <h2 className="mt-3 text-3xl font-semibold">Trova prodotti locali</h2>
        <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
          Cerca per nome, categoria, prezzo, marca o prodotti artigianali. I risultati
          scorrono automaticamente mentre navighi.
        </p>
      </section>

      <SearchFilters tags={tags} value={filters} onChange={setFilters} />

      <section className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => setViewMode("list")}
          className={`rounded-2xl px-5 py-3 text-sm font-semibold ${
            viewMode === "list" ? "bg-clay text-white" : "border border-ink/10 bg-white text-ink"
          }`}
        >
          Lista
        </button>
        <button
          type="button"
          onClick={() => setViewMode("map")}
          className={`rounded-2xl px-5 py-3 text-sm font-semibold ${
            viewMode === "map" ? "bg-clay text-white" : "border border-ink/10 bg-white text-ink"
          }`}
        >
          Mappa
        </button>
      </section>

      {error ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, index) => (
            <SkeletonCard key={index} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-[28px] border border-dashed border-ink/15 bg-white p-10 text-center shadow-[0_16px_40px_rgba(24,33,39,0.05)]">
          <p className="text-lg font-semibold text-ink">Nessun prodotto trovato</p>
          <p className="mt-2 text-sm text-ink/60">
            Prova a cambiare i filtri o a cercare un termine diverso.
          </p>
        </div>
      ) : viewMode === "map" ? (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold text-ink">{mapMarkers.length} pin visibili</p>
          </div>
          <Suspense
            fallback={<div className="h-[250px] animate-pulse rounded-[24px] border border-ink/10 bg-sand md:h-[420px]" />}
          >
            <LazyMap
              markers={mapMarkers}
              heightClassName="h-[250px] md:h-[420px]"
              center={
                liveCoordinates
                  ? { lat: liveCoordinates.latitude, lng: liveCoordinates.longitude }
                  : undefined
              }
              zoom={13}
            />
          </Suspense>
        </div>
      ) : (
        <>
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold text-ink">
              {total} risultati disponibili
            </p>
          </div>
          <ProductGrid
            products={items}
            onOpen={(productId) => navigate(`/user/product/${productId}`)}
          />
          {loadingMore ? (
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-4">
              {Array.from({ length: 4 }).map((_, index) => (
                <SkeletonCard key={`more-${index}`} />
              ))}
            </div>
          ) : null}
          <div ref={sentinelRef} className="h-8" />
        </>
      )}
    </div>
  );
}
