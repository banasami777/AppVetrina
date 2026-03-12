import { api, publicApi } from "./api";
import { getTags } from "./tags";
import type {
  ApiListResponse,
  PublicProductDetail,
  PublicProductListItem,
} from "../types";
import type {
  MerchantProductListResponse,
  Product,
  ProductImage,
  ProductUpdatePayload,
  ProductVariant,
  ProductVariantPayload,
} from "../types/product";


export interface ShopProductFilters {
  search?: string;
  tag?: string;
  is_available?: boolean;
  limit?: number;
  offset?: number;
}

export interface PublicProductFilters {
  tag?: string;
  search?: string;
  lat?: number;
  lng?: number;
  radius_km?: number;
  price_min?: number;
  price_max?: number;
  brand?: string;
  is_handmade?: boolean;
  sort_by?: "distance" | "price_asc" | "price_desc" | "popular";
  limit?: number;
  offset?: number;
}

export interface ProductCreatePayload extends Omit<ProductUpdatePayload, "is_available" | "sort_order"> {
  name: string;
  tag_id: string;
  price_cents: number;
}

function buildQuery(
  params: Record<string, string | number | boolean | undefined | null>,
) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") {
      return;
    }
    query.set(key, String(value));
  });
  const serialized = query.toString();
  return serialized ? `?${serialized}` : "";
}

export { getTags };

export async function getMyProducts(filters: ShopProductFilters) {
  const response = await api.get<MerchantProductListResponse>(
    `/shops/me/products${buildQuery(filters)}`,
  );
  return response.data;
}

export async function getMyProduct(productId: string) {
  const response = await api.get<Product>(`/shops/me/products/${productId}`);
  return response.data;
}

export async function createProduct(payload: ProductCreatePayload) {
  const response = await api.post<Product>("/shops/me/products", payload);
  return response.data;
}

export async function updateProduct(productId: string, payload: ProductUpdatePayload) {
  const response = await api.patch<Product>(`/shops/me/products/${productId}`, payload);
  return response.data;
}

export async function deleteProduct(productId: string) {
  await api.delete(`/shops/me/products/${productId}`);
}

export async function uploadProductImage(productId: string, file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post<ProductImage>(
    `/shops/me/products/${productId}/images`,
    formData,
  );
  return response.data;
}

export async function deleteProductImage(productId: string, imageId: string) {
  await api.delete(`/shops/me/products/${productId}/images/${imageId}`);
}

export async function reorderProductImages(productId: string, imageIds: string[]) {
  const response = await api.patch<ProductImage[]>(
    `/shops/me/products/${productId}/images/reorder`,
    { image_ids: imageIds },
  );
  return response.data;
}

export async function createVariant(productId: string, payload: ProductVariantPayload) {
  const response = await api.post<ProductVariant>(
    `/shops/me/products/${productId}/variants`,
    payload,
  );
  return response.data;
}

export async function updateVariant(
  productId: string,
  variantId: string,
  payload: Partial<ProductVariantPayload>,
) {
  const response = await api.patch<ProductVariant>(
    `/shops/me/products/${productId}/variants/${variantId}`,
    payload,
  );
  return response.data;
}

export async function deleteVariant(productId: string, variantId: string) {
  await api.delete(`/shops/me/products/${productId}/variants/${variantId}`);
}

export async function listPublicProducts(filters: PublicProductFilters) {
  const response = await publicApi.get<ApiListResponse<PublicProductListItem>>(
    `/products${buildQuery(filters)}`,
  );
  return response.data;
}

export async function getPublicProduct(productId: string, params?: { lat?: number; lng?: number }) {
  const response = await publicApi.get<PublicProductDetail>(
    `/products/${productId}${buildQuery(params || {})}`,
  );
  return response.data;
}
