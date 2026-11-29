# GHIT Demo Logins

Use these fictional accounts for the Grand Horizon Institute of Technology showcase tenant.

| | |
|---|---|
| **College / tenant code** | `ghit-demo` |
| **Institution code** | `GHIT` |
| **College name** | Grand Horizon Institute of Technology |
| **Password (every account below)** | `DemoCollege123!` |

Enter the **college code** `ghit-demo` on the login screen when asked.

---

## Institution Management login (`/login?portal=institution`)

Use email + password + college code `ghit-demo`.

| Role | Email | Password | College code |
|------|--------|----------|--------------|
| College Admin | `admin@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Department Admin (CSE) | `deptadmin@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Finance Staff | `finance@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Accounts Staff | `accounts@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| HR Staff | `hr@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Examination Cell | `examcell@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Hostel Admin | `hostel@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Librarian | `library@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |

### Department heads (Department Admin)

Same password and college code for every HOD.

| Department | Email | Password | College code |
|------------|--------|----------|--------------|
| Computer Science and Engineering | `hod.cse@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Artificial Intelligence and Data Science | `hod.aids@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Information Technology | `hod.it@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Electronics and Communication Engineering | `hod.ece@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Electrical and Electronics Engineering | `hod.eee@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Mechanical Engineering | `hod.mech@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Civil Engineering | `hod.civil@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Biomedical Engineering | `hod.bmed@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Robotics and Automation | `hod.robo@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Cyber Security | `hod.cybr@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Computer Science and Business Systems | `hod.csbs@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Mathematics | `hod.math@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Physics | `hod.phys@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Chemistry | `hod.chem@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| English | `hod.engl@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Management Studies | `hod.mba@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Master of Computer Applications | `hod.mca@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Research and Development | `hod.rnd@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Information Science and Engineering | `hod.ise@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Aeronautical Engineering | `hod.aero@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Biotechnology | `hod.btec@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Chemical Engineering | `hod.cheme@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Physical Education | `hod.pedu@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |

### Faculty and staff (bulk)

| Role | Email pattern | First account | Password | College code |
|------|---------------|---------------|----------|--------------|
| Faculty | `faculty00001@ghit-demo.edu` … | `faculty00001@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Non-teaching staff | `staff00001@ghit-demo.edu` … | `staff00001@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |

Quick profile currently seeded: faculty `00001`–`00520`, staff `00001`–`00500`.

---

## Student Performance login (`/login?portal=student-performance`)

Use **Student ID** or email, plus password. College code `ghit-demo` when the form asks for it.

| Role | ID | Email | Password | College code |
|------|----|--------|----------|--------------|
| Student (first) | `STU-000001` | `student00001@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Student (second) | `STU-000002` | `student00002@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Named parent | — | `parent@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |
| Parent (bulk, first) | `PAR-000001` | `parent00001@ghit-demo.edu` | `DemoCollege123!` | `ghit-demo` |

Student IDs continue as `STU-000001` … `STU-002400` on the current **quick** seed (up to `STU-012000` on enterprise).

Parent bulk emails continue as `parent00001@ghit-demo.edu` …. Parent ID login (`PAR-…`) needs the parent-profile collection; if Atlas skipped that collection, sign in with the parent **email**.

---

## Copy-paste starters

```
College code:  ghit-demo
Password:      DemoCollege123!

College Admin: admin@ghit-demo.edu
Student ID:    STU-000001
Faculty:       faculty00001@ghit-demo.edu
Parent:        parent@ghit-demo.edu
```

All records are fictional demo data. Do not use these values in production.
