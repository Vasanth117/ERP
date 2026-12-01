"use client";

import { useSearchParams } from "next/navigation";

import { AttendanceSubjectDetailContent } from "@/features/student/components/attendance/attendance-view-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import { useAttendanceSubjectDetailPage } from "@/features/student/hooks/use-student-attendance";

export function AttendanceSubjectDetailScreen({ courseCode }: { courseCode: string }) {
  const searchParams = useSearchParams();
  const section = searchParams.get("section") ?? "";
  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);

  const { data, isLoading, isError, error, refetch } = useAttendanceSubjectDetailPage(
    courseCode,
    section,
    page,
  );

  if (!section) {
    return (
      <p className="text-sm text-[#6b7280]">Missing section. Open this subject from the subjects list.</p>
    );
  }

  return (
    <div data-figma-page="ST 06">
      <QueryState
        isLoading={isLoading}
        isError={isError}
        error={error}
        onRetry={() => void refetch()}
      >
        {data ? <AttendanceSubjectDetailContent data={data} /> : null}
      </QueryState>
    </div>
  );
}