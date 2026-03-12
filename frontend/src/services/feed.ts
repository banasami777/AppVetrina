import { api } from "./api";
import type { HomeFeedResponse } from "../types";


interface FeedHomeParams {
  lat?: number;
  lng?: number;
}

export async function getHomeFeed(params: FeedHomeParams) {
  const response = await api.get<HomeFeedResponse>("/feed/home", {
    params,
  });
  return response.data;
}

export async function updateUserLocation(latitude: number, longitude: number) {
  await api.patch("/users/me/location", {
    latitude,
    longitude,
  });
}
