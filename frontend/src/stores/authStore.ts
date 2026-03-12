import { create } from "zustand";

import type {
  AuthTokenResponse,
  Role,
  SessionProfile,
} from "../types";


interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  role: Role | null;
  profile: SessionProfile | null;
  isAuthenticated: boolean;
  setSession: (payload: {
    accessToken: string;
    refreshToken: string;
    role: Role;
    profile: SessionProfile;
  }) => void;
  updateTokens: (payload: AuthTokenResponse) => void;
  setProfile: (profile: SessionProfile) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  role: null,
  profile: null,
  isAuthenticated: false,
  setSession: ({ accessToken, refreshToken, role, profile }) =>
    set({
      accessToken,
      refreshToken,
      role,
      profile,
      isAuthenticated: true,
    }),
  updateTokens: ({ access_token, refresh_token, role }) =>
    set((state) => ({
      accessToken: access_token,
      refreshToken: refresh_token,
      role,
      isAuthenticated: true,
      profile: state.profile,
    })),
  setProfile: (profile) =>
    set({
      profile,
      isAuthenticated: true,
    }),
  clearSession: () =>
    set({
      accessToken: null,
      refreshToken: null,
      role: null,
      profile: null,
      isAuthenticated: false,
    }),
}));

export const authStore = useAuthStore;
