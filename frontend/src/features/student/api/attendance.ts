import { apiRequest } from "@/lib/api/client";

import { pageQuery } from "@/features/student/api/pagination";
import type { ApiPage } from "@/features/student/types/common";
import type {
  AttendanceEligibility,
  AttendanceMark,
  AttendanceCalendarPage,
  AttendanceOverviewPage,
  AttendanceSemesterSummary,
  AttendanceSessionHistoryPage,
  AttendanceShortage,
  AttendanceShortageDetailPage,
  AttendanceDiscrepancyRequestsPage,
  AttendanceDiscrepancySubmitPage,
  AttendanceShortagesOverviewPage,
  AttendanceSubjectDetailPage,
  AttendanceSubjectsPage,
  AttendanceSummaryExport,
  DiscrepancyRequest,
  DiscrepancyRequestCreate,
  SubjectAttendanceDetail,
} from "@/features/student/types/attendance";

const BASE = "/students";

export function fetchAttendanceSummary() {
  return apiRequest<AttendanceSemesterSummary>(`${BASE}/me/attendance/summary`);
}

export function fetchAttendanceOverviewPage() {
  return apiRequest<AttendanceOverviewPage>(`${BASE}/me/attendance/overview-page`);
}

export function fetchAttendanceSubjectsPage() {
  return apiRequest<AttendanceSubjectsPage>(`${BASE}/me/attendance/subjects-page`);
}

export function fetchAttendanceCalendarPage(anchorDate?: string) {
  const q = anchorDate ? `?anchor_date=${encodeURIComponent(anchorDate)}` : "";
  return apiRequest<AttendanceCalendarPage>(`${BASE}/me/attendance/calendar-page${q}`);
}

export type AttendanceHistoryQuery = {
  page?: number;
  page_size?: number;
  q?: string;
  course_code?: string;
  status?: string;
  session_date?: string;
};

export function fetchAttendanceSessionHistoryPage(params?: AttendanceHistoryQuery) {
  const q = new URLSearchParams();
  if (params?.page) q.set("page", String(params.page));
  if (params?.page_size) q.set("page_size", String(params.page_size));
  if (params?.q) q.set("q", params.q);
  if (params?.course_code) q.set("course_code", params.course_code);
  if (params?.status) q.set("status", params.status);
  if (params?.session_date) q.set("session_date", params.session_date);
  const suffix = q.toString() ? `?${q.toString()}` : "";
  return apiRequest<AttendanceSessionHistoryPage>(`${BASE}/me/attendance/session-history-page${suffix}`);
}

export function fetchAttendanceShortagesOverviewPage() {
  return apiRequest<AttendanceShortagesOverviewPage>(`${BASE}/me/attendance/shortages-page`);
}

export function fetchAttendanceShortageDetailPage(courseCode: string, section: string) {
  const q = new URLSearchParams({ section });
  return apiRequest<AttendanceShortageDetailPage>(
    `${BASE}/me/attendance/shortages/${encodeURIComponent(courseCode)}/page?${q.toString()}`,
  );
}

export function fetchAttendanceSubjectDetailPage(
  courseCode: string,
  section: string,
  page = 1,
  pageSize = 4,
) {
  const q = new URLSearchParams({
    section,
    page: String(page),
    page_size: String(pageSize),
  });
  return apiRequest<AttendanceSubjectDetailPage>(
    `${BASE}/me/attendance/subjects/${encodeURIComponent(courseCode)}/page?${q.toString()}`,
  );
}

export function fetchSubjectAttendance() {
  return apiRequest<SubjectAttendanceDetail[]>(`${BASE}/me/attendance/subjects`);
}

export function fetchDailyAttendance(sessionDate: string) {
  return apiRequest<AttendanceMark[]>(`${BASE}/me/attendance/daily?session_date=${encodeURIComponent(sessionDate)}`);
}

export function fetchAttendanceHistory(limit = 50, offset = 0) {
  return apiRequest<ApiPage<AttendanceMark>>(
    `${BASE}/me/attendance/history?${pageQuery(limit, offset)}`,
  );
}

export function fetchAttendanceShortages() {
  return apiRequest<AttendanceShortage[]>(`${BASE}/me/attendance/shortages`);
}

export function fetchAttendanceEligibility() {
  return apiRequest<AttendanceEligibility>(`${BASE}/me/attendance/eligibility`);
}

export function fetchAttendanceExport() {
  return apiRequest<AttendanceSummaryExport>(`${BASE}/me/attendance/export`);
}

export function fetchDiscrepancyRequests(limit = 50, offset = 0) {
  return apiRequest<ApiPage<DiscrepancyRequest>>(
    `${BASE}/me/attendance/discrepancy-requests?${pageQuery(limit, offset)}`,
  );
}

export function fetchAttendanceDiscrepancyRequestsPage(selectedRequestId?: string) {
  const q = selectedRequestId
    ? `?selected_request_id=${encodeURIComponent(selectedRequestId)}`
    : "";
  return apiRequest<AttendanceDiscrepancyRequestsPage>(
    `${BASE}/me/attendance/discrepancy-requests-page${q}`,
  );
}

export function fetchAttendanceDiscrepancySubmitPage(sessionId?: string) {
  const q = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : "";
  return apiRequest<AttendanceDiscrepancySubmitPage>(`${BASE}/me/attendance/discrepancy-submit-page${q}`);
}

export function submitDiscrepancyRequest(payload: DiscrepancyRequestCreate) {
  return apiRequest<DiscrepancyRequest>(`${BASE}/me/attendance/discrepancy-requests`, {
    method: "POST",
    body: payload,
  });
}