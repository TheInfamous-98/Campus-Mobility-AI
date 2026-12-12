const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiUnavailableError extends Error {
  constructor() {
    super("CampusFlow cannot reach the API. Try again in a moment.");
  }
}

export async function apiRequest<T>(
  path: string,
  options: {
    method?: string;
    token?: string | null;
    body?: unknown;
  } = {}
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (options.token) {
    headers["Authorization"] = `Bearer ${options.token}`;
  }

  const body = options.body !== undefined ? JSON.stringify(options.body) : undefined;
  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body,
  }).catch(() => {
    throw new ApiUnavailableError();
  });
  if ([502, 503, 504].includes(res.status)) {
    throw new ApiUnavailableError();
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message =
      data?.error?.message || data?.detail || `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data as T;
}
