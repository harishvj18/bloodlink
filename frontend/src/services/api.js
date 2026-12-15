export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");
const TOKEN_KEY = "bloodlink_token";
const REFRESH_KEY = "bloodlink_refresh_token";

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_KEY);
}

export function setToken(token, refreshToken) {
  localStorage.setItem(TOKEN_KEY, token);
  if (refreshToken) {
    localStorage.setItem(REFRESH_KEY, refreshToken);
  }
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

function errorMessage(data) {
  if (!data || data.detail == null) return "Request failed";
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => (typeof item === "string" ? item : item.msg || "Invalid value"))
      .join("; ");
  }
  return "Request failed";
}

let refreshInFlight = null;

async function refreshAccessToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = fetch(`${API_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })
    .then(async (res) => {
      if (!res.ok) {
        clearToken();
        return null;
      }
      const data = await res.json();
      setToken(data.access_token, data.refresh_token);
      return data.access_token;
    })
    .catch(() => null)
    .finally(() => {
      refreshInFlight = null;
    });

  return refreshInFlight;
}

export async function api(path, { method = "GET", body, auth = true } = {}) {
  async function sendRequest(tokenOverride) {
    const headers = { "Content-Type": "application/json" };
    if (auth) {
      const token = tokenOverride || getToken();
      if (token) headers.Authorization = `Bearer ${token}`;
    }
    return fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  let response;
  try {
    response = await sendRequest();
  } catch {
    throw new Error("Cannot reach the BloodLink API. Check that the backend service is running.");
  }

  if (
    response.status === 401 &&
    auth &&
    !path.startsWith("/auth/login") &&
    !path.startsWith("/auth/refresh")
  ) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      response = await sendRequest(newAccess);
    }
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(errorMessage(data));
    error.status = response.status;
    throw error;
  }
  return data;
}

export async function downloadFile(path, filename) {
  async function sendRequest(tokenOverride) {
    const headers = {};
    const token = tokenOverride || getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    return fetch(`${API_URL}${path}`, { headers });
  }

  let response;
  try {
    response = await sendRequest();
  } catch {
    throw new Error("Cannot reach the BloodLink API. Check that the backend service is running.");
  }

  if (response.status === 401) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      response = await sendRequest(newAccess);
    }
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(errorMessage(data));
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function withQuery(path, params) {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}
