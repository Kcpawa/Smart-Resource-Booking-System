import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { authApi } from "../api/authApi";
import { refreshOnce, setUnauthorizedHandler, tokenStorage } from "../api/client";

const AuthContext = createContext(null);

/**
 * Holds the logged-in user. On page load, the stored session is verified with /auth/me
 * before any protected page renders, so a stale token never shows protected content.
 * The access token lasts 1 day; the refresh token (7 days) renews it automatically.
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [initializing, setInitializing] = useState(() => tokenStorage.hasSession());
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    if (!tokenStorage.hasSession()) return;
    // Only a refresh token left (e.g. access token cleared): renew before asking who we are.
    const ready = tokenStorage.getAccess() ? Promise.resolve(true) : refreshOnce();
    ready
      .then((ok) => (ok ? authApi.me() : Promise.reject(new Error("Session expired"))))
      .then(setUser)
      .catch(() => tokenStorage.clear())
      .finally(() => setInitializing(false));
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      tokenStorage.clear();
      setUser(null);
      setSessionExpired(true);
    });
  }, []);

  const login = useCallback(async (email, password) => {
    const result = await authApi.login(email, password);
    tokenStorage.set(result);
    setSessionExpired(false);
    setUser(result.user);
    return result.user;
  }, []);

  // Creates the account only; the user signs in afterwards on the login page.
  const register = useCallback((data) => authApi.register(data), []);

  /** Re-reads the logged-in user (e.g. after an admin edits their own profile). */
  const refreshUser = useCallback(async () => {
    setUser(await authApi.me());
  }, []);

  const logout = useCallback(() => {
    // Revoke the refresh token on the server; sign out locally right away either way.
    const refreshToken = tokenStorage.getRefresh();
    if (refreshToken) authApi.logout(refreshToken).catch(() => {});
    tokenStorage.clear();
    setSessionExpired(false);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAdmin: user?.role === "ADMIN",
      initializing,
      sessionExpired,
      login,
      register,
      logout,
      refreshUser,
    }),
    [user, initializing, sessionExpired, login, register, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
