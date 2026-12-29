import type {
  ActivityListResponse,
  ApiErrorDetail,
  AuthResponse,
  Automation,
  AutomationVersion,
  BusinessInfo,
  CapabilityKey,
  ChannelKey,
  CreationMode,
  DescribeAutomationResponse,
  GoalKey,
  HealthReadyResponse,
  LanguageCode,
  LeadRecord,
  OrderRecord,
  Personality,
  SimulateResponse,
  TemplateDetail,
  TemplateSummary,
  ThemePreference,
  User,
  WorkflowRunDetail,
  WorkflowRunSummary,
  WorkflowValidationResponse,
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

let allTemplatesCache: TemplateSummary[] | null = null;

export const api = {
  healthReady: () => request<HealthReadyResponse>("/health/ready", { skipRefresh: true }),

  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: LanguageCode;
    business_name?: string;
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

  updateOnboarding: (action: "complete" | "dismiss" | "reset") =>
    request<User>("/auth/onboarding", { method: "POST", body: { action } }),

  listTemplates: async (params?: { goal?: GoalKey; q?: string }) => {
    const isUnfiltered = !params?.goal && !params?.q?.trim();
    if (isUnfiltered && allTemplatesCache) {
      return allTemplatesCache;
    }
    const qs = new URLSearchParams();
    if (params?.goal) qs.set("goal", params.goal);
    if (params?.q?.trim()) qs.set("q", params.q.trim());
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    const data = await request<TemplateSummary[]>(`/templates${suffix}`, { skipRefresh: true });
    if (isUnfiltered) {
      allTemplatesCache = data;
    }
    return data;
  },

  getTemplate: (templateKey: string) =>
    request<TemplateDetail>(`/templates/${encodeURIComponent(templateKey)}`, {
      skipRefresh: true,
    }),

  listAutomations: (workspaceId: string) =>
    request<Automation[]>(`/workspaces/${workspaceId}/automations`),

  createAutomation: (
    workspaceId: string,
    payload: {
      name: string;
      description?: string | null;
      template_key?: string;
      goal?: GoalKey;
      creation_mode?: CreationMode;
      channels?: ChannelKey[];
      business_info?: BusinessInfo;
      capabilities?: CapabilityKey[];
      personality?: Personality;
      draft_step?: number;
    }
  ) =>
    request<Automation>(`/workspaces/${workspaceId}/automations`, {
      method: "POST",
      body: payload,
    }),

  describeAutomation: (
    workspaceId: string,
    payload: { description: string; preferred_language: LanguageCode }
  ) =>
    request<DescribeAutomationResponse>(`/workspaces/${workspaceId}/automations/describe`, {
      method: "POST",
      body: payload,
    }),

  getAutomation: (workspaceId: string, automationId: string) =>
    request<Automation>(`/workspaces/${workspaceId}/automations/${automationId}`),

  updateAutomation: (
    workspaceId: string,
    automationId: string,
    payload: {
      name?: string;
      description?: string | null;
      template_key?: string;
      goal?: GoalKey;
      channels?: ChannelKey[];
      business_info?: BusinessInfo;
      capabilities?: CapabilityKey[];
      personality?: Personality;
      draft_step?: number;
      mark_ready_for_testing?: boolean;
    }
  ) =>
    request<Automation>(`/workspaces/${workspaceId}/automations/${automationId}`, {
      method: "PATCH",
      body: payload,
    }),

  duplicateAutomation: (workspaceId: string, automationId: string) =>
    request<Automation>(`/workspaces/${workspaceId}/automations/${automationId}/duplicate`, {
      method: "POST",
    }),

  deleteAutomation: (workspaceId: string, automationId: string) =>
    request<{ message: string }>(`/workspaces/${workspaceId}/automations/${automationId}`, {
      method: "DELETE",
    }),

  validateAutomation: (workspaceId: string, automationId: string) =>
    request<WorkflowValidationResponse>(
      `/workspaces/${workspaceId}/automations/${automationId}/validate`,
      { method: "POST" }
    ),

  saveVersion: (workspaceId: string, automationId: string, change_summary: string) =>
    request<AutomationVersion>(
      `/workspaces/${workspaceId}/automations/${automationId}/versions`,
      { method: "POST", body: { change_summary } }
    ),

  listVersions: (workspaceId: string, automationId: string) =>
    request<AutomationVersion[]>(
      `/workspaces/${workspaceId}/automations/${automationId}/versions`
    ),

  pauseAutomation: (workspaceId: string, automationId: string) =>
    request<Automation>(`/workspaces/${workspaceId}/automations/${automationId}/pause`, {
      method: "POST",
    }),

  resumeAutomation: (workspaceId: string, automationId: string) =>
    request<Automation>(`/workspaces/${workspaceId}/automations/${automationId}/resume`, {
      method: "POST",
    }),

  executeRun: (
    workspaceId: string,
    automationId: string,
    payload: {
      message: string;
      channel?: string;
      dedupe_key?: string;
      is_simulation?: boolean;
      conversation_state?: Record<string, unknown>;
    }
  ) =>
    request<WorkflowRunDetail>(`/workspaces/${workspaceId}/automations/${automationId}/runs`, {
      method: "POST",
      body: payload,
    }),

  listRuns: (workspaceId: string, automationId: string, limit = 20) =>
    request<WorkflowRunSummary[]>(
      `/workspaces/${workspaceId}/automations/${automationId}/runs?limit=${limit}`
    ),

  getRunDetail: (workspaceId: string, automationId: string, runId: string) =>
    request<WorkflowRunDetail>(
      `/workspaces/${workspaceId}/automations/${automationId}/runs/${runId}`
    ),

  simulateAutomation: (
    workspaceId: string,
    automationId: string,
    payload: {
      message: string;
      channel?: string;
      customer_name?: string;
      customer_type?: "new" | "returning";
      conversation_state?: Record<string, unknown>;
      order_code?: string;
    }
  ) =>
    request<SimulateResponse>(`/workspaces/${workspaceId}/automations/${automationId}/simulate`, {
      method: "POST",
      body: payload,
    }),

  listLeads: (workspaceId: string, limit = 30) =>
    request<LeadRecord[]>(`/workspaces/${workspaceId}/leads?limit=${limit}`),

  listOrders: (workspaceId: string, limit = 30) =>
    request<OrderRecord[]>(`/workspaces/${workspaceId}/orders?limit=${limit}`),
};
