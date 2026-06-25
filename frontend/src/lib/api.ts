// Typed client for the She'll Be Hired API. The browser talks ONLY to this
// surface — never directly to the DB or AI providers (ADR-0002).

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const PREFIX = "/api/v1";
const TOKEN_KEY = "shbh_access_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}
export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${BASE}${PREFIX}${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? body.error?.message ?? detail;
    } catch {
      /* non-JSON */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : "Request failed");
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

// --- Types (mirror the backend Pydantic schemas) ---
export interface TokenPair { access_token: string; refresh_token: string; token_type: string; }
export interface User { id: string; email: string; is_verified: boolean; full_name: string | null; }
export interface Credits { balance: number; reserved: number; available: number; monthly_allowance: number; }
export interface Profile { full_name: string | null; headline: string | null; location: string | null; phone: string | null; links: Record<string, string>; summary: string | null; }
export interface Resume { id: string; filename: string; parse_status: string; parsed_payload: Record<string, unknown> | null; }
export interface Experience {
  id: string; role_title: string; company: string | null; location: string | null;
  start_date: string | null; end_date: string | null; is_current: boolean;
  industry: string | null; summary: string | null; verification_status: string;
}
export interface Template { id: string; key: string; name: string; category: string; description: string | null; }
export interface JobDescription { id: string; title: string | null; company: string | null; analysis: Record<string, any> | null; analysis_status: string; }
export interface Generation { id: string; doc_type: string; status: string; ats_score: number | null; strategy: Record<string, any> | null; storage_key_pdf: string | null; current_version_id: string | null; }
export interface VersionContent { id: string; version_no: number; created_by: string; change_summary: string | null; content: Record<string, any>; }
export interface VersionSummary { id: string; version_no: number; created_by: string; change_summary: string | null; }
export interface ChatEditResult { change_summary: string; new_info_detected: boolean; new_info_prompt: string | null; version_no: number; content: Record<string, any>; }

// --- Endpoints ---
export const api = {
  register: (email: string, password: string, full_name?: string) =>
    request<TokenPair>("/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name }) }),
  login: (email: string, password: string) =>
    request<TokenPair>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => request<User>("/auth/me"),

  getProfile: () => request<Profile>("/profile"),
  updateProfile: (patch: Partial<Profile>) => request<Profile>("/profile", { method: "PATCH", body: JSON.stringify(patch) }),

  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<Resume>("/resumes", { method: "POST", body: fd });
  },

  listExperiences: () => request<Experience[]>("/experiences"),
  createExperience: (e: Partial<Experience>) => request<Experience>("/experiences", { method: "POST", body: JSON.stringify(e) }),
  confirmExperience: (id: string) => request<Experience>(`/experiences/${id}/confirm`, { method: "POST" }),
  deleteExperience: (id: string) => request<void>(`/experiences/${id}`, { method: "DELETE" }),

  credits: () => request<Credits>("/billing/credits"),
  templates: () => request<Template[]>("/templates"),

  createJob: (raw_text: string, company?: string, title?: string) =>
    request<JobDescription>("/job-descriptions", { method: "POST", body: JSON.stringify({ raw_text, company, title }) }),
  listJobs: () => request<JobDescription[]>("/job-descriptions"),

  generate: (job_description_id: string, template_key: string, include_cover_letter = true) =>
    request<Generation>("/generations", { method: "POST", body: JSON.stringify({ job_description_id, template_key, include_cover_letter }) }),
  listGenerations: () => request<Generation[]>("/generations"),
  getGeneration: (id: string) => request<Generation>(`/generations/${id}`),
  currentVersion: (id: string) => request<VersionContent>(`/generations/${id}/versions/current`),
  listVersions: (id: string) => request<VersionSummary[]>(`/generations/${id}/versions`),
  chatEdit: (id: string, instruction: string) =>
    request<ChatEditResult>(`/generations/${id}/chat`, { method: "POST", body: JSON.stringify({ instruction }) }),
};
