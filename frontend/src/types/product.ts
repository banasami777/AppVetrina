import type { Tag } from "./tag";

export interface ProductImage {
  id: string;
  image_url: string;
  thumbnail_url?: string;
  sort_order: number;
}

export interface ProductVariant {
  id: string;
  label: string;
  variant_type: "size" | "color" | "other";
  price_cents_override?: number | null;
  is_available: boolean;
  sort_order: number;
}

export interface Product {
  id: string;
  name: string;
  description?: string | null;
  brand?: string | null;
  is_handmade: boolean;
  price_cents: number;
  has_variants: boolean;
  isbn?: string | null;
  ean?: string | null;
  is_available: boolean;
  is_active: boolean;
  sort_order: number;
  view_count: number;
  booking_count: number;
  created_at: string;
  updated_at?: string;
  tag: Tag;
  images: ProductImage[];
  variants: ProductVariant[];
}

export interface MerchantProductListResponse {
  items: Product[];
  total: number;
}

export interface ProductCreatePayload {
  name: string;
  tag_id: string;
  price_cents: number;
  description?: string;
  brand?: string;
  is_handmade?: boolean;
  has_variants?: boolean;
  isbn?: string;
  ean?: string;
}

export interface ProductUpdatePayload {
  name?: string;
  tag_id?: string;
  price_cents?: number;
  description?: string;
  brand?: string | null;
  is_handmade?: boolean;
  has_variants?: boolean;
  isbn?: string | null;
  ean?: string | null;
  is_available?: boolean;
  sort_order?: number;
}

export interface ProductVariantPayload {
  label: string;
  variant_type: "size" | "color" | "other";
  price_cents_override?: number | null;
  is_available?: boolean;
  sort_order?: number;
}
