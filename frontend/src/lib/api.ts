"use client";

import { getToken, clearAuth } from "./auth";
import type {
  TokenResponse,
  LoginCredentials,
  RegisterData,
  ScoreResponse,
  RewriteResponse,
  ResumeRecord,
  ResumeListResponse,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

// --- Fetch helper ---
async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  // Don't set Content-Type for FormData (browser sets boundary automatically)
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    clearAuth();
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  // Handle PDF responses
  if (response.headers.get("content-type")?.includes("application/pdf")) {
    return (await response.blob()) as unknown as T;
  }

  return response.json();
}

// --- Auth API ---
export async function login(credentials: LoginCredentials): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function register(data: RegisterData): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// --- Score API ---
export async function scoreResume(
  file: File,
  jobDescription: string,
  jobTitle?: string
): Promise<ScoreResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("job_description", jobDescription);
  if (jobTitle) formData.append("job_title", jobTitle);

  return apiFetch<ScoreResponse>("/score", {
    method: "POST",
    body: formData,
  });
}

// --- Rewrite API ---
export async function rewriteResume(
  file: File,
  jobDescription: string,
  jobTitle?: string,
  resumeId?: number
): Promise<RewriteResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("job_description", jobDescription);
  if (jobTitle) formData.append("job_title", jobTitle);
  if (resumeId) formData.append("resume_id", resumeId.toString());

  return apiFetch<RewriteResponse>("/rewrite", {
    method: "POST",
    body: formData,
  });
}

// --- Report API ---
export async function getReport(resumeId: number): Promise<ResumeRecord> {
  return apiFetch<ResumeRecord>(`/report/${resumeId}`);
}

export async function downloadReportPdf(resumeId: number): Promise<Blob> {
  return apiFetch<Blob>(`/report/${resumeId}/pdf`);
}

export async function getResumeHistory(
  page: number = 1,
  perPage: number = 10
): Promise<ResumeListResponse> {
  return apiFetch<ResumeListResponse>(`/report/?page=${page}&per_page=${perPage}`);
}
