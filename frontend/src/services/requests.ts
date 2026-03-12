import { api } from "./api";
import type { RequestDetail } from "../types";


export interface CreateRequestPayload {
  product_id: string;
  variant_id?: string;
  quantity: number;
  notes?: string;
}

export async function createRequest(payload: CreateRequestPayload) {
  const response = await api.post<RequestDetail>("/requests", payload);
  return response.data;
}

export async function getRequestDetail(requestId: string) {
  const response = await api.get<RequestDetail>(`/requests/${requestId}`);
  return response.data;
}
