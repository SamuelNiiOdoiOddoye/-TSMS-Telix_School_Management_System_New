# School User Guide — Current Desktop Application

## 1. Before you begin

This guide applies to the current local desktop application. You need an account created by the school's authorized administrator and access to the computer where TSMS is installed. The application is not a web portal and does not support signing in from another computer over a school network.

## 2. Sign in and sign out

1. Launch TSMS using the shortcut or approved command supplied by the administrator.
2. Enter your account email and password.
3. Your permissions are determined by the role assigned to your account; there is no role selector on the login screen.
4. Use **Log out** when finished, especially on a shared computer.
5. Close the application after logging out.

If login fails, check the email spelling and ask the administrator to confirm that the account is active. Do not send your password to anyone.

## 3. Work within your role

The current application has five fixed roles:

- **Super Admin:** full local application access and account administration.
- **Admin:** school operations and limited account administration.
- **Teacher:** permitted student, academic, assessment, attendance, and teaching reports.
- **Finance Officer:** permitted finance workflows and finance reports.
- **Student:** only the records linked to that student's account.

Tabs and records vary by role. If a workflow is unavailable, do not try to bypass the restriction; contact the school's administrator.

## 3A. Target account terminology — not yet implemented

The future school platform will show two distinct pieces of account information:

- **Application access category:** School Administrator or School Staff. This tells the system which permission set or configurable access profile applies.
- **Official school position:** the person's role/title within the school, such as Head of Academics, Headteacher/Principal, Mathematics Teacher, School Nurse, Librarian, or Finance Officer.

For example, a person may sign in under the **School Administrator** access category while their official school position is **Head of Academics**. These are not competing roles: one describes system access and the other describes the person's job. The position title alone does not grant permissions. The current desktop application still uses the fixed roles listed above; this target model is not available in the current build.

## 4. Common school workflows

### Student and teacher records

Authorized users can search records, select a row to populate its form, and use the available add/update/delete controls. Confirm identifiers and details before saving. Deletion may be blocked when linked financial or other records exist.

### Academic setup and records

Authorized administrators configure classes, subjects, academic years, terms, enrollments, and teacher assignments. Academic records and assessment scores must use the correct student and academic period. Do not create duplicate records to work around validation messages.

### Attendance

Select the relevant student, date, and attendance status. Attendance is validated against the student's enrollment and academic-year dates. The application prevents duplicate student/date entries.

### Finance

Authorized finance users record payments and expenses and review balances and summaries. Check the student identity, date, amount, and category before saving. The current module is not a complete accounting or invoicing package.

### Reports and exports

Use available filters before exporting. CSV exports contain the visible report data and may contain personal or financial information. Save exports only in approved, access-controlled locations and share them only with authorized recipients.

## 5. Data safety

- Do not enter real school data into a development or demonstration installation.
- Do not copy school data to personal email, messaging apps, or unapproved cloud storage.
- Do not share screenshots that expose student, guardian, staff, medical, or financial details.
- If a record appears incorrect, report the issue to the administrator rather than editing unrelated records.

## 6. Reporting a problem

Record the steps that led to the problem, the time it occurred, what you expected, and what happened. If TSMS created a local diagnostic report, ask an authorized administrator to review and sanitize it before sharing. Never attach JSON data files or passwords.

## 7. Features not available in this build

This desktop build does not provide student/parent web portals, school VPN access, multi-device synchronization, offline device authorization, device replacement workflows, or remote support control. These belong to the target architecture and future releases, not the current desktop application.