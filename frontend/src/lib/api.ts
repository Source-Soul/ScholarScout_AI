import { env } from "@/lib/env";
import type {
  SystemStatusResponse,
  UserProfile,
  UserProfileUpdate,
} from "@/types/api";

const DEFAULT_TIMEOUT_MS = 6000;

export class ApiOfflineError extends Error {
  constructor(message = "Local backend is currently unreachable.") {
    super(message);
    this.name = "ApiOfflineError";
  }
}

async function fetchJson<T>(
  path: string,
  options: RequestInit = {},
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${env.apiBaseUrl}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers ?? {}),
      },
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `API returned HTTP ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // Keep generic HTTP error detail
      }
      throw new Error(detail);
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiOfflineError("Request to the local backend timed out.");
    }
    if (err instanceof TypeError) {
      throw new ApiOfflineError(
        "The local ScholarScout AI backend is offline or unreachable right now.",
      );
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }
}

export function fetchSystemStatus(): Promise<SystemStatusResponse> {
  return fetchJson<SystemStatusResponse>("/api/v1/status");
}

export function fetchMyProfile(accessToken: string): Promise<UserProfile> {
  return fetchJson<UserProfile>("/api/v1/profile/me", {
    method: "GET",
    headers: { Authorization: `Bearer ${accessToken}` },
  });
}

export function updateMyProfile(
  accessToken: string,
  payload: UserProfileUpdate,
): Promise<UserProfile> {
  return fetchJson<UserProfile>("/api/v1/profile/me", {
    method: "PATCH",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify(payload),
  });
}
