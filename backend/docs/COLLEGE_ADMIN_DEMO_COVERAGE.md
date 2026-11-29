# College Admin — Demo Mode coverage

This document maps the **Institution Management** portal (`/college-admin/*`) to demo data and the APIs that must return non-empty payloads when Demo Mode is on (`X-Demo-College-View: 1`) or when logged in as a GHIT user.

## How Demo Mode works

1. Log in as any college admin (or enable **Demo mode** in the sidebar while logged in).
2. The client sends `X-Demo-College-View: 1` on API calls.
3. Reads are scoped to tenant `ghit-demo`; writes are blocked for non-platform users.
4. All data is synthetic (see `DEMO_LOGINS.md` and `DEMO_DATA.md`).

## Main dashboard (priority)

| UI area | API | Demo seed step |
|--------|-----|----------------|
| KPIs — students, faculty, departments | `GET /college-admin/dashboard` | `seed_people`, `seed_academics_master` |
| Attendance summary | same | `seed_showcase_analytics` (sessions, records, pending) |
| Examination summary | same | `seed_exams_and_calendar`, `seed_examinations_depth` |
| Finance summary | same | `seed_showcase_analytics` (demands, payments) |
| Library / hostel summary | same | `seed_campus_ops` |
| **Attendance trend chart** | same (`attendance_trend`) | sessions + records + **`seed_dashboard_depth`** (FacultyRecord, HR attendance) |
| **Fee collection chart** | same (`fee_monthly_collection`) | payments spread across months |
| Pending approvals | `GET /college-admin/dashboard/pending-approvals` | analytics + **dashboard_depth** (leave, hostel submitted, academic/service requests) |
| Recent activity | `GET /college-admin/dashboard/activities` | **dashboard_depth** (student/faculty activity logs) |
| Notifications strip | overview `notifications` | **dashboard_depth** (`faculty_announcements`) |
| Support count | overview `unresolved_support_count` | **dashboard_depth** (helpdesk tickets) |
| Integration health | overview `integration_health` | **dashboard_depth** (tenant integration configs) |

Sub-dashboards under `/college-admin/dashboard/*` reuse `useDashboardOverview`, `useDashboardStatistics`, and `useOperationalSummaries` — same backend as above.

## Module hubs (representative APIs)

| Module | Example pages | API prefix | Seeded by |
|--------|---------------|------------|-----------|
| Institution | Profile, campuses, branding | `/college-admin/institution*` | `seed_foundation` |
| Organization | Departments, hierarchy | `/college-admin/organization*` | `seed_foundation` |
| Users & roles | User list, role dashboards | `/college-admin/users*` | `seed_people` |
| Academics | Years, programmes, courses | `/college-admin/academics*` | `seed_academics_master` |
| Students | Directory, admission | `/college-admin/students*` | `people_bulk`, `seed_admissions` |
| Faculty | Directory, workload | `/college-admin/faculty*` | profiles + **FacultyRecord** |
| Attendance | Sessions, corrections | `/college-admin/attendance*` | analytics + corrections |
| Examinations | Sessions, results | `/college-admin/examination-administration*` | operations + examinations_depth |
| Finance | Demands, receipts, reports | `/college-admin/finance-administration*` | analytics |
| HR | Employees, payroll | `/college-admin/hr-administration*` | analytics, hr_ops |
| Library | Catalogue, circulation | `/college-admin/library*` | campus_ops |
| Hostel | Rooms, residents | `/college-admin/hostel*` | campus_ops + pending applications |
| Communication | Announcements | `/college-admin/communication*` | seed_communication |
| Operations | Transport | `/college-admin/operations*` | campus_ops |
| Helpdesk | Tickets dashboard | `/college-admin/helpdesk*` | **dashboard_depth** |

## Intentionally thin in demo

These modules exist in the product but are not bulk-seeded (screens may show empty tables until filters match seeded rows):

- LMS file uploads (beyond portrait SVGs)
- Data-import job history
- Full procurement / GL beyond COA + student fees
- Parent portal UI (APIs + guardian data exist)

Atlas M0 **500 collection** cap may skip inserts into collections that are not already registered; see `DEMO_DATA.md`.

## Refresh demo data after generator updates

```bash
cd backend
py -3 scripts/seed_demo_college.py --profile quick
```

Resume-safe: re-run without `--reset` to apply new stages (e.g. `seed_dashboard_depth`).

## Smoke-check APIs locally

```bash
cd backend
py -3 scripts/audit_college_admin_demo.py
```

Requires API on `http://127.0.0.1:8000` and GHIT admin `admin@ghit-demo.edu`.