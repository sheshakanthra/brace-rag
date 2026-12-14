import type { components } from "./types.gen";

type S = components["schemas"];
export type AskResponse = S["AskResponse"];
export type AskRequest = S["AskRequest"];
export type Citation = S["Citation"];
export type EvaluateRequest = S["EvaluateRequest"];
export type EvaluateResponse = S["EvaluateResponse"];
export type SchemeResult = S["SchemeResultOut"];
export type NextQuestion = S["NextQuestion"];
export type FactOut = S["FactOut"];
export type FactsResponse = S["FactsResponse"];
export type MetaResponse = S["MetaResponse"];
export type SourceOut = S["SourceOut"];
export type FeedbackRequest = S["FeedbackRequest"];
export type Verdict = SchemeResult["verdict"];
export type FactValue = string | number | boolean | string[];
export type Facts = Record<string, FactValue>;

/**
 * API base. Prod: "/api" on the same origin (Caddy strips it). Dev: set NEXT_PUBLIC_API_BASE to
 * http://127.0.0.1:8000 (the API allows that origin via CORS_ORIGINS).
 */
export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "/api").replace(/\/$/, "");

/** An RFC 9457 problem from the API, or a network failure (status 0). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly title: string,
    readonly retryAfterS: number | null = null,
    readonly titleLocalized: string | null = null,
  ) {
    super(title);
    this.name = "ApiError";
  }

  /** True for a failure of the network rather than an answer from the API. */
  get offline(): boolean {
    return this.status === 0;
  }
}

type Problem = { title?: string; title_localized?: string };

/** Turn a non-2xx response into an ApiError, reading problem+json when present. */
export async function toApiError(res: Response): Promise<ApiError> {
  let body: Problem = {};
  try {
    body = (await res.json()) as Problem;
  } catch {
    // not JSON: keep the status only
  }
  const retry = Number(res.headers.get("Retry-After"));
  return new ApiError(
    res.status,
    body.title ?? res.statusText,
    Number.isFinite(retry) && retry > 0 ? retry : null,
    body.title_localized ?? null,
  );
}

/** Fetch JSON from the API. Throws ApiError on HTTP errors and on network failure (status 0). */
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
      },
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) throw await toApiError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** POST a JSON body. */
export function apiPost<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  return apiFetch<T>(path, { method: "POST", body: JSON.stringify(body), signal });
}
