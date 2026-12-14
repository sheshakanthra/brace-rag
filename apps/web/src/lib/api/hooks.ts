"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import {
  API_BASE,
  ApiError,
  apiFetch,
  apiPost,
  toApiError,
  type AskRequest,
  type AskResponse,
  type EvaluateRequest,
  type EvaluateResponse,
  type FactsResponse,
  type FeedbackRequest,
  type MetaResponse,
  type SourceOut,
} from "./client";
import { readSse } from "./sse";

export type Lang = "ta" | "en";
export type Stage =
  "understanding" | "retrieving" | "checking_eligibility" | "generating" | "verifying";

/** Versions and runtime features (`features.streaming` decides SSE vs JSON at runtime). */
export function useMeta() {
  return useQuery({
    queryKey: ["meta"],
    queryFn: () => apiFetch<MetaResponse>("/v1/meta"),
    staleTime: 5 * 60_000,
    retry: 1,
  });
}

/** Fact definitions with localized questions. */
export function useFacts(lang: Lang) {
  return useQuery({
    queryKey: ["facts", lang],
    queryFn: () => apiFetch<FactsResponse>(`/v1/facts?lang=${lang}`),
    staleTime: Infinity,
  });
}

/** Engine verdicts and next questions. No LLM is involved. */
export function useEvaluate() {
  return useMutation({
    mutationFn: (body: EvaluateRequest) =>
      apiPost<EvaluateResponse>("/v1/eligibility/evaluate", body),
  });
}

/** One chunk of an official document, for the SourceDrawer. */
export function useSource(chunkId: string | null) {
  return useQuery({
    queryKey: ["source", chunkId],
    queryFn: () => apiFetch<SourceOut>(`/v1/sources/${encodeURIComponent(chunkId ?? "")}`),
    enabled: chunkId !== null,
    staleTime: Infinity,
  });
}

/** Helpful / not helpful. */
export function useFeedback() {
  return useMutation({
    mutationFn: (body: FeedbackRequest) => apiPost<void>("/v1/feedback", body),
  });
}

/**
 * Ask a question. With `streaming`, POST /v1/ask/stream and report each progress stage; a 404 (streaming
 * switched off) or a broken stream falls back to the plain JSON endpoint.
 */
export async function ask(
  body: AskRequest,
  opts: { streaming: boolean; onStage: (stage: Stage) => void; signal?: AbortSignal },
): Promise<AskResponse> {
  if (opts.streaming) {
    const streamed = await askStream(body, opts.onStage, opts.signal);
    if (streamed) return streamed;
  }
  opts.onStage("understanding");
  return apiPost<AskResponse>("/v1/ask", body, opts.signal);
}

/** The SSE path. Returns null when the caller should fall back to JSON. */
async function askStream(
  body: AskRequest,
  onStage: (stage: Stage) => void,
  signal?: AbortSignal,
): Promise<AskResponse | null> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/v1/ask/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (e) {
    if (signal?.aborted) throw e;
    throw new ApiError(0, "network");
  }
  if (res.status === 404) return null;
  if (!res.ok) throw await toApiError(res);
  if (!res.body) return null;
  for await (const ev of readSse(res.body)) {
    if (ev.event === "progress") {
      const { stage } = JSON.parse(ev.data) as { stage: Stage };
      onStage(stage);
    } else if (ev.event === "result") {
      return JSON.parse(ev.data) as AskResponse;
    } else if (ev.event === "error") {
      const p = JSON.parse(ev.data) as {
        status?: number;
        title?: string;
        title_localized?: string;
      };
      throw new ApiError(p.status ?? 500, p.title ?? "error", null, p.title_localized ?? null);
    }
  }
  return null;
}
