/**
 * Centralized API URL helper.
 * - Uses VITE_API_BASE_URL when explicitly set (e.g. .env.development -> http://localhost:8000).
 * - In Vite dev mode without an override, defaults to local FastAPI on port 8000.
 * - In production builds (e.g. Vercel), defaults to same-origin relative `/api/*` paths.
 */
export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (configured && configured.trim()) {
    return configured.trim().replace(/\/+$/, "");
  }
  if (import.meta.env.DEV) {
    return ["http://", "localhost:8000"].join("");
  }
  return "";
}

export function apiUrl(path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${getApiBaseUrl()}${normalized}`;
}
