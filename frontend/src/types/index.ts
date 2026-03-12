import type { Product } from "./product";
import type { Tag } from "./tag";


export type Role = "user" | "shop";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  avatar_url?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  is_active?: boolean;
}

export interface ShopProfile {
  id: string;
  owner_email?: string;
  shop_name: string;
  description?: string | null;
  address: string;
  city?: string | null;
  zip_code?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  phone?: string | null;
  logo_url?: string | null;
  avg_response_minutes: number;
  rating_avg: number;
  rating_count: number;
  product_count: number;
  tags: Tag[];
  total_requests?: number;
  total_confirmed?: number;
  total_completed?: number;
  notification_email?: boolean;
  notification_push?: boolean;
  is_verified?: boolean;
}

export type SessionProfile = UserProfile | ShopProfile;

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  role: Role;
}

export interface AuthSession {
  accessToken: string;
  refreshToken: string;
  role: Role;
  profile: SessionProfile;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterUserPayload {
  email: string;
  password: string;
  full_name: string;
}

export interface RegisterShopPayload {
  email: string;
  password: string;
  shop_name: string;
  address: string;
  city?: string;
  zip_code?: string;
  phone?: string;
  latitude?: number;
  longitude?: number;
  tag_ids: string[];
}

export interface ApiListResponse<T> {
  items: T[];
  total: number;
}

export interface FeedProductImage {
  image_url: string;
}

export interface FeedProductShop {
  id: string;
  shop_name: string;
  distance_km?: number | null;
}

export interface FeedProductItem {
  id: string;
  name: string;
  price_cents: number;
  images: FeedProductImage[];
  shop: FeedProductShop;
  tag: Tag;
}

export interface FeedSection {
  tag_slug: string;
  tag_name: string;
  products: FeedProductItem[];
}

export interface FeedShopItem {
  id: string;
  shop_name: string;
  rating_avg: number;
  product_count: number;
  distance_km?: number | null;
  logo_url?: string | null;
}

export interface HomeFeedResponse {
  per_te: FeedProductItem[];
  vicino_a_te: FeedProductItem[];
  per_categoria: FeedSection[];
  negozi_evidenza: FeedShopItem[];
}

export interface PublicProductImage {
  id: string;
  image_url: string;
  thumbnail_url?: string;
  sort_order: number;
}

export interface PublicProductVariant {
  id: string;
  label: string;
  variant_type: "size" | "color" | "other";
  price_cents_override?: number | null;
  is_available: boolean;
  sort_order: number;
}

export interface PublicProductListItem {
  id: string;
  name: string;
  description?: string | null;
  brand?: string | null;
  is_handmade: boolean;
  price_cents: number;
  has_variants: boolean;
  is_available: boolean;
  image?: PublicProductImage | null;
  shop: ShopProfile;
  tag: Tag;
  distance_meters?: number | null;
}

export interface PublicProductDetail {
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
  view_count: number;
  booking_count: number;
  created_at: string;
  updated_at: string;
  images: PublicProductImage[];
  variants: PublicProductVariant[];
  shop: ShopProfile;
  tag: Tag;
  distance_meters?: number | null;
}

export interface ReviewItem {
  id: string;
  request_id: string;
  rating: number;
  comment?: string | null;
  user_name: string;
  created_at: string;
}

export interface RequestProductSummary {
  id: string;
  name: string;
  image_url?: string | null;
  price_cents: number;
}

export interface RequestShopSummary {
  id: string;
  shop_name: string;
  address: string;
  city?: string | null;
  phone?: string | null;
}

export interface RequestVariantSummary {
  id: string;
  label: string;
  variant_type: string;
  price_cents_override?: number | null;
}

export interface RequestTransactionSummary {
  id: string;
  amount_cents: number;
  stripe_client_secret: string;
}

export interface RequestDetail {
  id: string;
  status: string;
  quantity: number;
  notes?: string | null;
  has_review: boolean;
  pickup_code: string;
  response_deadline: string;
  pickup_deadline?: string | null;
  created_at: string;
  product: RequestProductSummary;
  shop: RequestShopSummary;
  variant?: RequestVariantSummary | null;
  decline_reason?: string | null;
  alternative_text?: string | null;
  responded_at?: string | null;
  picked_up_at?: string | null;
  response_time_minutes?: number | null;
  transaction?: RequestTransactionSummary | null;
}

export type RequestSummary = Omit<RequestDetail, "decline_reason" | "alternative_text" | "responded_at" | "picked_up_at" | "response_time_minutes" | "transaction">;

export interface ShopStatsSummary {
  total_requests: number;
  total_confirmed: number;
  total_completed: number;
  pending_requests: number;
  avg_response_minutes: number;
  confirm_rate: number;
  pickup_rate: number;
  rating_avg: number;
  rating_count: number;
}

export interface ShopWeeklyStatsItem {
  week_start: string;
  week_label: string;
  request_count: number;
}

export interface ShopTagDistributionItem {
  tag_slug: string;
  tag_name: string;
  request_count: number;
}

export interface ShopTopProductItem {
  product_id: string;
  product_name: string;
  booking_count: number;
  image_url?: string | null;
}

export interface ShopWeeklyStatsResponse {
  items: ShopWeeklyStatsItem[];
  tag_distribution: ShopTagDistributionItem[];
  top_products: ShopTopProductItem[];
  zero_booking_products: ShopTopProductItem[];
}

export type { Product, Tag };
