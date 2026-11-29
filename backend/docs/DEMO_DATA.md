# Grand Horizon Institute of Technology (GHIT) — Demo Data

## Overview

The showcase demo tenant is **Grand Horizon Institute of Technology** (`ghit-demo`, institution code `GHIT`, Coimbatore). All records are fictional and isolated with `Tenant.is_demo = true`. Demo Mode in College Admin sends `X-Demo-College-View: 1` so any logged-in college user can **read** this tenant without switching accounts.

Role portals (student, faculty, HR, finance, exam cell, hostel, library, department admin) authenticate as real GHIT users and see the **same** underlying college through existing APIs.

Generator version: **3.0.0**.

## Scale profiles

| Profile | Students | Faculty | Non-teaching staff | Library titles | Hostel rooms | Parents |
|---------|----------|---------|-------------------|----------------|--------------|---------|
| `quick` | 2,400 | 520 | 500 | 500 | 180 | 900 |
| `standard` | 6,000 | 550 | 550 | 2,000 | 400 | 1,800 |
| `enterprise` | **12,000** | **650** | **550** | **5,000** | **800** | **2,500** |

Default CLI profile: **enterprise**. Copies per title: 3 (15,000 physical copies at enterprise).

## Initialize / reset

From `backend/` (set `PYTHONPATH` to backend root on Windows):

```bash
py -3 scripts/seed_demo_college.py --reset --profile enterprise
```

Optional overrides:

```bash
py -3 scripts/seed_demo_college.py --reset --students 2400 --faculty 520 --profile quick
```

Platform API (super admin / platform admin):

- `POST /api/v1/platform/demo-college/seed?reset=true&profile=enterprise`
- `GET /api/v1/platform/demo-college/status`

For **College Admin pages, APIs, charts, and Demo Mode coverage**, see [`COLLEGE_ADMIN_DEMO_COVERAGE.md`](COLLEGE_ADMIN_DEMO_COVERAGE.md). Smoke-test: `py -3 scripts/audit_college_admin_demo.py` from `backend/`.

## Demo logins (password for all: `DemoCollege123!`)

| Role | Email / identifier |
|------|-------------------|
| College Admin | `admin@ghit-demo.edu` |
| Department Admin (CSE showcase) | `deptadmin@ghit-demo.edu` |
| Department Admin (per department) | `hod.cse@ghit-demo.edu` … `hod.{dept}@ghit-demo.edu` |
| Finance | `finance@ghit-demo.edu` |
| Accounts | `accounts@ghit-demo.edu` |
| HR | `hr@ghit-demo.edu` |
| Examination Cell | `examcell@ghit-demo.edu` |
| Hostel Admin | `hostel@ghit-demo.edu` |
| Librarian | `library@ghit-demo.edu` |
| Parent (named) | `parent@ghit-demo.edu` or `PAR-000001` |
| Faculty (bulk) | `faculty00001@ghit-demo.edu` … |
| Student (bulk) | `student00001@ghit-demo.edu` or `STU-000001` |
| Parent (bulk) | `parent00001@ghit-demo.edu` … |
| Staff pool | `staff00001@ghit-demo.edu` … |

Platform Super Admin / Platform Admin remain platform-level accounts (not GHIT tenant users). Enable Demo Mode from College Admin to inspect GHIT without leaving the institution shell.

## Generation pipeline

1. `seed_foundation` — tenant, 5 campuses, 23 departments, academic year, subscription, branding  
2. `upload_demo_avatars` — 500 PNG portraits (`demo_avatars_500.zip`: 250 boys + 250 girls) in LMS storage; profile refs cycle by index/gender  
3. `seed_people` — named role accounts, HODs, batched faculty & detailed students  
4. `seed_academics_master` — 6 academic years, programmes, ~1,100 courses, sections, faculty assignments, grading policy  
5. `seed_operations` — timetable shell, exam session, finance COA, hostel/library facility stubs  
6. `seed_showcase_analytics` — faculty profiles, employees, fee demands/payments, attendance, exam schedules  
7. `seed_campus_ops` — library catalogue/copies/loans, hostel rooms/beds/residents, transport routes  
8. `seed_admissions` — confirmed applications for every student plus extra pending/rejected  
9. `seed_parents_scale` — parent users, profiles, verified relationships and grants  
9b. `backfill_demo_profile_photos` — align all student/parent `profile_photo_ref` keys after people are seeded  
10. `seed_hr_ops` — 6 payroll periods, runs, payments, published DEMO payslips  
11. `seed_examinations_depth` — published subject marks, GPA, enrollments  
12. `seed_communication` — institution/department/hostel/library/transport notices (in-app only)  
13. `validate_showcase_tenant` — counts & integrity stored on `DemoGenerationRun`

## Atlas Free-tier note

This ERP registers 947 Beanie models. MongoDB Atlas M0 allows **500 collections**. `BEANIE_SKIP_INDEXES=true` is required. The generator writes into collections that already exist and **skips** inserts that would create a 501st collection (logged as `MongoDB collection cap`). Parent portal documents, hostel facility shells, and HR payroll-run collections are the usual skips; guardian links, payslip references, rooms/beds, and library catalogue still populate.

Upgrade to Atlas M10+ (or a self-hosted cluster) to materialize every remaining collection.

## Safety

- Mutations on the demo tenant are blocked for non-platform users (`DemoMutationGuardMiddleware`).  
- No live payment, SMS, email, or government filing.  
- `--reset` purges **only** the demo tenant via `purge_tenant_completely`.  
- Profile images are synthetic SVG initials, not photographs of real people.  
- Documents are labelled DEMO placeholders, never real IDs or bank statements.
