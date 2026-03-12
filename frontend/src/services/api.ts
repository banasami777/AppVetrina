import axios, {
  AxiosError,
  type AxiosInstance,
  type InternalAxiosRequestConfig,
} from "axios";

import { authStore } from "../stores/authStore";
import type { AuthTokenResponse } from "../types";


declare module "axios" {
  interface InternalAxiosRequestConfig {
    _retry?: boolean;
    skipAuthRefresh?: boolean;
  }
}

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export const publicApi: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

export const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 500;
    const detail = error.response?.data as { detail?: string } | undefined;
    return new ApiError(detail?.detail || error.message || "Richiesta fallita", status);
  }

  return new ApiError("Errore imprevisto", 500);
}

let refreshPromise: Promise<AuthTokenResponse | null> | null = null;

async function refreshAccessToken(): Promise<AuthTokenResponse | null> {
  const refreshToken = authStore.getState().refreshToken;
  if (!refreshToken) {
    return null;
  }

  if (!refreshPromise) {
    refreshPromise = publicApi
      .post<AuthTokenResponse>(
        "/auth/refresh",
        { refresh_token: refreshToken },
        { skipAuthRefresh: true },
      )
      .then((response) => {
        authStore.getState().updateTokens(response.data);
        return response.data;
      })
      .catch(() => {
        authStore.getState().clearSession();
        if (window.location.pathname !== "/login") {
          window.location.assign("/login");
        }
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

function attachAccessToken(config: InternalAxiosRequestConfig) {
  const token = authStore.getState().accessToken;
  if (token) {
    config.headers.set("Authorization", `Bearer ${token}`);
  }
  return config;
}

api.interceptors.request.use(attachAccessToken);

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config;

    if (!config) {
      return Promise.reject(toApiError(error));
    }

    const status = error.response?.status;
    const isAuthRoute = config.url?.startsWith("/auth/");

    if (
      status !== 401 ||
      config._retry ||
      config.skipAuthRefresh ||
      isAuthRoute
    ) {
      return Promise.reject(toApiError(error));
    }

    config._retry = true;
    const refreshed = await refreshAccessToken();
    if (!refreshed) {
      return Promise.reject(new ApiError("Sessione scaduta", 401));
    }

    config.headers.set("Authorization", `Bearer ${refreshed.access_token}`);
    return api.request(config);
  },
);

publicApi.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => Promise.reject(toApiError(error)),
);
