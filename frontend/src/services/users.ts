import { api } from "./api";
import type { UserProfile } from "../types";


interface UpdateUserPayload {
  full_name?: string;
  phone?: string | null;
  avatar_url?: string | null;
}

export async function getMyUserProfile() {
  const response = await api.get<UserProfile>("/users/me");
  return response.data;
}

export async function updateMyUserProfile(payload: UpdateUserPayload) {
  const response = await api.patch<UserProfile>("/users/me", payload);
  return response.data;
}

export async function updateMyLocation(latitude: number, longitude: number) {
  const response = await api.patch<UserProfile>("/users/me/location", {
    latitude,
    longitude,
  });
  return response.data;
}
