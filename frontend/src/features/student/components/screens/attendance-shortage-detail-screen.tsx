"use client";

import { useSearchParams } from "next/navigation";

import { AttendanceShortageDetailContent } from "@/features/student/components/attendance/attendance-calendar-shortage-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import { useAttendanceShortageDetailPage } from "@/features/student/hooks/use-student-attendance";

export function AttendanceShortageDetailScreen({ courseCode }: { courseCode: string }) {
  const searchParams = useSearchParams();
  const section = searchParams.get("section") ?? "";
  const { data, isLoading, isError, error, refetch } = useAttendanceShortageDetailPage(courseCode, section);

  if (!section) {
    return <p className="text-sm text-[#6b7280]">Missing section. Open from the shortage table.</p>;
  }

  return (
    <div data-figma-page="ST 06">
      <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
        {data ? <AttendanceShortageDetailContent data={data} /> : null}
      </QueryState>
    </div>
  );
}