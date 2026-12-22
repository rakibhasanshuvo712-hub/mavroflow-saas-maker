import type {
  ActivityListResponse,
  ApiErrorDetail,
  AuthResponse,
  HealthReadyResponse,
  LanguageCode,
  ThemePreference,
  User,
  Workspace,
} from "./types";

const API_BASE =
  (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "") +
  "/api/v1";

export class ApiError extends Error {
  status: number;
  code: string;
  details: ApiErrorDetail[];

  constructor(status: number, code: string, message: string, details: ApiErrorDetail[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let inFlightRefresh: Promise<boolean> | null = null;

async function attemptTokenRefresh(): Promise<boolean> {
  if (!inFlightRefresh) {
    inFlightRefresh = (async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
        });
        return res.ok;
      } catch {
        return false;
      } finally {
        inFlightRefresh = null;
      }
    })();
  }
  return inFlightRefresh;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  skipRefresh?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, skipRefresh = false } = options;

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: "include",
      headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "We couldn't reach the MavroFlow server right now. Please check that the backend is running."
    );
  }

  if (res.status === 401 && !skipRefresh && !path.startsWith("/auth/login") && !path.startsWith("/auth/register") && !path.startsWith("/auth/refresh")) {
    const refreshed = await attemptTokenRefresh();
    if (refreshed) {
      return request<T>(path, { ...options, skipRefresh: true });
    }
  }

  const contentType = res.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await res.json().catch(() => null) : null;

  if (!res.ok) {
    const err = data?.error;
    throw new ApiError(
      res.status,
      err?.code || `HTTP_${res.status}`,
      err?.message || "Something went wrong. Please try again.",
      Array.isArray(err?.details) ? err.details : []
    );
  }

  return data as T;
}

export const api = {
  healthReady: () => request<HealthReadyResponse>("/health/ready", { skipRefresh: true }),

  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: LanguageCode;
  }) => request<AuthResponse>("/auth/register", { method: "POST", body: payload, skipRefresh: true }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>("/auth/login", { method: "POST", body: payload, skipRefresh: true }),

  logout: () => request<{ message: string }>("/auth/logout", { method: "POST", skipRefresh: true }),

  getMe: () => request<User>("/auth/me"),

  updateMe: (payload: {
    full_name?: string;
    preferred_language?: LanguageCode;
    theme_preference?: ThemePreference;
  }) => request<User>("/auth/me", { method: "PATCH", body: payload }),

  changePassword: (payload: { current_password: string; new_password: string }) =>
    request<{ message: string }>("/auth/change-password", { method: "POST", body: payload }),

  listWorkspaces: () => request<Workspace[]>("/workspaces"),

  createWorkspace: (payload: {
    name: string;
    business_category?: string | null;
    description?: string | null;
    default_language: LanguageCode;
    timezone: string;
    website_url?: string | null;
  }) => request<Workspace>("/workspaces", { method: "POST", body: payload }),

  updateWorkspace: (
    workspaceId: string,
    payload: {
      name?: string;
      business_category?: string | null;
      description?: string | null;
      default_language?: LanguageCode;
      timezone?: string;
      website_url?: string | null;
    }
  ) => request<Workspace>(`/workspaces/${workspaceId}`, { method: "PATCH", body: payload }),

  deleteWorkspace: (workspaceId: string, confirm_name: string) =>
    request<{ message: string }>(`/workspaces/${workspaceId}`, {
      method: "DELETE",
      body: { confirm_name },
    }),

  getWorkspaceActivity: (workspaceId: string, limit = 15, offset = 0) =>
    request<ActivityListResponse>(
      `/workspaces/${workspaceId}/activity?limit=${limit}&offset=${offset}`
    ),
};
