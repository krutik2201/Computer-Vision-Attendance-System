import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { jwtDecode } from './helpers';
import type { User, UserRole } from '@/types';

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  isAuthenticated: boolean;
  role: UserRole | null;

  setTokens: (access: string, refresh: string) => void;
  setUser: (user: User) => void;
  logout: () => void;
  isTokenExpired: () => boolean;
  hasRole: (...roles: UserRole[]) => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      isAuthenticated: false,
      role: null,

      setTokens: (access, refresh) => {
        const decoded = jwtDecode(access);
        set({
          accessToken: access,
          refreshToken: refresh,
          isAuthenticated: true,
          role: decoded?.role as UserRole || null,
        });
      },

      setUser: (user) => {
        set({ user, role: user.role.name as UserRole });
      },

      logout: () => {
        set({
          accessToken: null,
          refreshToken: null,
          user: null,
          isAuthenticated: false,
          role: null,
        });
      },

      isTokenExpired: () => {
        const token = get().accessToken;
        if (!token) return true;
        const decoded = jwtDecode(token);
        if (!decoded?.exp) return true;
        return Date.now() >= (decoded.exp as number) * 1000;
      },

      hasRole: (...roles) => {
        const currentRole = get().role;
        if (!currentRole) return false;
        return roles.includes(currentRole);
      },
    }),
    {
      name: 'cv-attendance-auth',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
        role: state.role,
      }),
    }
  )
);
