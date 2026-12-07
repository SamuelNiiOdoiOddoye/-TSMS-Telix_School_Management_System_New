import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  ApiRequestError,
  ApiRecord,
  AuthenticatedUser,
  createRecord,
  deleteRecord,
  getCollection,
  getCurrentSchool,
  getCurrentUser,
  getStudentStatement,
  signIn,
  signOut,
  updateRecord,
  waitForPendingReads,
} from "./api";

type FeatureId =
  | "dashboard"
  | "school"
  | "staff"
  | "students"
  | "admissions"
  | "academics"
  | "attendance"
  | "assessments"
  | "finance"
  | "documents"
  | "devices"
  | "audit"
  | "backups";

interface ResourceDefinition {
  key: string;
  label: string;
  endpoint?: string;
  school?: boolean;
  fields: Array<[string, string]>;
}

interface FeatureDefinition {
  id: FeatureId;
  label: string;
  description: string;
  permission?: string;
  resources: ResourceDefinition[];
}

const resource = (
  key: string,
  label: string,
  endpoint: string,
  fields: Array<[string, string]>,
): ResourceDefinition => ({ key, label, endpoint, fields });

const features: FeatureDefinition[] = [
  {
    id: "school",
    label: "School & branches",
    description: "School profile, branches, and departments.",
    permission: "school",
    resources: [
      { key: "school", label: "School profile", school: true, fields: [["name", "Name"], ["slug", "School code"], ["id", "School ID"]] },
      resource("configuration", "School settings", "school-configurations", [["legal_name", "Legal name"], ["timezone", "Time zone"], ["currency", "Currency"]]),
      resource("branches", "Branches", "branches", [["name", "Branch"], ["code", "Code"], ["address", "Address"], ["is_active", "Status"]]),
      resource("departments", "Departments", "departments", [["name", "Department"], ["code", "Code"], ["branch", "Branch"], ["is_active", "Status"]]),
    ],
  },
  {
    id: "staff",
    label: "Staff",
    description: "Staff directory and employment status.",
    permission: "staff",
    resources: [
      resource("staff", "Staff members", "staff", [["staff_number", "Staff ID"], ["first_name", "First name"], ["last_name", "Last name"], ["job_title", "Position"], ["email", "Email"], ["employment_status", "Status"]]),
    ],
  },
  {
    id: "students",
    label: "Students",
    description: "Student directory, admissions identity, and current status.",
    permission: "students",
    resources: [
      resource("students", "Students", "students", [["admission_number", "Admission no."], ["first_name", "First name"], ["last_name", "Last name"], ["branch", "Branch"], ["status", "Status"], ["admitted_on", "Admitted"]]),
    ],
  },
  {
    id: "admissions",
    label: "Admissions",
    description: "Applications received by the school.",
    permission: "admissions",
    resources: [
      resource("admissions", "Applications", "admissions", [["application_number", "Application no."], ["applicant_first_name", "First name"], ["applicant_last_name", "Last name"], ["branch", "Branch"], ["applied_on", "Applied"], ["status", "Status"]]),
    ],
  },
  {
    id: "academics",
    label: "Academics",
    description: "Academic years, terms, classes, subjects, teaching assignments, and enrollment.",
    permission: "academics",
    resources: [
      resource("academic-years", "Academic years", "academic-years", [["name", "Academic year"], ["starts_on", "Starts"], ["ends_on", "Ends"], ["is_current", "Current"]]),
      resource("terms", "Terms", "terms", [["name", "Term"], ["academic_year", "Academic year"], ["starts_on", "Starts"], ["ends_on", "Ends"]]),
      resource("classes", "Classes", "classes", [["name", "Class"], ["code", "Code"], ["academic_year", "Academic year"], ["class_teacher", "Class teacher"]]),
      resource("subjects", "Subjects", "subjects", [["name", "Subject"], ["code", "Code"], ["description", "Description"]]),
      resource("teaching-assignments", "Teaching assignments", "teaching-assignments", [["staff", "Staff"], ["class_group", "Class"], ["subject", "Subject"], ["term", "Term"]]),
      resource("enrollments", "Enrollment", "enrollments", [["student", "Student"], ["class_group", "Class"], ["academic_year", "Academic year"], ["enrolled_on", "Enrolled"], ["status", "Status"]]),
    ],
  },
  {
    id: "attendance",
    label: "Attendance",
    description: "Class and subject attendance records.",
    permission: "attendance",
    resources: [
      resource("attendance", "Attendance records", "attendance", [["student", "Student"], ["class_group", "Class"], ["attendance_date", "Date"], ["status", "Status"], ["notes", "Notes"]]),
      resource("subject-attendance", "Subject attendance", "subject-attendance", [["enrollment", "Enrollment"], ["teaching_assignment", "Class & subject"], ["attendance_date", "Date"], ["status", "Status"]]),
    ],
  },
  {
    id: "assessments",
    label: "Assessments & results",
    description: "Assessment schedules and recorded student results.",
    permission: "assessments",
    resources: [
      resource("assessments", "Assessments", "assessments", [["name", "Assessment"], ["term", "Term"], ["class_group", "Class"], ["subject", "Subject"], ["scheduled_on", "Date"], ["maximum_score", "Maximum score"]]),
      resource("assessment-results", "Results", "assessment-results", [["assessment", "Assessment"], ["student", "Student"], ["score", "Score"], ["grade", "Grade"], ["remarks", "Remarks"]]),
    ],
  },
  {
    id: "finance",
    label: "Finance",
    description: "Fee structures, student charges, payments, allocations, and statements.",
    permission: "finance",
    resources: [
      resource("fee-structures", "Fee structures", "fee-structures", [["name", "Fee"], ["academic_year", "Academic year"], ["amount", "Amount"], ["due_on", "Due date"]]),
      resource("student-charges", "Student charges", "student-charges", [["student", "Student"], ["fee_structure", "Fee"], ["description", "Description"], ["amount", "Amount"], ["due_on", "Due date"]]),
      resource("payments", "Payments", "payments", [["receipt_number", "Receipt"], ["student", "Student"], ["amount", "Amount"], ["paid_at", "Date"], ["status", "Status"]]),
      resource("payment-allocations", "Payment allocations", "payment-allocations", [["payment", "Payment"], ["charge", "Charge"], ["amount", "Amount"]]),
      resource("refunds", "Refunds", "refunds", [["refund_number", "Refund no."], ["payment", "Payment"], ["amount", "Amount"], ["refunded_at", "Date"], ["reason", "Reason"]]),
    ],
  },
  {
    id: "documents",
    label: "Documents",
    description: "Secure document metadata. Storage keys are never displayed.",
    permission: "documents",
    resources: [
      resource("documents", "Documents", "documents", [["display_name", "Document"], ["owner_type", "Owner type"], ["owner_id", "Owner ID"], ["classification", "Classification"], ["size_bytes", "Size"]]),
    ],
  },
  {
    id: "devices",
    label: "Devices",
    description: "Registered devices and offline access authorizations.",
    permission: "devices",
    resources: [
      resource("devices", "Registered devices", "devices", [["label", "Device"], ["device_id", "Device ID"], ["owner", "Owner"], ["last_seen_at", "Last active"], ["status", "Status"]]),
      resource("offline-authorizations", "Offline authorizations", "offline-authorizations", [["device", "Device"], ["expires_at", "Expires"], ["scopes", "Scopes"], ["revoked_at", "Revoked"]]),
    ],
  },
  {
    id: "audit",
    label: "Audit log",
    description: "Recent school-scoped activity records.",
    permission: "audit",
    resources: [
      resource("audit-records", "Audit records", "audit-records", [["event_type", "Event"], ["actor", "Actor"], ["object_type", "Record type"], ["object_id", "Record ID"], ["occurred_at", "When"]]),
    ],
  },
  {
    id: "backups",
    label: "Backups",
    description: "Backup metadata and verification status.",
    permission: "backups",
    resources: [
      resource("backups", "Backup records", "backups", [["started_at", "Started"], ["completed_at", "Completed"], ["status", "Status"], ["sha256", "SHA-256"], ["size_bytes", "Size"]]),
    ],
  },
];

