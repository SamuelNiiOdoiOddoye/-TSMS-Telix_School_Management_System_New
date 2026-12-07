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

export interface StudentRecord {
  id: string;
  external_id: string;
  first_name: string;
  last_name: string;
  status: string;
}

export interface AuditEvent {
  id: string;
  action: string;
  actor: string | null;
  entity_type: string;
  entity_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface SchoolUserDraft {
  email: string;
  first_name: string;
  last_name: string;
  access_category: "school_administrator" | "school_staff";
  official_position: string;
  custom_position?: string;
  password: string;
  permission_profile?: string | null;
}

export interface PermissionProfile {
  id: string;
  name: string;
  access_category: AuthenticatedUser["access_category"];
  permissions: string[];
}

export interface PermissionDelegation {
  id: string;
  delegate: string;
  permission: string;
  scope_type: string;
  valid_from: string;
  expires_at: string;
  approval_status: "pending" | "approved" | "rejected";
  revoked_at: string | null;
}

export type RecordCollection =
  | "students"
  | "teachers"
  | "subjects"
  | "enrollments"
  | "payments"
  | "attendance"
  | "academic-years"
  | "terms"
  | "classes"
  | "assessments"
  | "expenses";

interface ApiError {
  detail?: string;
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
    throw new Error(detail);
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

export async function listStudents(): Promise<StudentRecord[]> {
  return jsonRequest<StudentRecord[]>("/api/v1/records/students/");
}

export async function createStudent(firstName: string, lastName: string, externalId: string): Promise<StudentRecord> {
  const csrfToken = await getCsrfToken();
  return jsonRequest<StudentRecord>("/api/v1/records/students/", {
    method: "POST",
    body: JSON.stringify({ first_name: firstName, last_name: lastName, external_id: externalId }),
  }, csrfToken);
}

export async function listRecords(collection: RecordCollection): Promise<Record<string, unknown>[]> {
  return jsonRequest<Record<string, unknown>[]>(`/api/v1/records/${collection}/`);
}

export async function listAuditEvents(): Promise<AuditEvent[]> {
  return jsonRequest<AuditEvent[]>("/api/v1/records/audit-events/");
}

export async function createSchoolUser(draft: SchoolUserDraft): Promise<AuthenticatedUser> {
  const csrfToken = await getCsrfToken();
  return jsonRequest<AuthenticatedUser>("/api/v1/users/", { method: "POST", body: JSON.stringify(draft) }, csrfToken);
}

export async function listPermissionProfiles(): Promise<PermissionProfile[]> {
  return jsonRequest<PermissionProfile[]>("/api/v1/permission-profiles/");
}

export async function listDelegations(): Promise<PermissionDelegation[]> {
  return jsonRequest<PermissionDelegation[]>("/api/v1/delegations/");
}

export async function decideDelegation(id: string, decision: "approve" | "reject"): Promise<PermissionDelegation> {
  const csrfToken = await getCsrfToken();
  return jsonRequest<PermissionDelegation>(`/api/v1/delegations/${id}/${decision}/`, { method: "POST", body: JSON.stringify({}) }, csrfToken);
}
