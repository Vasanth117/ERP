"use client";

import { AttendanceOverviewContent } from "@/features/student/components/attendance/attendance-view-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import {
  useAttendanceExport,
  useAttendanceOverviewPage,
} from "@/features/student/hooks/use-student-attendance";

export function AttendanceOverviewScreen() {
  const { data, isLoading, isError, error, refetch } = useAttendanceOverviewPage();
  const exp = useAttendanceExport();

  return (
    <div className="space-y-6" data-figma-page="ST 06">
      <QueryState
        isLoading={isLoading}
        isError={isError}
        error={error}
        onRetry={() => void refetch()}
      >
        {data ? (
          <AttendanceOverviewContent
            data={data}
            downloading={exp.isFetching}
            onDownload={() => {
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
            }}
          />
        ) : null}
      </QueryState>
    </div>
  );
}