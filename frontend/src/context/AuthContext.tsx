import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";

export type UserRole = "Administrator" | "Department Official" | "Analyst";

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
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (
    username: string,
    password: string,
    remember: boolean,
    captchaToken: string,
    captchaAnswer: string
  ) => Promise<AuthUser>;
  logout: () => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(() => {
    const saved = localStorage.getItem("nidaan_user");
    return saved ? (JSON.parse(saved) as AuthUser) : null;
  });
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const token = localStorage.getItem("nidaan_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get<AuthUser>("/auth/me")
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("nidaan_user", JSON.stringify(res.data));
      })
      .catch(() => {
        localStorage.removeItem("nidaan_token");
        localStorage.removeItem("nidaan_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (
    username: string,
    password: string,
    _remember: boolean,
    captchaToken: string,
    captchaAnswer: string
  ) => {
    const res = await api.post<{ access_token: string; user: AuthUser }>("/auth/login", {
      username,
      password,
      captcha_token: captchaToken,
      captcha_answer: captchaAnswer,
    });
    localStorage.setItem("nidaan_token", res.data.access_token);
    localStorage.setItem("nidaan_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // ignore logout network errors
    }
    localStorage.removeItem("nidaan_token");
    localStorage.removeItem("nidaan_user");
    setUser(null);
  };

  const hasRole = (...roles: UserRole[]) => {
    if (!user) return false;
    return roles.includes(user.role);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
