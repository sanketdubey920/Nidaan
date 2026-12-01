import React, { createContext, useContext, useEffect, useState } from "react";
import { api, clearStoredAuth, getStoredToken, TOKEN_KEY, USER_KEY } from "../lib/api";

export type UserRole = "Administrator" | "Department Official" | "Analyst";

const FALLBACK_ROLE_PERMISSIONS: Record<UserRole, string[]> = {
  Administrator: [
    "analytics:read",
    "complaints:read",
    "complaints:upload",
    "issue_cases:analyse",
    "root_cause:verify",
    "alerts:acknowledge",
    "interventions:write",
    "reports:generate",
    "audit:read_actors",
    "users:manage",
    "departments:manage",
    "roles:read",
    "system:monitor",
    "preferences:write",
  ],
  "Department Official": [
    "analytics:read",
    "complaints:read",
    "issue_cases:analyse",
    "issue_cases:update_status",
    "root_cause:verify",
    "alerts:acknowledge",
    "interventions:write",
    "reports:generate",
    "preferences:write",
  ],
  Analyst: [
    "analytics:read",
    "complaints:read",
    "complaints:upload",
    "datasets:read",
    "reports:generate",
    "preferences:write",
  ],
};

export function getPortalHome(role?: UserRole | null): string {
  if (role === "Administrator") return "/admin";
  if (role === "Department Official") return "/official";
  if (role === "Analyst") return "/analyst";
  return "/login";
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: UserRole;
  department?: string | null;
  language_pref?: string;
  permissions?: string[];
}

interface AuthSessionPayload {
  access_token: string;
  user: AuthUser;
}

interface AuthContextValue {
  user: AuthUser | null;
  permissions: string[];
  loading: boolean;
  login: (
    username: string,
    password: string,
    remember: boolean,
    captchaToken: string,
    captchaAnswer: string
  ) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<AuthUser | null>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
  hasPermission: (...required: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function readStoredUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY) ?? sessionStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    clearStoredAuth();
    return null;
  }
}

function activeStorage(preferPersistent?: boolean): Storage {
  if (preferPersistent === true) return localStorage;
  if (preferPersistent === false) return sessionStorage;
  if (localStorage.getItem(TOKEN_KEY)) return localStorage;
  if (sessionStorage.getItem(TOKEN_KEY)) return sessionStorage;
  return localStorage;
}

function persistSession(token: string, nextUser: AuthUser, remember?: boolean): void {
  const target = activeStorage(remember);
  clearStoredAuth();
  target.setItem(TOKEN_KEY, token);
  target.setItem(USER_KEY, JSON.stringify(nextUser));
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(() => readStoredUser());
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get<AuthUser>("/auth/me")
      .then((res) => {
        setUser(res.data);
        activeStorage().setItem(USER_KEY, JSON.stringify(res.data));
      })
      .catch(() => {
        clearStoredAuth();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (
    username: string,
    password: string,
    remember: boolean,
    captchaToken: string,
    captchaAnswer: string
  ) => {
    const res = await api.post<AuthSessionPayload>("/auth/login", {
      username,
      password,
      captcha_token: captchaToken,
      captcha_answer: captchaAnswer,
    });
    persistSession(res.data.access_token, res.data.user, remember);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // ignore logout network errors
    }
    clearStoredAuth();
    setUser(null);
  };

  const refreshSession = async (): Promise<AuthUser | null> => {
    const res = await api.post<AuthSessionPayload>("/auth/refresh");
    persistSession(res.data.access_token, res.data.user);
    setUser(res.data.user);
    return res.data.user;
  };

  const changePassword = async (currentPassword: string, newPassword: string) => {
    const res = await api.post<AuthSessionPayload>("/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
    persistSession(res.data.access_token, res.data.user);
    setUser(res.data.user);
  };

  const permissions = user
    ? (user.permissions && user.permissions.length > 0
        ? user.permissions
        : FALLBACK_ROLE_PERMISSIONS[user.role] ?? [])
    : [];

  const hasRole = (...roles: UserRole[]) => {
    if (!user) return false;
    return roles.includes(user.role);
  };

  const hasPermission = (...required: string[]) => {
    if (!user) return false;
    return required.every((perm) => permissions.includes(perm));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        permissions,
        loading,
        login,
        logout,
        refreshSession,
        changePassword,
        hasRole,
        hasPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
