# GHIT Demo — Platform inventory and page-to-data coverage

This inventory reflects the implemented ERP (college-admin + student portals) and the demo generator in `app/modules/demo/`.

## Roles (from `app/common/roles.py`)

| Role | Demo account | Data scope |
|------|--------------|------------|
| `super_admin` | Platform account (not GHIT) | Platform tenants, demo seed/status |
| `platform_admin` | Platform account | Same as super admin (tenant manage) |
| `college_admin` | `admin@ghit-demo.edu` | Full GHIT institution |
| `department_admin` | `deptadmin@ghit-demo.edu` + `hod.{dept}@ghit-demo.edu` | Assigned department only |
| `finance_staff` | `finance@ghit-demo.edu` | Finance collections |
| `accounts_staff` | `accounts@ghit-demo.edu` | Accounts/finance |
| `hr_staff` | `hr@ghit-demo.edu` | HR/payroll |
| `examination_cell` | `examcell@ghit-demo.edu` | Examinations |
| `hostel_admin` | `hostel@ghit-demo.edu` | Hostel |
| `librarian` | `library@ghit-demo.edu` | Library |
| `faculty` | `faculty00001@ghit-demo.edu` … | Assigned courses/department |
| `student` | `student00001@ghit-demo.edu` / `STU-000001` | Own academic record |
| `parent` | `parent@ghit-demo.edu` / bulk `PAR-*` | Linked children only |

There is **no** separate `transport_admin` role; transport lives under College Admin → Operations.

## Front-end portals

| Portal | Route | Demo Mode toggle |
|--------|-------|------------------|
| Institution Management | `/college-admin/*` (21 sidebar modules, 400+ pages) | Yes — `X-Demo-College-View: 1` |
| Student Performance | `/student/*` | Login as a GHIT student (same tenant) |
| Parent | `/under-construction?module=parent` (placeholder UI) | Login as GHIT parent; APIs exist |
| Auth | `/(auth)/login` | Prefill is local-dev only |

Staff personas (HR, finance, exam cell, library, hostel, admissions, faculty ops) are **modules inside** `/college-admin`, not separate apps.

## Coverage matrix (high level)

| Portal | Module | Pages (representative) | API prefix | Primary collections |
|--------|--------|------------------------|------------|---------------------|
| College Admin | Dashboard | Overview, student/faculty stats, attendance, exam, finance, alerts | `/college-admin/dashboard*` | students, faculty, attendance, finance, exams |
| College Admin | Institution | Profile, campuses, branding, settings | `/college-admin/institution*` | `institution_profiles`, campuses, branding |
| College Admin | Users | User/role/permission dashboards | `/college-admin/users*` | `users`, institution RBAC |
| College Admin | Organization | Departments | `/college-admin/organization*` | `departments` |
| College Admin | Academics | Years, programmes, courses, calendar, batches | `/college-admin/academics*` | `academic_years`, `academic_programmes`, `courses` |
| College Admin | Students | Directory, admission, profile, status | `/college-admin/students*` | `student_profiles`, `student_records`, `student_admissions` |
| College Admin | Faculty | Directory, workload, timetable | `/college-admin/faculty*` | `faculty_profiles`, `faculty_assignments` |
| College Admin | Attendance | Sessions, corrections, reports | `/college-admin/attendance*` | `attendance_sessions`, `attendance_records` |
| College Admin | Examinations | Session, timetable, marks, results | `/college-admin/examination-administration*` | `exam_sessions`, `semester_result_*` |
| College Admin | Finance | Demands, payments, ledger | `/college-admin/finance-administration*` | `student_fee_demands`, `payment_transactions`, COA |
| College Admin | HR | Employees, leave, payroll | `/college-admin/hr-administration*` | `employee_profile_snapshots`, `hr_payroll_*` |
| College Admin | Library | Catalogue, inventory, circulation, fines | `/college-admin/library*` | `library_catalog_items`, `library_copies`, memberships |
| College Admin | Hostel | Rooms, beds, residents, applications | `/college-admin/hostel*` | `hostels`, `hostel_rooms`, `hostel_beds`, allocations |
| College Admin | Communication | Announcements | `/college-admin/communication*` | `institution_announcements` |
| College Admin | Operations | Transport routes/allocations | `/college-admin/operations*` | `transport_routes`, `transport_allocations` |
| Student | Home / academics / attendance / CIA | `/students/me/*` | same student collections + published results |
| Parent APIs | Linked children | `/parents/*` | `parent_profiles`, `parent_student_relationships` |

Empty states appear only when a **filter** returns no rows. After an enterprise seed, unfiltered tables and dashboards should be populated.

## Demo activation

1. Dataset already generated (`DemoGenerationRun.status = ready`).  
2. College Admin sidebar **Demo mode** → session flag → `X-Demo-College-View: 1`.  
3. Backend `resolve_demo_college_view_tenant_id` scopes reads to `ghit-demo`.  
4. Writes remain blocked unless platform operator.  
5. Turn off Demo mode → session flag cleared; live tenant restored.

Students/parents/faculty **do not** use the overlay; they log in as GHIT users.

## Remaining thin areas

These modules exist in the product but are not fully volume-seeded (generic screens still hit live APIs):

- LMS courseware binaries (storage used for avatars/docs only)
- Helpdesk tickets, integrations, data-import jobs
- Full procurement/GL history beyond COA + student fees
- Parent portal UI (backend + data ready; frontend still under-construction)
