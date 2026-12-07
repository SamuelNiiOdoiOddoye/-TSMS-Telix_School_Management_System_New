import { FormEvent, useEffect, useState } from "react";

import { AuditEvent, AuthenticatedUser, createSchoolUser, createStudent, decideDelegation, getCurrentUser, listAuditEvents, listDelegations, listPermissionProfiles, listRecords, listStudents, PermissionDelegation, PermissionProfile, RecordCollection, signIn, signOut, StudentRecord } from "./api";

const categoryLabels: Record<AuthenticatedUser["access_category"], string> = {
  school_administrator: "School Administrator",
  school_staff: "School Staff",
};

export default function App() {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [schoolId, setSchoolId] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [selectedCollection, setSelectedCollection] = useState<RecordCollection>("students");
  const [collectionRecords, setCollectionRecords] = useState<Record<string, unknown>[]>([]);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [externalId, setExternalId] = useState("");
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [loadingAudit, setLoadingAudit] = useState(false);
  const [accountEmail, setAccountEmail] = useState("");
  const [accountFirstName, setAccountFirstName] = useState("");
  const [accountLastName, setAccountLastName] = useState("");
  const [accountCategory, setAccountCategory] = useState<AuthenticatedUser["access_category"]>("school_staff");
  const [accountPosition, setAccountPosition] = useState("teacher");
  const [accountPassword, setAccountPassword] = useState("");
  const [loadingAccount, setLoadingAccount] = useState(false);
  const [permissionProfiles, setPermissionProfiles] = useState<PermissionProfile[]>([]);
  const [accountProfile, setAccountProfile] = useState("");
  const [loadingProfiles, setLoadingProfiles] = useState(false);
  const [delegations, setDelegations] = useState<PermissionDelegation[]>([]);
  const [loadingDelegations, setLoadingDelegations] = useState(false);

  useEffect(() => {
    let active = true;
    getCurrentUser()
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const authenticatedUser = await signIn(schoolId.trim(), email.trim(), password);
      setUser(authenticatedUser);
      setPassword("");
    } catch {
      setError("Unable to sign in. Check your school ID and credentials.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleLogout() {
    setError("");
    try {
      await signOut();
      setUser(null);
    } catch {
      setError("Unable to end this session. Please try again.");
    }
  }

  async function handleLoadStudents() {
    setError("");
    setLoadingStudents(true);
    try {
      setStudents(await listStudents());
    } catch {
      setError("Unable to load students for this school.");
    } finally {
      setLoadingStudents(false);
    }
  }

  async function handleLoadCollection(collection: RecordCollection) {
    setError("");
    setSelectedCollection(collection);
    setLoadingStudents(true);
    try {
      setCollectionRecords(await listRecords(collection));
    } catch {
      setError(`Unable to load ${collection.replace("-", " ")} for this school.`);
    } finally {
      setLoadingStudents(false);
    }
  }

  async function handleCreateStudent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoadingStudents(true);
    try {
      const student = await createStudent(firstName.trim(), lastName.trim(), externalId.trim());
      setStudents((current) => [...current, student]);
      setFirstName("");
      setLastName("");
      setExternalId("");
    } catch {
      setError("Unable to create the student. Check permissions and duplicate IDs.");
    } finally {
      setLoadingStudents(false);
    }
  }

  async function handleLoadAuditEvents() {
    setError("");
    setLoadingAudit(true);
    try {
      setAuditEvents(await listAuditEvents());
    } catch {
      setError("Unable to load the audit trail for this school.");
    } finally {
      setLoadingAudit(false);
    }
  }

  async function handleCreateAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoadingAccount(true);
    try {
      await createSchoolUser({ email: accountEmail.trim(), first_name: accountFirstName.trim(), last_name: accountLastName.trim(), access_category: accountCategory, official_position: accountPosition, password: accountPassword, permission_profile: accountProfile || null });
      setAccountEmail(""); setAccountFirstName(""); setAccountLastName(""); setAccountPassword("");
    } catch {
      setError("Unable to create the account. Check the position, password, and permission profile.");
    } finally {
      setLoadingAccount(false);
    }
  }

  async function handleLoadPermissionProfiles() {
    setError("");
    setLoadingProfiles(true);
    try {
      setPermissionProfiles(await listPermissionProfiles());
    } catch {
      setError("Unable to load permission profiles for this school.");
    } finally {
      setLoadingProfiles(false);
    }
  }

  async function handleLoadDelegations() {
    setError(""); setLoadingDelegations(true);
    try { setDelegations(await listDelegations()); } catch { setError("Unable to load delegation requests."); } finally { setLoadingDelegations(false); }
  }

  async function handleDelegationDecision(id: string, decision: "approve" | "reject") {
    setError("");
    try { const updated = await decideDelegation(id, decision); setDelegations((current) => current.map((item) => item.id === id ? updated : item)); } catch { setError("Unable to update the delegation request."); }
  }

  if (loading) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-950 text-slate-100">
        <p role="status">Loading your school workspace…</p>
      </main>
    );
  }

  if (user) {
    const displayName = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.email;
    return (
      <main className="min-h-screen bg-slate-950 px-6 py-12 text-slate-100">
        <section className="mx-auto max-w-3xl rounded-2xl border border-slate-700 bg-slate-900 p-8 shadow-xl">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">
                Telix School Management
              </p>
              <h1 className="mt-3 text-3xl font-bold">School workspace</h1>
              <p className="mt-2 text-slate-300">{displayName}</p>
            </div>
            <button
              className="rounded-lg border border-slate-600 px-4 py-2 font-semibold hover:bg-slate-800"
              onClick={handleLogout}
              type="button"
            >
              Sign out
            </button>
          </div>
          {error && <p className="mt-6 text-rose-300" role="alert">{error}</p>}
          <dl className="mt-8 grid gap-4 border-t border-slate-700 pt-6 sm:grid-cols-2">
            <div>
              <dt className="text-sm text-slate-400">School ID</dt>
              <dd className="mt-1 break-all font-mono text-sm">{user.school}</dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Application access</dt>
              <dd className="mt-1">{categoryLabels[user.access_category]}</dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Official position</dt>
              <dd className="mt-1">
                {user.official_position === "other" ? user.custom_position : user.official_position}
              </dd>
            </div>
            <div>
              <dt className="text-sm text-slate-400">Permission profile</dt>
              <dd className="mt-1">{user.permissions.length} assigned permissions</dd>
            </div>
          </dl>
          <p className="mt-8 rounded-lg bg-slate-800 p-4 text-sm text-slate-300">
            School records are accessed through the authenticated, tenant-scoped school API.
          </p>
          {user.permissions.includes("accounts.manage") && <section className="mt-6 border-t border-slate-700 pt-6" aria-labelledby="accounts-heading">
            <h2 id="accounts-heading" className="text-xl font-semibold">Create school account</h2>
            <form className="mt-4 grid gap-3 rounded-lg bg-slate-800 p-4 sm:grid-cols-2" onSubmit={handleCreateAccount}>
              <label className="text-sm">Email<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" type="email" value={accountEmail} onChange={(event) => setAccountEmail(event.target.value)} required /></label>
              <label className="text-sm">Access category<select className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={accountCategory} onChange={(event) => setAccountCategory(event.target.value as AuthenticatedUser["access_category"])}><option value="school_staff">School Staff</option><option value="school_administrator">School Administrator</option></select></label>
              <label className="text-sm">First name<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={accountFirstName} onChange={(event) => setAccountFirstName(event.target.value)} /></label>
              <label className="text-sm">Last name<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={accountLastName} onChange={(event) => setAccountLastName(event.target.value)} /></label>
              <label className="text-sm">Official position<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={accountPosition} onChange={(event) => setAccountPosition(event.target.value)} required /></label>
              <label className="text-sm">Temporary password<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" type="password" value={accountPassword} onChange={(event) => setAccountPassword(event.target.value)} required /></label>
              <label className="text-sm sm:col-span-2">Permission profile<select className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={accountProfile} onChange={(event) => setAccountProfile(event.target.value)}><option value="">No profile selected</option>{permissionProfiles.filter((profile) => profile.access_category === accountCategory).map((profile) => <option value={profile.id} key={profile.id}>{profile.name}</option>)}</select></label>
              <button className="rounded border border-slate-600 px-3 py-2 font-semibold sm:col-span-2" disabled={loadingProfiles} onClick={handleLoadPermissionProfiles} type="button">{loadingProfiles ? "Loading profiles…" : "Load permission profiles"}</button>
              <button className="rounded bg-cyan-400 px-3 py-2 font-semibold text-slate-950 sm:col-span-2" disabled={loadingAccount} type="submit">{loadingAccount ? "Creating…" : "Create account"}</button>
            </form>
          </section>}
          {user.permissions.includes("accounts.manage") && <section className="mt-6 border-t border-slate-700 pt-6" aria-labelledby="delegations-heading">
            <div className="flex items-center justify-between gap-4"><h2 id="delegations-heading" className="text-xl font-semibold">Delegation requests</h2><button className="rounded-lg border border-slate-600 px-3 py-2 text-sm font-semibold hover:bg-slate-800" disabled={loadingDelegations} onClick={handleLoadDelegations} type="button">{loadingDelegations ? "Loading…" : "Load delegations"}</button></div>
            {delegations.length > 0 && <ul className="mt-4 divide-y divide-slate-700" aria-label="Delegation requests">{delegations.map((delegation) => <li className="flex flex-wrap items-center justify-between gap-3 py-3" key={delegation.id}><span><span className="font-mono text-sm">{delegation.permission}</span><span className="ml-2 text-sm text-slate-400">{delegation.approval_status}</span></span>{delegation.approval_status === "pending" && <span className="flex gap-2"><button className="rounded border border-emerald-500 px-2 py-1 text-sm" onClick={() => handleDelegationDecision(delegation.id, "approve")} type="button">Approve</button><button className="rounded border border-rose-500 px-2 py-1 text-sm" onClick={() => handleDelegationDecision(delegation.id, "reject")} type="button">Reject</button></span>}</li>)}</ul>}
          </section>}
          <section className="mt-6 border-t border-slate-700 pt-6" aria-labelledby="students-heading">
            <div className="flex items-center justify-between gap-4">
              <h2 id="students-heading" className="text-xl font-semibold">Students</h2>
              <button className="rounded-lg border border-slate-600 px-3 py-2 text-sm font-semibold hover:bg-slate-800 disabled:opacity-60" onClick={handleLoadStudents} type="button" disabled={loadingStudents}>
                {loadingStudents ? "Loading…" : "Load students"}
              </button>
            </div>
            {students.length > 0 ? (
              <ul className="mt-4 divide-y divide-slate-700" aria-label="Student records">
                {students.map((student) => <li className="flex justify-between py-3" key={student.id}><span>{student.first_name} {student.last_name}</span><span className="text-sm text-slate-400">{student.external_id}</span></li>)}
              </ul>
            ) : <p className="mt-4 text-sm text-slate-400">Load the school’s student records when needed.</p>}
            {user.permissions.includes("records.manage") && <form className="mt-6 grid gap-3 rounded-lg bg-slate-800 p-4 sm:grid-cols-3" onSubmit={handleCreateStudent}>
              <label className="text-sm">First name<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={firstName} onChange={(event) => setFirstName(event.target.value)} required /></label>
              <label className="text-sm">Last name<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={lastName} onChange={(event) => setLastName(event.target.value)} required /></label>
              <label className="text-sm">Student ID<input className="mt-1 w-full rounded border border-slate-600 bg-slate-950 px-2 py-2" value={externalId} onChange={(event) => setExternalId(event.target.value)} required /></label>
              <button className="rounded bg-cyan-400 px-3 py-2 font-semibold text-slate-950 sm:col-span-3" disabled={loadingStudents} type="submit">Add student</button>
            </form>}
            <div className="mt-6 flex flex-wrap gap-2" aria-label="School record collections">
              {(["students", "teachers", "subjects", "enrollments", "payments", "attendance", "academic-years", "terms", "classes", "assessments", "expenses"] as RecordCollection[]).map((collection) => (
                <button className={`rounded-lg border px-3 py-2 text-sm ${selectedCollection === collection ? "border-cyan-400 text-cyan-300" : "border-slate-600 text-slate-300"}`} key={collection} onClick={() => handleLoadCollection(collection)} type="button">
                  {collection.replace("-", " ")}
                </button>
              ))}
            </div>
            {collectionRecords.length > 0 && <ul className="mt-4 divide-y divide-slate-700" aria-label={`${selectedCollection} records`}>
              {collectionRecords.map((record) => <li className="py-3" key={String(record.id)}><span className="font-mono text-sm">{String(record.external_id ?? record.id)}</span><span className="ml-3 text-slate-300">{String(record.name ?? record.description ?? record.status ?? "Record")}</span></li>)}
            </ul>}
          </section>
          {user.permissions.includes("school.view") && <section className="mt-6 border-t border-slate-700 pt-6" aria-labelledby="audit-heading">
            <div className="flex items-center justify-between gap-4">
              <h2 id="audit-heading" className="text-xl font-semibold">Audit trail</h2>
              <button className="rounded-lg border border-slate-600 px-3 py-2 text-sm font-semibold hover:bg-slate-800 disabled:opacity-60" onClick={handleLoadAuditEvents} type="button" disabled={loadingAudit}>
                {loadingAudit ? "Loading…" : "Load audit trail"}
              </button>
            </div>
            {auditEvents.length > 0 ? <ul className="mt-4 divide-y divide-slate-700" aria-label="Audit events">
              {auditEvents.map((event) => <li className="py-3" key={event.id}>
                <div className="flex flex-wrap justify-between gap-2"><span className="font-semibold">{event.action}</span><time className="text-sm text-slate-400" dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time></div>
                <p className="mt-1 text-sm text-slate-400">{event.entity_type}{event.entity_id ? ` · ${event.entity_id}` : ""}{event.actor ? ` · by ${event.actor}` : ""}</p>
              </li>)}
            </ul> : <p className="mt-4 text-sm text-slate-400">Load the school’s audit events when needed.</p>}
          </section>}
        </section>
      </main>
    );
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-4 py-10 text-slate-100">
      <section className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-8 shadow-xl">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">
          Telix School Management
        </p>
        <h1 className="mt-3 text-3xl font-bold">Sign in</h1>
        <p className="mt-2 text-sm text-slate-300">
          Use the school ID and account provided by your school administrator.
        </p>
        <form className="mt-8 space-y-5" onSubmit={handleLogin}>
          <label className="block text-sm font-medium" htmlFor="school-id">
            School ID
            <input
              autoComplete="organization"
              className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400"
              id="school-id"
              onChange={(event) => setSchoolId(event.target.value)}
              required
              value={schoolId}
            />
          </label>
          <label className="block text-sm font-medium" htmlFor="email">
            Email
            <input
              autoComplete="username"
              className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400"
              id="email"
              onChange={(event) => setEmail(event.target.value)}
              required
              type="email"
              value={email}
            />
          </label>
          <label className="block text-sm font-medium" htmlFor="password">
            Password
            <input
              autoComplete="current-password"
              className="mt-2 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-base outline-none focus:border-cyan-400"
              id="password"
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />
          </label>
          {error && <p className="text-sm text-rose-300" role="alert">{error}</p>}
          <button
            className="w-full rounded-lg bg-cyan-400 px-4 py-3 font-bold text-slate-950 hover:bg-cyan-300 disabled:cursor-wait disabled:opacity-70"
            disabled={submitting}
            type="submit"
          >
            {submitting ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}
