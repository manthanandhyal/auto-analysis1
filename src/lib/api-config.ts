const RENDER_BACKEND_URL = "https://autoinsight-backend-iv4o.onrender.com";

/**
 * Centralized API URL configuration.
 * - Uses VITE_API_URL (or legacy VITE_API_BASE_URL) when set via environment variables.
 * - In Vite dev mode without an override, defaults to local FastAPI on port 8000.
 * - In production builds on Vercel, defaults to the deployed Render FastAPI backend.
 */
export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL;
  if (configured && configured.trim()) {
    return configured.trim().replace(/\/+$/, "");
  }
  if (import.meta.env.DEV) {
    return ["http://", "localhost:8000"].join("");
  }
  return RENDER_BACKEND_URL;
}

export function apiUrl(path: string): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${getApiBaseUrl()}${normalized}`;
}
