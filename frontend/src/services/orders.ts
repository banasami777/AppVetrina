import { api } from "./api";
import type { ApiListResponse, RequestDetail, RequestSummary, ReviewItem } from "../types";


export interface ReviewPayload {
  rating: number;
  comment?: string;
}

export async function getActiveOrders() {
  const response = await api.get<ApiListResponse<RequestSummary>>("/users/me/orders/active");
  return response.data;
}

export async function getOrderHistory() {
  const response = await api.get<ApiListResponse<RequestSummary>>("/users/me/orders/history");
  return response.data;
}

export async function getOrderDetail(requestId: string) {
  const response = await api.get<RequestDetail>(`/requests/${requestId}`);
  return response.data;
}

export async function cancelOrder(requestId: string) {
  await api.post(`/requests/${requestId}/cancel`);
}

export async function submitOrderReview(requestId: string, payload: ReviewPayload) {
  const response = await api.post<ReviewItem>(`/requests/${requestId}/review`, payload);
  return response.data;
}
