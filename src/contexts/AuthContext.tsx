"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, User, fetchCurrentUser, loginUser } from "@/lib/api";

const TOKEN_KEY = "hireai_access_token";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const clearSession = useCallback(() => {
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_KEY);
    }
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function initAuth() {
      const stored = typeof window !== "undefined" ? localStorage.getItem(TOKEN_KEY) : null;
      if (!stored) {
        if (active) setIsLoading(false);
        return;
      }
      try {
        const me = await fetchCurrentUser(stored);
        if (active) {
          setToken(stored);
          setUser(me);
        }
      } catch (err) {
        if (active) {
          clearSession();
          if (err instanceof ApiError && err.status === 401) {
            router.replace("/login");
          }
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    initAuth();
    return () => {
      active = false;
    };
  }, [clearSession, router]);

  const login = useCallback(async (email: string, password: string): Promise<User> => {
    const tok = await loginUser(email, password);
    const me = await fetchCurrentUser(tok.access_token);
    if (typeof window !== "undefined") {
      localStorage.setItem(TOKEN_KEY, tok.access_token);
    }
    setToken(tok.access_token);
    setUser(me);
    return me;
  }, []);

  const logout = useCallback(() => {
    clearSession();
    router.push("/login");
  }, [clearSession, router]);

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