const navigation: Array<{ id: FeatureId; label: string; permission?: string }> = [
  { id: "dashboard", label: "Dashboard" },
  ...features.map(({ id, label, permission }) => ({ id, label, permission })),
];

const categoryLabels: Record<AuthenticatedUser["access_category"], string> = {
  school_administrator: "School Administrator",
  school_staff: "School Staff",
};

function canView(user: AuthenticatedUser, permission?: string): boolean {
  return !permission || user.permissions.includes(`${permission}.view`);
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function ResourcePanel({ definition, schoolId }: { definition: ResourceDefinition; schoolId: string }) {
  const [records, setRecords] = useState<ApiRecord[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<ApiRecord | null>(null);
  const [mutationError, setMutationError] = useState("");

  async function loadRecords(signal?: AbortSignal) {
    if (definition.school) {
      const record = await getCurrentSchool(signal);
      return [record];
    }
    return getCollection(definition.endpoint ?? "", signal);
  }

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const stopLoading = () => controller.abort();
    window.addEventListener("telix:session-ending", stopLoading);
    setLoading(true);
    setError("");
    loadRecords(controller.signal)
      .then((result) => {
        if (active) setRecords(result);
      })
      .catch((reason: unknown) => {
        if (active && !controller.signal.aborted) {
          setError(reason instanceof Error ? reason.message : "Unable to load records.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      window.removeEventListener("telix:session-ending", stopLoading);
      controller.abort();
    };
  }, [definition, schoolId]);

  function payloadFromForm(record?: ApiRecord) {
    const payload: Record<string, unknown> = {};
    definition.fields.forEach(([field]) => {
      const value = formValues[field] ?? (record ? String(record[field] ?? "") : "");
      if (!value) return;
      if (field === "is_active") {
        payload[field] = value === "true" || value === "True" || value === "Yes";
        return;
      }
      payload[field] = value;
    });
    return payload;
  }

  async function submitCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!definition.endpoint) return;
    setMutationError("");
    try {
      await createRecord(definition.endpoint, payloadFromForm());
      setShowCreate(false);
      setFormValues({});
      setRecords(await loadRecords());
    } catch (reason) {
      setMutationError(reason instanceof Error ? reason.message : "Unable to create the record.");
    }
  }

  async function submitEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!definition.endpoint || !editing?.id) return;
    setMutationError("");
    try {
      await updateRecord(definition.endpoint, String(editing.id), payloadFromForm(editing));
      setEditing(null);
      setRecords(await loadRecords());
    } catch (reason) {
      setMutationError(reason instanceof Error ? reason.message : "Unable to update the record.");
    }
  }

  async function removeRecord(record: ApiRecord) {
    if (!definition.endpoint || !record.id) return;
    if (!window.confirm("Delete this record?")) return;
    setMutationError("");
    try {
      await deleteRecord(definition.endpoint, String(record.id));
      setRecords(await loadRecords());
    } catch (reason) {
      setMutationError(reason instanceof Error ? reason.message : "Unable to delete the record.");
    }
  }

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <header className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
        <h2 className="font-semibold text-slate-900">{definition.label}</h2>
        <div className="flex items-center gap-3">
          {!loading && !error && <span className="text-sm text-slate-500">{records.length} records</span>}
          {definition.endpoint && !definition.school && (
            <button
              className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white"
              onClick={() => {
                setMutationError("");
                setFormValues({});
                setShowCreate((value) => !value);
                setEditing(null);
              }}
              type="button"
            >
              {showCreate ? "Cancel" : "Add record"}
            </button>
          )}
        </div>
      </header>
      {mutationError && <p className="mx-5 mt-4 text-sm text-rose-700" role="alert">{mutationError}</p>}
      {showCreate && (
        <form className="grid gap-3 border-b border-slate-100 px-5 py-4 sm:grid-cols-2" onSubmit={submitCreate}>
          {definition.fields
            .filter(([field]) => field !== "id")
            .map(([field, label]) => (
              <label className="text-sm font-medium text-slate-700" key={field}>
                {label}
                <input
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  onChange={(event) => setFormValues((values) => ({ ...values, [field]: event.target.value }))}
                  value={formValues[field] ?? ""}
                />
              </label>
            ))}
          <button className="w-fit rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white" type="submit">
            Create
          </button>
        </form>
      )}
      {editing && (
        <form className="grid gap-3 border-b border-slate-100 px-5 py-4 sm:grid-cols-2" onSubmit={submitEdit}>
          {definition.fields
            .filter(([field]) => field !== "id")
            .map(([field, label]) => (
              <label className="text-sm font-medium text-slate-700" key={field}>
                {label}
                <input
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  onChange={(event) => setFormValues((values) => ({ ...values, [field]: event.target.value }))}
                  value={formValues[field] ?? ""}
                />
              </label>
            ))}
          <div className="flex gap-2">
            <button className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white" type="submit">Save</button>
            <button className="rounded-lg border border-slate-300 px-4 py-2 text-sm" onClick={() => { setEditing(null); setFormValues({}); }} type="button">Cancel</button>
          </div>
        </form>
      )}
      {loading ? (
        <p className="px-5 py-8 text-sm text-slate-500" role="status">Loading {definition.label.toLowerCase()}…</p>
      ) : error ? (
        <p className="px-5 py-8 text-sm text-rose-700" role="alert">{error}</p>
      ) : records.length === 0 ? (
        <p className="px-5 py-8 text-sm text-slate-500">No {definition.label.toLowerCase()} to show yet.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                {definition.fields.map(([, label]) => <th className="whitespace-nowrap px-5 py-3 font-semibold" key={label}>{label}</th>)}
                {definition.endpoint && !definition.school && <th className="px-5 py-3 font-semibold">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.map((record, index) => (
                <tr className="hover:bg-slate-50" key={String(record.id ?? index)}>
                  {definition.fields.map(([field]) => (
                    <td className="max-w-64 px-5 py-3 text-slate-700" key={field}>{displayValue(record[field])}</td>
                  ))}
                  {definition.endpoint && !definition.school && (
                    <td className="whitespace-nowrap px-5 py-3">
                      <button
                        className="mr-3 text-sm font-semibold text-indigo-700"
                        onClick={() => {
                          const values: Record<string, string> = {};
                          definition.fields.forEach(([field]) => {
                            values[field] = String(record[field] ?? "");
                          });
                          setFormValues(values);
                          setEditing(record);
                          setShowCreate(false);
                          setMutationError("");
                        }}
                        type="button"
                      >
                        Edit
                      </button>
                      <button
                        className="text-sm font-semibold text-rose-700"
                        onClick={() => void removeRecord(record)}
                        type="button"
                      >
                        Delete
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function StatementLookup() {
  const [studentId, setStudentId] = useState("");
  const [statement, setStatement] = useState<ApiRecord | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadStatement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setStatement(null);
    try {
      setStatement(await getStudentStatement(studentId.trim()));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load the statement.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="font-semibold text-slate-900">Student statement</h2>
      <p className="mt-1 text-sm text-slate-500">Look up a statement using the student record ID.</p>
      <form className="mt-4 flex flex-col gap-3 sm:flex-row" onSubmit={loadStatement}>
        <label className="sr-only" htmlFor="statement-student-id">Student record ID</label>
        <input
          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          id="statement-student-id"
          onChange={(event) => setStudentId(event.target.value)}
          placeholder="Student UUID"
          required
          value={studentId}
        />
        <button className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60" disabled={loading} type="submit">
          {loading ? "Loading…" : "View statement"}
        </button>
      </form>
      {error && <p className="mt-3 text-sm text-rose-700" role="alert">{error}</p>}
      {statement && (
        <dl className="mt-5 grid gap-3 border-t border-slate-100 pt-4 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(statement).filter(([key]) => key !== "charges").map(([key, value]) => (
            <div key={key}>
              <dt className="text-xs uppercase tracking-wide text-slate-500">{key.replaceAll("_", " ")}</dt>
              <dd className="mt-1 break-all font-medium text-slate-800">{displayValue(value)}</dd>
            </div>
          ))}
          {Array.isArray(statement.charges) && (
            <div className="sm:col-span-2 lg:col-span-3">
              <dt className="text-xs uppercase tracking-wide text-slate-500">Charges</dt>
              <dd className="mt-2 overflow-x-auto text-sm text-slate-700">
                <pre className="whitespace-pre-wrap rounded-lg bg-slate-50 p-3">{JSON.stringify(statement.charges, null, 2)}</pre>
              </dd>
            </div>
          )}
        </dl>
      )}
    </section>
  );
}

function FeaturePage({ feature, schoolId }: { feature: FeatureDefinition; schoolId: string }) {
  const [query, setQuery] = useState("");
  const visibleResources = useMemo(
    () => feature.resources.filter((item) => `${item.label} ${item.endpoint ?? ""}`.toLowerCase().includes(query.toLowerCase())),
    [feature.resources, query],
  );
  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-medium text-indigo-600">School operations</p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-950">{feature.label}</h1>
          <p className="mt-1 text-sm text-slate-500">{feature.description}</p>
        </div>
        <label className="w-full sm:max-w-xs">
          <span className="sr-only">Filter sections</span>
          <input
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter sections"
            type="search"
            value={query}
          />
        </label>
      </div>
      {visibleResources.map((item) => (
        <ResourcePanel definition={item} key={item.key} schoolId={schoolId} />
      ))}
      {visibleResources.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">No sections match that filter.</p>}
      {feature.id === "finance" && <StatementLookup />}
    </div>
  );
}

interface Metric {
  label: string;
  permission: string;
  endpoint: string;
}

const dashboardMetrics: Metric[] = [
  { label: "Students", permission: "students", endpoint: "students" },
  { label: "Staff", permission: "staff", endpoint: "staff" },
  { label: "Admissions", permission: "admissions", endpoint: "admissions" },
  { label: "Attendance entries", permission: "attendance", endpoint: "attendance" },
  { label: "Assessments", permission: "assessments", endpoint: "assessments" },
  { label: "Payments", permission: "finance", endpoint: "payments" },
];

function Dashboard({ user, navigate }: { user: AuthenticatedUser; navigate: (id: FeatureId) => void }) {
  const [metrics, setMetrics] = useState<Array<{ label: string; count?: number; error?: string }>>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const stopLoading = () => controller.abort();
    window.addEventListener("telix:session-ending", stopLoading);
    const available = dashboardMetrics.filter((item) => canView(user, item.permission));
    setLoading(true);
    Promise.all(available.map(async (item) => {
      try {
        const records = await getCollection(item.endpoint, controller.signal);
        return { label: item.label, count: records.length };
      } catch (reason) {
        return { label: item.label, error: reason instanceof Error ? reason.message : "Unable to load." };
      }
    })).then((result) => {
      if (active) setMetrics(result);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => {
      active = false;
      window.removeEventListener("telix:session-ending", stopLoading);
      controller.abort();
    };
  }, [user]);

  const firstName = user.first_name || user.email;
  return (
    <div className="space-y-7">
      <div>
        <p className="text-sm font-medium text-indigo-600">Your school at a glance</p>
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-950">Welcome, {firstName}</h1>
        <p className="mt-1 text-sm text-slate-500">Live summaries are limited to the data your account can view.</p>
      </div>
      <section aria-label="School overview" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((metric) => (
          <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" key={metric.label}>
            <p className="text-sm font-medium text-slate-500">{metric.label}</p>
            {loading ? <p className="mt-3 text-sm text-slate-400" role="status">Loading…</p> :
              metric.error ? <p className="mt-3 text-sm text-rose-700" role="alert">{metric.error}</p> :
                <p className="mt-2 text-3xl font-bold text-slate-950">{metric.count}</p>}
          </article>
        ))}
        {!loading && metrics.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 p-6 text-sm text-slate-500 sm:col-span-2 xl:col-span-4">No summary metrics are available for your permissions. Use the navigation to open an authorized area.</p>}
      </section>
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-slate-900">Quick access</h2>
        <p className="mt-1 text-sm text-slate-500">Choose a workspace from the navigation to browse live school records.</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {navigation.filter((item) => item.id !== "dashboard" && canView(user, item.permission)).slice(0, 6).map((item) => (
            <a className="rounded-full bg-indigo-50 px-3 py-1.5 text-sm font-medium text-indigo-700 hover:bg-indigo-100" href={`/${item.id}`} key={item.id} onClick={(event) => { event.preventDefault(); navigate(item.id); }}>
              {item.label}
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [schoolId, setSchoolId] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [pathname, setPathname] = useState(window.location.pathname);

  useEffect(() => {
    let active = true;
    getCurrentUser()
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch((reason: unknown) => {
        if (active) {
          setUser(null);
          if (!(reason instanceof ApiRequestError) || reason.status >= 500) {
            setError("We couldn't check your session. You can still try signing in.");
          }
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const syncPath = () => setPathname(window.location.pathname);
    const expireSession = () => {
      setUser(null);
      setPassword("");
      setError("Your session has expired. Please sign in again.");
    };
    window.addEventListener("popstate", syncPath);
    window.addEventListener("telix:session-expired", expireSession);
    return () => {
      window.removeEventListener("popstate", syncPath);
      window.removeEventListener("telix:session-expired", expireSession);
    };
  }, []);

  function navigate(id: FeatureId) {
    if (signingOut) return;
    const target = id === "dashboard" ? "/" : `/${id}`;
    window.history.pushState({}, "", target);
    setPathname(target);
  }

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const authenticatedUser = await signIn(schoolId.trim(), email.trim(), password);
      setUser(authenticatedUser);
      setPassword("");
      navigate("dashboard");
    } catch {
      setError("Unable to sign in. Check your school ID and credentials.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleLogout() {
    setError("");
    setSigningOut(true);
    try {
      await waitForPendingReads();
      window.dispatchEvent(new Event("telix:session-ending"));
      await signOut();
      setUser(null);
      setPassword("");
      navigate("dashboard");
    } catch {
      setError("Unable to end this session. Please try again.");
    } finally {
      setSigningOut(false);
    }
  }

  if (loading) {
    return <main className="grid min-h-screen place-items-center bg-slate-50 text-slate-700"><p role="status">Loading your school workspace…</p></main>;
  }

  if (!user) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-950 px-4 py-10 text-slate-100">
        <section className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-8 shadow-xl">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">Telix School Management</p>
          <h1 className="mt-3 text-3xl font-bold">Sign in</h1>
          <p className="mt-2 text-sm text-slate-300">Use the school ID and account provided by your school administrator.</p>
          <form className="mt-8 space-y-5" onSubmit={handleLogin}>
            <label className="block text-sm font-medium" htmlFor="school-id">School ID
              <input autoComplete="organization" className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400" id="school-id" onChange={(event) => setSchoolId(event.target.value)} required value={schoolId} />
            </label>
            <label className="block text-sm font-medium" htmlFor="email">Email
              <input autoComplete="username" className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400" id="email" onChange={(event) => setEmail(event.target.value)} required type="email" value={email} />
            </label>
            <label className="block text-sm font-medium" htmlFor="password">Password
              <input autoComplete="current-password" className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400" id="password" onChange={(event) => setPassword(event.target.value)} required type="password" value={password} />
            </label>
            {error && <p className="text-sm text-rose-300" role="alert">{error}</p>}
            <button className="w-full rounded-lg bg-cyan-400 px-4 py-3 font-bold text-slate-950 hover:bg-cyan-300 disabled:cursor-wait disabled:opacity-70" disabled={submitting} type="submit">
              {submitting ? "Signing in…" : "Sign in"}
            </button>
          </form>
        </section>
      </main>
    );
  }

  const routeId = pathname.replace(/^\/+|\/+$/g, "");
  const selected = navigation.find((item) => item.id === routeId) ??
    (routeId === "" ? navigation[0] : undefined);
  const authorized = selected && canView(user, selected.permission);
  const feature = features.find((item) => item.id === selected?.id);
  const displayName = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.email;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
        <button className="flex items-center gap-2 text-left" onClick={() => navigate("dashboard")} type="button">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-indigo-600 text-sm font-bold text-white">T</span>
          <span className="hidden font-bold tracking-tight text-slate-900 sm:inline">Telix <span className="font-medium text-slate-500">School</span></span>
        </button>
        <div className="flex items-center gap-3">
          <div className="hidden text-right sm:block">
            <p className="text-sm font-semibold text-slate-800">{displayName}</p>
            <p className="text-xs text-slate-500">{categoryLabels[user.access_category]}</p>
          </div>
          <button className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60" disabled={signingOut} onClick={handleLogout} type="button">
            {signingOut ? "Signing out…" : "Sign out"}
          </button>
        </div>
      </header>
      <div className="mx-auto flex max-w-[1600px]">
        <aside aria-label="Main navigation" className="sticky top-16 hidden h-[calc(100vh-4rem)] w-64 shrink-0 border-r border-slate-200 bg-white px-3 py-5 md:block">
          <p className="px-3 pb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">Workspace</p>
          <nav className="space-y-1">
            {navigation.filter((item) => canView(user, item.permission)).map((item) => {
              const isActive = selected?.id === item.id;
              return <button aria-current={isActive ? "page" : undefined} className={`flex w-full items-center rounded-lg px-3 py-2.5 text-left text-sm font-medium ${isActive ? "bg-indigo-50 text-indigo-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`} key={item.id} onClick={() => navigate(item.id)} type="button">{item.label}</button>;
            })}
          </nav>
          <div className="absolute inset-x-3 bottom-4 rounded-xl bg-slate-50 p-3">
            <p className="text-xs font-medium text-slate-500">School scope</p>
            <p className="mt-1 break-all font-mono text-xs text-slate-700">{user.school}</p>
          </div>
        </aside>
        <main className="min-w-0 flex-1 p-4 pb-24 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-6xl">
            <nav aria-label="Mobile navigation" className="mb-5 flex gap-2 overflow-x-auto pb-2 md:hidden">
              {navigation.filter((item) => canView(user, item.permission)).map((item) => (
                <button className={`whitespace-nowrap rounded-full px-3 py-2 text-sm font-medium ${selected?.id === item.id ? "bg-indigo-600 text-white" : "bg-white text-slate-600 shadow-sm"}`} key={item.id} onClick={() => navigate(item.id)} type="button">{item.label}</button>
              ))}
            </nav>
            {error && <p className="mb-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700" role="alert">{error}</p>}
            {!selected || !authorized ? (
              <section className="rounded-2xl border border-slate-200 bg-white p-8 text-center">
                <h1 className="text-xl font-bold text-slate-900">Page unavailable</h1>
                <p className="mt-2 text-sm text-slate-500">This page is not available to your account.</p>
                <button className="mt-5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white" onClick={() => navigate("dashboard")} type="button">Return to dashboard</button>
              </section>
            ) : selected.id === "dashboard" ? <Dashboard navigate={navigate} user={user} /> :
              feature ? <FeaturePage feature={feature} schoolId={user.school} /> : null}
          </div>
        </main>
      </div>
    </div>
  );
}
