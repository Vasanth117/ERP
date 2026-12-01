"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";

import { AttendanceCalendarHistoryContent } from "@/features/student/components/attendance/attendance-calendar-shortage-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import {
  useAttendanceCalendarPage,
  useAttendanceExport,
  useAttendanceSessionHistoryPage,
} from "@/features/student/hooks/use-student-attendance";

export function AttendanceCalendarHistoryScreen() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const month = searchParams.get("month") ?? undefined;
  const page = Number(searchParams.get("page") ?? "1") || 1;
  const q = searchParams.get("q") ?? undefined;
  const courseCode = searchParams.get("course_code") ?? undefined;
  const status = searchParams.get("status") ?? undefined;
  const sessionDate = searchParams.get("session_date") ?? undefined;

  const calendarQuery = useAttendanceCalendarPage(month);
  const historyQuery = useAttendanceSessionHistoryPage({
    page,
    page_size: 4,
    q,
    course_code: courseCode,
    status,
    session_date: sessionDate,
  });
  const exp = useAttendanceExport();

  const basePath = useMemo(() => {
    const p = new URLSearchParams();
    if (month) p.set("month", month);
    if (q) p.set("q", q);
    if (courseCode) p.set("course_code", courseCode);
    if (status) p.set("status", status);
    if (sessionDate) p.set("session_date", sessionDate);
    const qs = p.toString();
    return qs
      ? `/student/attendance/calendar-history?${qs}`
      : "/student/attendance/calendar-history";
  }, [month, q, courseCode, status, sessionDate]);

  const onDownload = useCallback(() => {
    void exp.refetch().then((res) => {
      const payload = res.data;
      if (!payload?.csv_content) return;
      const blob = new Blob([payload.csv_content], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `attendance-${payload.academic_year_label}-${payload.semester_label}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    });
  }, [exp]);

  const onFilterChange = useCallback(
    (patch: Record<string, string | undefined>) => {
      const p = new URLSearchParams(searchParams.toString());
      Object.entries(patch).forEach(([k, v]) => {
        if (v === undefined || v === "") p.delete(k);
        else p.set(k, v);
      });
      router.push(`/student/attendance/calendar-history?${p.toString()}`);
    },
    [router, searchParams],
  );

  const loading = calendarQuery.isLoading || historyQuery.isLoading;
  const isError = calendarQuery.isError || historyQuery.isError;
  const error = calendarQuery.error ?? historyQuery.error;

  return (
    <div data-figma-page="ST 06">
      <QueryState
        isLoading={loading}
        isError={isError}
        error={error}
        onRetry={() => {
          void calendarQuery.refetch();
          void historyQuery.refetch();
        }}
      >
        {calendarQuery.data && historyQuery.data ? (
          <AttendanceCalendarHistoryContent
            calendar={calendarQuery.data}
            history={historyQuery.data}
            basePath={basePath}
            onFilterChange={onFilterChange}
            downloading={exp.isFetching}
            onDownload={onDownload}
          />
        ) : null}
      </QueryState>
    </div>
  );
}