import axios, { AxiosError } from "axios";

const ACCESS_KEY = "tts_access_token";
const CSRF_KEY = "tts_csrf_token";

export const api = axios.create({
  baseURL: "/api/v1",
  withCredentials: true,
});

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function setSession(accessToken: string, csrfToken: string) {
  localStorage.setItem(ACCESS_KEY, accessToken);
  localStorage.setItem(CSRF_KEY, csrfToken);
}

export function clearSession() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(CSRF_KEY);
}

export function getCsrfToken() {
  return localStorage.getItem(CSRF_KEY);
}

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  const csrf = getCsrfToken();
  if (csrf) {
    config.headers["X-CSRF-Token"] = csrf;
  }
  return config;
});

let refreshing: Promise<string | null> | null = null;

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config;
    if (!original || error.response?.status !== 401 || (original as { _retry?: boolean })._retry) {
      return Promise.reject(error);
    }
    if (original.url?.includes("/auth/login") || original.url?.includes("/auth/refresh")) {
      return Promise.reject(error);
    }
    (original as { _retry?: boolean })._retry = true;
    refreshing =
      refreshing ||
      api
        .post("/auth/refresh")
        .then((res) => {
          setSession(res.data.access_token, res.data.csrf_token);
          return res.data.access_token as string;
        })
        .catch(() => {
          clearSession();
          return null;
        })
        .finally(() => {
          refreshing = null;
        });
    const token = await refreshing;
    if (!token) {
      window.location.href = "/login";
      return Promise.reject(error);
    }
    original.headers = original.headers || {};
    original.headers.Authorization = `Bearer ${token}`;
    return api(original);
  }
);

export function mediaUrl(path?: string | null) {
  if (!path) return "";
  const token = getAccessToken();
  const join = path.includes("?") ? "&" : "?";
  return token ? `${path}${join}access_token=${encodeURIComponent(token)}` : path;
}

export function errorMessage(error: unknown) {
  const err = error as AxiosError<{ error?: { message?: string }; detail?: string }>;
  return err.response?.data?.error?.message || err.response?.data?.detail || err.message || "Request failed";
}
