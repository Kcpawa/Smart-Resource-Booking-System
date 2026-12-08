import axios from "axios";

// ---------------------------------------------------------------- token storage
const ACCESS_KEY = "srb_access_token";
const REFRESH_KEY = "srb_refresh_token";

export const tokenStorage = {
  getAccess: () => localStorage.getItem(ACCESS_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_KEY),
  hasSession: () => Boolean(localStorage.getItem(ACCESS_KEY) || localStorage.getItem(REFRESH_KEY)),
  set: ({ access_token, refresh_token }) => {
    localStorage.setItem(ACCESS_KEY, access_token);
    localStorage.setItem(REFRESH_KEY, refresh_token);
  },
  clear: () => {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

// Called when the session cannot be renewed (refresh token expired / revoked). Set by AuthContext.
let onUnauthorized = () => {};
export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler;
};

// ----------------------------------------------------------------------- client
// Relative base URL: Vite proxies /api to the backend in development.
const BASE_URL = "/api/v1";

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

client.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ------------------------------------------------------------------ token refresh
// One refresh at a time: requests that fail together wait for the same renewal.
let refreshPromise = null;

async function renewTokens() {
  const usedRefreshToken = tokenStorage.getRefresh();
  if (!usedRefreshToken) return false;
  try {
    // Plain axios (not `client`) so a failing refresh never triggers another refresh.
    const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: usedRefreshToken });
    tokenStorage.set(data);
    return true;
  } catch {
    // Another browser tab may have renewed the tokens a moment earlier.
    const current = tokenStorage.getRefresh();
    return Boolean(current && current !== usedRefreshToken);
  }
}

export function refreshOnce() {
  if (!refreshPromise) {
    refreshPromise = renewTokens().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

const isAuthEndpoint = (url = "") => url.startsWith("/auth/") && !url.startsWith("/auth/me");

/**
 * Normalizes every failure into { status, code, message, details } so UI code
 * never has to dig through axios error objects. Matches the backend's
 * {"error": {"code", "message", "details"}} response shape.
 *
 * An expired access token (401) is renewed with the refresh token once and the
 * request is retried; if that fails the user is signed out.
 */
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (!error.response) {
      return Promise.reject({
        status: 0,
        code: "NETWORK_ERROR",
        message: "Cannot reach the server. Is the backend running?",
        details: null,
      });
    }

    const { status, config } = error.response;
    const hadToken = Boolean(config.headers?.Authorization);

    if (status === 401 && hadToken && !isAuthEndpoint(config.url)) {
      if (!config._retried && (await refreshOnce())) {
        config._retried = true;
        config.headers.Authorization = `Bearer ${tokenStorage.getAccess()}`;
        return client(config);
      }
      onUnauthorized();
    }

    const apiError = error.response.data?.error ?? {};
    return Promise.reject({
      status,
      code: apiError.code ?? "HTTP_ERROR",
      message: apiError.message ?? "Request failed.",
      details: apiError.details ?? null,
    });
  }
);

export const getHealth = () => client.get("/health").then((res) => res.data);

export default client;
