import type {
  AdminSubmissionDetail,
  AdminSubmissionSummary,
  Bootstrap,
  GateForgeFile,
  ProblemSummary,
  ProblemTests,
  Submission,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function getBootstrap(): Promise<Bootstrap> {
  return request<Bootstrap>("/api/bootstrap");
}

export async function getProblemBootstrap(problemId: string): Promise<Bootstrap> {
  return request<Bootstrap>(`/api/problems/${problemId}/bootstrap`);
}

export async function getProblems() {
  return request<{ problems: ProblemSummary[] }>("/api/problems");
}

export async function submitEditor(files: GateForgeFile[], mode: "dry-run" | "real", problemId?: string) {
  return request<Submission>("/api/submissions/editor", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ files, mode, problem_id: problemId })
  });
}

export async function uploadZip(file: File, mode: "dry-run" | "real", problemId?: string) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("mode", mode);
  if (problemId) formData.append("problem_id", problemId);
  return request<Submission>("/api/submissions/upload", {
    method: "POST",
    body: formData
  });
}

export async function getSubmission(id: string) {
  return request<Submission>(`/api/submissions/${id}`);
}

export function artifactUrl(path: string) {
  return `${API_URL}${path}`;
}

export async function getAdminSubmissions() {
  return request<{ submissions: AdminSubmissionSummary[] }>("/api/admin/submissions");
}

export async function getAdminSubmission(id: string) {
  return request<AdminSubmissionDetail>(`/api/admin/submissions/${id}`);
}

export async function getProblemTests(problemId: string) {
  return request<ProblemTests>(`/api/admin/problems/${problemId}/tests`);
}

export async function saveProblemTests(problemId: string, tests: Pick<ProblemTests, "public_tests" | "hidden_tests">) {
  return request<ProblemTests>(`/api/admin/problems/${problemId}/tests`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(tests),
  });
}
