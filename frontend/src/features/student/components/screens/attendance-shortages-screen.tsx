"use client";

import { useCallback } from "react";

import { AttendanceShortagesOverviewContent } from "@/features/student/components/attendance/attendance-calendar-shortage-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import {
  useAttendanceExport,
  useAttendanceShortagesOverviewPage,
} from "@/features/student/hooks/use-student-attendance";

export function AttendanceShortagesScreen() {
  const { data, isLoading, isError, error, refetch } = useAttendanceShortagesOverviewPage();
  const exp = useAttendanceExport();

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

  return (
    <div data-figma-page="ST 06">
      <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
        {data ? (
          <AttendanceShortagesOverviewContent
            data={data}
            downloading={exp.isFetching}
            onDownload={onDownload}
          />
        ) : null}
      </QueryState>
    </div>
  );
}