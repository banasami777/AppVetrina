import { api } from "./api";
import type {
  ApiListResponse,
  RequestDetail,
  RequestSummary,
  ShopStatsSummary,
  ShopWeeklyStatsResponse,
} from "../types";


export interface ShopDeclinePayload {
  reason?: string;
  alternative_text?: string;
}

export async function getShopRequests() {
  const response = await api.get<ApiListResponse<RequestSummary>>("/shops/me/requests");
  return response.data;
}

export async function getShopRequestDetail(requestId: string) {
  const response = await api.get<RequestDetail>(`/requests/${requestId}`);
  return response.data;
}

export async function confirmShopRequest(requestId: string) {
  const response = await api.post(`/shops/me/requests/${requestId}/confirm`);
  return response.data;
}

export async function declineShopRequest(requestId: string, payload: ShopDeclinePayload) {
  const response = await api.post(`/shops/me/requests/${requestId}/decline`, payload);
  return response.data;
}

export async function pickupShopRequest(requestId: string, pickupCode: string) {
  const response = await api.post(`/shops/me/requests/${requestId}/pickup`, {
    pickup_code: pickupCode,
  });
  return response.data;
}

export async function getShopStats() {
  const response = await api.get<ShopStatsSummary>("/shops/me/stats");
  return response.data;
}

export async function getShopWeeklyStats() {
  const response = await api.get<ShopWeeklyStatsResponse>("/shops/me/stats/weekly");
  return response.data;
}
