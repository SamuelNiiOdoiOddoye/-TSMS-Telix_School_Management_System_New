export interface AuthenticatedUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  school: string;
  access_category: "school_administrator" | "school_staff";
  official_position: string;
  custom_position: string;
  permission_profile: string | null;
  permissions: string[];
}

export type ApiRecord = Record<string, unknown>;

interface ApiError {
  detail?: string;
}

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

const SESSION_EXPIRED_EVENT = "telix:session-expired";
let pendingReads = 0;
const pendingReadWaiters: Array<() => void> = [];

function trackRead<T>(request: () => Promise<T>): Promise<T> {
  pendingReads += 1;
  return request().finally(() => {
    pendingReads -= 1;
    if (pendingReads === 0) {
      pendingReadWaiters.splice(0).forEach((resolve) => resolve());
    }
  });
}

export function waitForPendingReads(): Promise<void> {
  if (pendingReads === 0) return Promise.resolve();
  return new Promise((resolve) => pendingReadWaiters.push(resolve));
}

async function checkSessionExpiry(): Promise<void> {
  try {
    const response = await fetch("/api/v1/auth/me/", { credentials: "include" });
    if (response.status === 401 || response.status === 403) {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    }
  } catch {
    // A network failure is not proof that the user's session has expired.
  }
}

async function getCsrfToken(): Promise<string> {
  const response = await fetch("/api/v1/auth/csrf/", {
    credentials: "include",
  });
  if (!response.ok) {
    throw new Error("Unable to start a secure session. Please try again.");
  }
  const body = (await response.json()) as { csrfToken: string };
  return body.csrfToken;
}

async function jsonRequest<T>(
  path: string,
  init: RequestInit = {},
  csrfToken?: string,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (csrfToken) {
    headers.set("X-CSRFToken", csrfToken);
  }
  const response = await fetch(path, {
    ...init,
    headers,
    credentials: "include",
  });
  if (!response.ok) {
    let detail = "The request could not be completed.";
    try {
      const body = (await response.json()) as ApiError;
      if (body.detail && response.status < 500) {
        detail = body.detail;
      }
    } catch {
      // Do not leak infrastructure responses or HTML error pages to the UI.
    }
    if (response.status === 401) {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    } else if (
      response.status === 403 &&
      !path.startsWith("/api/v1/auth/")
    ) {
      void checkSessionExpiry();
    }
    throw new ApiRequestError(detail, response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function getCurrentUser(): Promise<AuthenticatedUser> {
  const result = await jsonRequest<{ user: AuthenticatedUser }>("/api/v1/auth/me/");
  return result.user;
}

export async function signIn(
  schoolId: string,
  email: string,
  password: string,
): Promise<AuthenticatedUser> {
  const csrfToken = await getCsrfToken();
  const result = await jsonRequest<{ user: AuthenticatedUser }>(
    "/api/v1/auth/login/",
    {
      method: "POST",
      body: JSON.stringify({ school_id: schoolId, email, password }),
    },
    csrfToken,
  );
  return result.user;
}

export async function signOut(): Promise<void> {
  const csrfToken = await getCsrfToken();
  await jsonRequest<void>(
    "/api/v1/auth/logout/",
    { method: "POST", body: JSON.stringify({}) },
    csrfToken,
  );
}

export async function createRecord(
  endpoint: string,
  payload: Record<string, unknown>,
): Promise<ApiRecord> {
  const csrfToken = await getCsrfToken();
  return jsonRequest<ApiRecord>(
    `/api/v1/${endpoint}/`,
    { method: "POST", body: JSON.stringify(payload) },
    csrfToken,
  );
}

export async function updateRecord(
  endpoint: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<ApiRecord> {
  const csrfToken = await getCsrfToken();
  return jsonRequest<ApiRecord>(
    `/api/v1/${endpoint}/${id}/`,
    { method: "PATCH", body: JSON.stringify(payload) },
    csrfToken,
  );
}

export async function deleteRecord(endpoint: string, id: string): Promise<void> {
  const csrfToken = await getCsrfToken();
  await jsonRequest<void>(
    `/api/v1/${endpoint}/${id}/`,
    { method: "DELETE" },
    csrfToken,
  );
}

export async function getCollection(
  endpoint: string,
  signal?: AbortSignal,
): Promise<ApiRecord[]> {
  return trackRead(async () => {
    const result = await jsonRequest<ApiRecord[] | { results: ApiRecord[] }>(
      `/api/v1/${endpoint}/`,
      { signal },
    );
    return Array.isArray(result) ? result : result.results;
  });
}

export async function getCurrentSchool(signal?: AbortSignal): Promise<ApiRecord> {
  return trackRead(() => jsonRequest<ApiRecord>("/api/v1/school/current/", { signal }));
}

export async function getStudentStatement(
  studentId: string,
  signal?: AbortSignal,
): Promise<ApiRecord> {
  return trackRead(() =>
    jsonRequest<ApiRecord>(
      `/api/v1/finance/statements/?student_id=${encodeURIComponent(studentId)}`,
      { signal },
    ),
  );
}

export function isSessionExpiredEvent(event: Event): boolean {
  return event.type === SESSION_EXPIRED_EVENT;
}
