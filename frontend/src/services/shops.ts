import { publicApi } from "./api";
import type { ApiListResponse, PublicProductListItem, ReviewItem, ShopProfile } from "../types";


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

export async function getPublicShop(shopId: string) {
  const response = await publicApi.get<ShopProfile>(`/shops/${shopId}`);
  return response.data;
}

export async function getPublicShopProducts(
  shopId: string,
  params?: { tag?: string; search?: string; limit?: number; offset?: number },
) {
  const response = await publicApi.get<ApiListResponse<PublicProductListItem>>(
    `/shops/${shopId}/products${buildQuery(params || {})}`,
  );
  return response.data;
}

export async function getPublicShopReviews(
  shopId: string,
  params?: { limit?: number; offset?: number },
) {
  const response = await publicApi.get<ApiListResponse<ReviewItem>>(
    `/shops/${shopId}/reviews${buildQuery(params || {})}`,
  );
  return response.data;
}
