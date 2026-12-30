const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : "";
}

let memoryCsrfToken = "";

export function setMemoryCsrfToken(token) {
  memoryCsrfToken = token || "";
}

export async function apiRequest(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const isFormData = options.body instanceof FormData;
  const headers = {
    Accept: "application/json",
    ...(options.body && !isFormData ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };

  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = memoryCsrfToken || getCookie("sb_csrf");
    if (csrf) {
      headers["X-CSRF-Token"] = csrf;
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    method,
    headers,
    credentials: "include",
    body: options.body ? (isFormData ? options.body : JSON.stringify(options.body)) : undefined,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const errObj = payload?.error || {
      code: "HTTP_ERROR",
      message: `Request failed with status ${response.status}`,
      details: {},
    };
    const error = new Error(errObj.message);
    error.code = errObj.code;
    error.status = response.status;
    error.details = errObj.details || {};
    throw error;
  }

  return payload?.data ?? payload;
}
