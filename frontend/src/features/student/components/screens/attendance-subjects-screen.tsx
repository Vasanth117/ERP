"use client";

import { AttendanceSubjectsTable } from "@/features/student/components/attendance/attendance-view-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import { useAttendanceSubjectsPage } from "@/features/student/hooks/use-student-attendance";

export function AttendanceSubjectsScreen() {
  const { data, isLoading, isError, error, refetch } = useAttendanceSubjectsPage();

  return (
    <div data-figma-page="ST 06">
      <QueryState
        isLoading={isLoading}
        isError={isError}
        error={error}
        onRetry={() => void refetch()}
      >
        {data ? <AttendanceSubjectsTable data={data} /> : null}
      </QueryState>
    </div>
  );
}