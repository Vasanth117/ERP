import type { CollegeAdminTab } from "@/features/college-admin/config/section-tabs";

/** Figma ST 06 — module tabs. */
export const studentSt06Tabs: CollegeAdminTab[] = [
  {
    label: "Overview",
    href: "/student/attendance",
    figmaFrame: "164:17400",
  },
  {
    label: "Subjects",
    href: "/student/attendance/subjects",
    figmaFrame: "164:1841",
    activePrefixes: ["/student/attendance/subjects"],
  },
  {
    label: "Calendar & history",
    href: "/student/attendance/calendar-history",
    figmaFrame: "164:18772",
    activePrefixes: ["/student/attendance/calendar-history"],
  },
  {
    label: "Shortage",
    href: "/student/attendance/shortages",
    figmaFrame: "164:19465",
    activePrefixes: ["/student/attendance/shortages"],
  },
  {
    label: "Requests",
    href: "/student/attendance/requests",
    figmaFrame: "164:20709",
    activePrefixes: [
      "/student/attendance/requests",
      "/student/attendance/discrepancy-requests",
      "/student/attendance/new-discrepancy",
    ],
  },
];

const ST06_PATHS = [
  "/student/attendance",
  "/student/attendance/subjects",
  "/student/attendance/calendar-history",
  "/student/attendance/daily",
  "/student/attendance/history",
  "/student/attendance/shortages",
  "/student/attendance/eligibility",
  "/student/attendance/export",
  "/student/attendance/requests",
  "/student/attendance/discrepancy-requests",
  "/student/attendance/new-discrepancy",
];

export function isStudentSt06Path(pathname: string): boolean {
  const path = pathname.replace(/\/$/, "") || "/";
  return ST06_PATHS.some((p) => path === p || path.startsWith(`${p}/`));
}

export function isStudentSt06TabActive(pathname: string, tab: CollegeAdminTab): boolean {
  if (tab.href === "/student/attendance") {
    return pathname === tab.href;
  }
  if (tab.activePrefixes?.length) {
    return tab.activePrefixes.some(
      (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
    );
  }
  return pathname === tab.href || pathname.startsWith(`${tab.href}/`);
}