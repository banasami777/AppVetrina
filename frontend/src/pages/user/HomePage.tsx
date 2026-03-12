import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ProductCard } from "../../components/ProductCard";
import { SectionCarousel } from "../../components/SectionCarousel";
import { ShopCard } from "../../components/ShopCard";
import { SkeletonCard } from "../../components/SkeletonCard";
import { useGeolocation } from "../../hooks/useGeolocation";
import { ApiError } from "../../services/api";
import { getHomeFeed, updateUserLocation } from "../../services/feed";
import { useAuthStore } from "../../stores/authStore";
import type { FeedSection, FeedShopItem, FeedProductItem } from "../../types";


interface SectionState<T> {
  items: T;
  loading: boolean;
}

function emptySection<T>(items: T): SectionState<T> {
  return { items, loading: true };
}

export function HomePage() {
  const navigate = useNavigate();
  const profile = useAuthStore((state) => state.profile);
  const initialCoordinates =
    profile && "latitude" in profile && profile.latitude && profile.longitude
      ? { latitude: profile.latitude, longitude: profile.longitude }
      : null;

  const {
    coordinates,
    loading: locationLoading,
    error: locationError,
    requestLocation,
    setManualCoordinates,
  } = useGeolocation(initialCoordinates);

  const setProfile = useAuthStore((state) => state.setProfile);

  const [manualLat, setManualLat] = useState("");
  const [manualLng, setManualLng] = useState("");
  const [pageError, setPageError] = useState<string | null>(null);
  const [savingLocation, setSavingLocation] = useState(false);
  const [perTe, setPerTe] = useState(emptySection<FeedProductItem[]>([]));
  const [vicino, setVicino] = useState(emptySection<FeedProductItem[]>([]));
  const [categorie, setCategorie] = useState(emptySection<FeedSection[]>([]));
  const [negozi, setNegozi] = useState(emptySection<FeedShopItem[]>([]));

  useEffect(() => {
    if (!coordinates) {
      return;
    }

    let active = true;

    async function loadFeed() {
      setPageError(null);
      setPerTe((current) => ({ ...current, loading: true }));
      setVicino((current) => ({ ...current, loading: true }));
      setCategorie((current) => ({ ...current, loading: true }));
      setNegozi((current) => ({ ...current, loading: true }));

      try {
        const feed = await getHomeFeed({
          lat: coordinates.latitude,
          lng: coordinates.longitude,
        });
        if (!active) {
          return;
        }
        setPerTe({ items: feed.per_te, loading: false });
        setVicino({ items: feed.vicino_a_te, loading: false });
        setCategorie({ items: feed.per_categoria, loading: false });
        setNegozi({ items: feed.negozi_evidenza, loading: false });
      } catch (loadError) {
        if (!active) {
          return;
        }
        const message =
          loadError instanceof ApiError
            ? loadError.message
            : "Errore caricamento home personalizzata";
        setPageError(message);
        setPerTe({ items: [], loading: false });
        setVicino({ items: [], loading: false });
        setCategorie({ items: [], loading: false });
        setNegozi({ items: [], loading: false });
      }
    }

    void loadFeed();
    return () => {
      active = false;
    };
  }, [coordinates?.latitude, coordinates?.longitude]);

  async function persistCoordinates(latitude: number, longitude: number) {
    setSavingLocation(true);
    setPageError(null);
    try {
      await updateUserLocation(latitude, longitude);
      if (profile && "full_name" in profile) {
        setProfile({ ...profile, latitude, longitude });
      }
    } catch (saveError) {
      setPageError(
        saveError instanceof ApiError ? saveError.message : "Posizione non salvata",
      );
    } finally {
      setSavingLocation(false);
    }
  }

  async function handleRequestLocation() {
    requestLocation();
  }

  useEffect(() => {
    if (!coordinates) {
      return;
    }
    void persistCoordinates(coordinates.latitude, coordinates.longitude);
  }, [coordinates?.latitude, coordinates?.longitude]);

  function handleManualLocationSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const latitude = Number(manualLat.replace(",", "."));
    const longitude = Number(manualLng.replace(",", "."));
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
      setPageError("Inserisci coordinate valide.");
      return;
    }
    setManualCoordinates({ latitude, longitude });
  }

  function openProduct(productId: string) {
    navigate(`/user/product/${productId}`);
  }

  function openShop(shopId: string) {
    navigate(`/user/shop/${shopId}`);
  }

  function openSearch(query?: string) {
    navigate(query ? `/user/search?${query}` : "/user/search");
  }

  const isNewUserState =
    !perTe.loading &&
    !vicino.loading &&
    !categorie.loading &&
    perTe.items.length === 0 &&
    categorie.items.length === 0 &&
    vicino.items.length > 0;

  return (
    <div className="space-y-6">
      {!coordinates ? (
        <section className="rounded-[30px] border border-[#e6d5bf] bg-[#fff6ea] p-5 shadow-[0_16px_40px_rgba(154,92,53,0.10)]">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-clay">
                Posizione
              </p>
              <h2 className="mt-2 text-xl font-semibold text-ink">
                Attiva la posizione per vedere i negozi vicini
              </h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/65">
                Serve per ordinare i suggerimenti in base alla distanza. Se preferisci,
                puoi inserire manualmente latitudine e longitudine.
              </p>
            </div>
            <button
              type="button"
              onClick={() => void handleRequestLocation()}
              className="rounded-2xl bg-clay px-5 py-4 text-sm font-semibold text-white"
            >
              {locationLoading ? "Attivazione..." : "Attiva posizione"}
            </button>
          </div>

          <form
            className="mt-5 grid gap-3 md:grid-cols-3"
            onSubmit={handleManualLocationSubmit}
          >
            <input
              value={manualLat}
              onChange={(event) => setManualLat(event.target.value)}
              placeholder="Latitudine"
              className="rounded-2xl border border-ink/10 bg-white px-4 py-4 text-base text-ink outline-none focus:border-clay"
            />
            <input
              value={manualLng}
              onChange={(event) => setManualLng(event.target.value)}
              placeholder="Longitudine"
              className="rounded-2xl border border-ink/10 bg-white px-4 py-4 text-base text-ink outline-none focus:border-clay"
            />
            <button
              type="submit"
              className="rounded-2xl border border-ink/10 bg-white px-4 py-4 text-sm font-semibold text-ink"
            >
              Usa coordinate manuali
            </button>
          </form>

          {locationError ? (
            <p className="mt-3 text-sm font-medium text-red-700">{locationError}</p>
          ) : null}
        </section>
      ) : (
        <section className="rounded-[30px] bg-gradient-to-br from-clay via-clay to-[#7c4d2f] p-6 text-white shadow-[0_28px_80px_rgba(124,77,47,0.28)]">
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-white/70">
            Home personalizzata
          </p>
          <h2 className="mt-3 text-3xl font-semibold">Scopri cosa c'e' vicino a te</h2>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-white/80">
            Suggerimenti locali pensati per Bracciano: prodotti vicini, categorie utili e
            negozi con buone valutazioni.
          </p>
          {savingLocation ? (
            <p className="mt-4 text-sm font-semibold text-white/75">Aggiornamento posizione...</p>
          ) : null}
        </section>
      )}

      {pageError ? (
        <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {pageError}
        </div>
      ) : null}

      {isNewUserState ? (
        <section className="rounded-[28px] border border-ink/10 bg-white p-5 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-clay">
            Nuovo utente
          </p>
          <h2 className="mt-3 text-2xl font-semibold text-ink">Scopri i negozi vicino a te</h2>
          <p className="mt-2 text-sm leading-6 text-ink/65">
            Non abbiamo ancora storico sufficiente. Intanto ti mostriamo i prodotti
            popolari e piu' vicini alla tua zona.
          </p>
        </section>
      ) : null}

      <SectionCarousel title="Per te" onAction={() => openSearch()}>
        {perTe.loading
          ? Array.from({ length: 3 }).map((_, index) => <SkeletonCard key={`per-te-${index}`} />)
          : (perTe.items.length ? perTe.items : vicino.items).map((product) => (
              <ProductCard key={product.id} product={product} onOpen={openProduct} />
            ))}
      </SectionCarousel>

      <SectionCarousel title="Vicino a te" onAction={() => openSearch("sort=distance")}>
        {vicino.loading
          ? Array.from({ length: 3 }).map((_, index) => <SkeletonCard key={`vicino-${index}`} />)
          : vicino.items.map((product) => (
              <ProductCard key={product.id} product={product} onOpen={openProduct} />
            ))}
      </SectionCarousel>

      {categorie.loading
        ? (
            <SectionCarousel title="Categorie per te" onAction={openSearch}>
              {Array.from({ length: 3 }).map((_, index) => <SkeletonCard key={`category-${index}`} />)}
            </SectionCarousel>
          )
        : categorie.items.slice(0, 3).map((section) => (
            <SectionCarousel
              key={section.tag_slug}
              title={section.tag_name}
              onAction={() => openSearch(`tag=${section.tag_slug}`)}
            >
              {section.products.map((product) => (
                <ProductCard key={product.id} product={product} onOpen={openProduct} />
              ))}
            </SectionCarousel>
          ))}

      <SectionCarousel title="Negozi in evidenza" onAction={() => openSearch()}>
        {negozi.loading
          ? Array.from({ length: 3 }).map((_, index) => (
              <SkeletonCard key={`shop-${index}`} kind="shop" />
            ))
          : negozi.items.map((shop) => (
              <ShopCard key={shop.id} shop={shop} onOpen={openShop} />
            ))}
      </SectionCarousel>
    </div>
  );
}
