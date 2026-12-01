"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  fetchAttendanceEligibility,
  fetchAttendanceExport,
  fetchAttendanceHistory,
  fetchAttendanceCalendarPage,
  fetchAttendanceOverviewPage,
  fetchAttendanceSessionHistoryPage,
  fetchAttendanceShortageDetailPage,
  fetchAttendanceShortagesOverviewPage,
  fetchAttendanceDiscrepancyRequestsPage,
  fetchAttendanceDiscrepancySubmitPage,
  fetchAttendanceShortages,
  fetchAttendanceSubjectDetailPage,
  fetchAttendanceSubjectsPage,
  fetchAttendanceSummary,
  fetchDailyAttendance,
  fetchDiscrepancyRequests,
  fetchSubjectAttendance,
  submitDiscrepancyRequest,
  type AttendanceHistoryQuery,
} from "@/features/student/api/attendance";
import { studentQueryKeys } from "@/features/student/query-keys";
import type { DiscrepancyRequestCreate } from "@/features/student/types/attendance";

export function useAttendanceSummary() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceSummary(),
    queryFn: fetchAttendanceSummary,
  });
}

export function useAttendanceOverviewPage() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceOverviewPage(),
    queryFn: fetchAttendanceOverviewPage,
  });
}

export function useAttendanceSubjectsPage() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceSubjectsPage(),
    queryFn: fetchAttendanceSubjectsPage,
  });
}

export function useAttendanceSubjectDetailPage(
  courseCode: string,
  section: string,
  page = 1,
) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceSubjectDetailPage(courseCode, section, page),
    queryFn: () => fetchAttendanceSubjectDetailPage(courseCode, section, page),
    enabled: Boolean(courseCode && section),
  });
}

export function useAttendanceCalendarPage(anchorDate?: string) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceCalendarPage(anchorDate),
    queryFn: () => fetchAttendanceCalendarPage(anchorDate),
  });
}

export function useAttendanceSessionHistoryPage(params?: AttendanceHistoryQuery) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceSessionHistoryPage(params),
    queryFn: () => fetchAttendanceSessionHistoryPage(params),
  });
}

export function useAttendanceShortagesOverviewPage() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceShortagesOverviewPage(),
    queryFn: fetchAttendanceShortagesOverviewPage,
  });
}

export function useAttendanceShortageDetailPage(courseCode: string, section: string) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceShortageDetailPage(courseCode, section),
    queryFn: () => fetchAttendanceShortageDetailPage(courseCode, section),
    enabled: Boolean(courseCode && section),
  });
}

export function useSubjectAttendance() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceSubjects(),
    queryFn: fetchSubjectAttendance,
  });
}

export function useDailyAttendance(sessionDate: string) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceDaily(sessionDate),
    queryFn: () => fetchDailyAttendance(sessionDate),
    enabled: Boolean(sessionDate),
  });
}

export function useAttendanceHistory(limit = 50, offset = 0) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceHistory(limit, offset),
    queryFn: () => fetchAttendanceHistory(limit, offset),
  });
}

export function useAttendanceShortages() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceShortages(),
    queryFn: fetchAttendanceShortages,
  });
}

export function useAttendanceEligibility() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceEligibility(),
    queryFn: fetchAttendanceEligibility,
  });
}

export function useAttendanceExport() {
  return useQuery({
    queryKey: studentQueryKeys.attendanceExport(),
    queryFn: fetchAttendanceExport,
    enabled: false,
  });
}

export function useDiscrepancyRequests(limit = 50, offset = 0) {
  return useQuery({
    queryKey: studentQueryKeys.discrepancyRequests(limit, offset),
    queryFn: () => fetchDiscrepancyRequests(limit, offset),
  });
}

export function useAttendanceDiscrepancyRequestsPage(selectedRequestId?: string) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceDiscrepancyRequestsPage(selectedRequestId),
    queryFn: () => fetchAttendanceDiscrepancyRequestsPage(selectedRequestId),
  });
}

export function useAttendanceDiscrepancySubmitPage(sessionId?: string, enabled = true) {
  return useQuery({
    queryKey: studentQueryKeys.attendanceDiscrepancySubmitPage(sessionId),
    queryFn: () => fetchAttendanceDiscrepancySubmitPage(sessionId),
    enabled,
  });
}

export function useSubmitDiscrepancyRequest() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: DiscrepancyRequestCreate) => submitDiscrepancyRequest(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: studentQueryKeys.discrepancyRequests(50, 0) });
      void qc.invalidateQueries({
        queryKey: [...studentQueryKeys.all, "attendance-discrepancy-requests-page"],
      });
    },
  });
}