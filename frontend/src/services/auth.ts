import { api, publicApi } from "./api";
import type {
  AuthSession,
  AuthTokenResponse,
  LoginPayload,
  RegisterShopPayload,
  RegisterUserPayload,
  Role,
  SessionProfile,
  ShopProfile,
  UserProfile,
} from "../types";


async function fetchProfileForRole(
  role: Role,
  accessToken: string,
): Promise<SessionProfile> {
  if (role === "user") {
    const response = await publicApi.get<UserProfile>("/users/me", {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    return response.data;
  }

  const response = await publicApi.get<ShopProfile>("/shops/me", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return response.data;
}

async function hydrateSession(tokens: AuthTokenResponse): Promise<AuthSession> {
  const profile = await fetchProfileForRole(tokens.role, tokens.access_token);
  return {
    accessToken: tokens.access_token,
    refreshToken: tokens.refresh_token,
    role: tokens.role,
    profile,
  };
}

export async function login(payload: LoginPayload): Promise<AuthSession> {
  const response = await publicApi.post<AuthTokenResponse>("/auth/login", payload);
  return hydrateSession(response.data);
}

export async function registerUser(payload: RegisterUserPayload): Promise<AuthSession> {
  const response = await publicApi.post<AuthTokenResponse>("/auth/register/user", payload);
  return hydrateSession(response.data);
}

export async function registerShop(payload: RegisterShopPayload): Promise<AuthSession> {
  const response = await publicApi.post<AuthTokenResponse>("/auth/register/shop", payload);
  return hydrateSession(response.data);
}

export async function logout(refreshToken: string): Promise<void> {
  await api.post(
    "/auth/logout",
    { refresh_token: refreshToken },
    { skipAuthRefresh: true },
  );
}
