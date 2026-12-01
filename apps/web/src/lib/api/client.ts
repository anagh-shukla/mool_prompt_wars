import type { components } from "./schema";

export type UserInfo = components["schemas"]["UserInfoResponse"];
export type IssuesListResponse = components["schemas"]["IssuesListResponse"];
export type IssueDetailResponse = components["schemas"]["IssueDetailResponse"];
export type FeedbackRequest = components["schemas"]["FeedbackRequest"];
export type FeedbackResponse = components["schemas"]["FeedbackResponse"];
export type InterventionItem = components["schemas"]["InterventionItem"];
export type InterventionCreateRequest = components["schemas"]["InterventionCreateRequest"];
export type InterventionImpactResponse = components["schemas"]["InterventionImpactResponse"];
export type AuditLogItem = components["schemas"]["AuditLogItem"];

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/v1";

function getCsrfCookie(): string {
  if (typeof document === "undefined") return "";
  const match = document.cookie.match(/(?:^|;\s*)mool_csrf=([^;]+)/);
  return match?.[1] ? decodeURIComponent(match[1]) : "";
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? "GET").toUpperCase();
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  if (method !== "GET" && method !== "HEAD") {
    const csrf = getCsrfCookie();
    if (csrf) {
      headers.set("X-CSRF-Token", csrf);
    }
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: "include",
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return (await res.json()) as T;
}

export const moolApi = {
  me: () => apiFetch<UserInfo>("/auth/me"),
  login: (username: string, password: string) =>
    apiFetch<UserInfo>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  logout: () => apiFetch<{ status: string }>("/auth/logout", { method: "POST" }),
  listIssues: (params: { department?: string; district?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params.department) qs.set("department", params.department);
    if (params.district) qs.set("district", params.district);
    if (params.search) qs.set("search", params.search);
    const q = qs.toString();
    return apiFetch<IssuesListResponse>(`/issues${q ? `?${q}` : ""}`);
  },
  getIssue: (id: string) => apiFetch<IssueDetailResponse>(`/issues/${encodeURIComponent(id)}`),
  submitFeedback: (id: string, body: FeedbackRequest) =>
    apiFetch<FeedbackResponse>(`/issues/${encodeURIComponent(id)}/feedback`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listInterventions: () => apiFetch<InterventionItem[]>("/interventions"),
  createIntervention: (body: InterventionCreateRequest) =>
    apiFetch<InterventionItem>("/interventions", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getInterventionImpact: (id: string) =>
    apiFetch<InterventionImpactResponse>(`/interventions/${encodeURIComponent(id)}/impact`),
  listAudit: () => apiFetch<AuditLogItem[]>("/audit"),
  adminOverview: () => apiFetch<Record<string, unknown>>("/admin/overview"),
};
