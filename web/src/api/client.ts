import type {
  ApiFailure,
  Example,
  Issue,
  Verification,
  VerifyRequest,
} from "./contracts";

export class ApiError extends Error {
  readonly issue: Issue;

  constructor(issue: Issue) {
    super(issue.message);
    this.issue = issue;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (response.ok) return response.json();
  const body: ApiFailure | null = await response.json().catch(() => null);
  const detail = body?.detail;
  if (Array.isArray(detail) && detail[0]) {
    throw new ApiError({
      message: detail[0].msg.replace(/^Value error, /, ""),
    });
  }
  throw new ApiError(
    detail && !Array.isArray(detail) && typeof detail.message === "string"
      ? detail
      : { message: `Сервер вернул ошибку HTTP ${response.status}.` },
  );
}

export function getExamples(signal: AbortSignal) {
  return request<Example[]>("/api/examples", { signal });
}

export function verify(requestBody: VerifyRequest) {
  return request<Verification>("/api/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(requestBody),
  });
}
