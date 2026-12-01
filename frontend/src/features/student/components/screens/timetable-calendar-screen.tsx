"use client";

import { useCallback, useState } from "react";
import { useSearchParams } from "next/navigation";

import { DownloadIcon } from "@/components/icons/erp/generated/download";
import {
  TimetableAcademicCalendarSection,
  TimetableHolidayCalendarSection,
} from "@/features/student/components/timetable/timetable-calendar-ui";
import { CalendarViewSegment } from "@/features/student/components/ui/calendar-view-segment";
import { StAcademicsPageBlock } from "@/features/student/components/ui/student-academics-figma-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import { STUDENT_BTN_PRIMARY } from "@/features/student/components/ui/student-portal-tokens";
import {
  CALENDAR_PAGE_SIZE,
  TIMETABLE_CALENDAR_VIEW_OPTIONS,
  parseTimetableCalendarView,
} from "@/features/student/config/timetable-calendar";
import {
  useExportAcademicCalendar,
  useTimetableAcademicCalendarPage,
  useTimetableHolidayCalendarPage,
} from "@/features/student/hooks/use-student-timetable";
import { cn } from "@/lib/utils";

export function TimetableCalendarScreen() {
  const searchParams = useSearchParams();
  const view = parseTimetableCalendarView(searchParams.get("view"));
  const frame =
    TIMETABLE_CALENDAR_VIEW_OPTIONS.find((v) => v.key === view)?.figmaFrame ?? "164:16491";

  const [academicLimit, setAcademicLimit] = useState(CALENDAR_PAGE_SIZE);
  const [holidayLimit, setHolidayLimit] = useState(CALENDAR_PAGE_SIZE);

  const academicQuery = useTimetableAcademicCalendarPage(academicLimit, {
    enabled: view === "academic",
  });
  const holidayQuery = useTimetableHolidayCalendarPage(holidayLimit, {
    enabled: view === "holidays",
  });
  const exportMutation = useExportAcademicCalendar();

  const onDownload = useCallback(async () => {
    try {
      const payload = await exportMutation.mutateAsync();
      const blob = new Blob([payload.csv_content], { type: payload.content_type });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = payload.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      /* QueryState not used on button — errors surface via alert in mutate */
    }
  }, [exportMutation]);

  const pageTitle =
    view === "academic"
      ? academicQuery.data?.page_title ?? "Academic Calendar"
      : holidayQuery.data?.page_title ?? "Holiday and Event Calendar";
  const pageSubtitle =
    view === "academic"
      ? academicQuery.data?.page_subtitle
      : holidayQuery.data?.page_subtitle;

  return (
    <div className="space-y-5" data-figma-page="ST 05" data-figma-frame={frame}>
      <StAcademicsPageBlock
        title={pageTitle}
        description={pageSubtitle ?? ""}
        figmaNode={frame}
        belowDescription={<CalendarViewSegment className="mt-1" />}
        actions={
          view === "academic" ? (
            <button
              type="button"
              onClick={() => void onDownload()}
              disabled={!academicQuery.data?.download_available || exportMutation.isPending}
              className={cn(
                STUDENT_BTN_PRIMARY,
                "inline-flex items-center gap-2",
                (!academicQuery.data?.download_available || exportMutation.isPending) && "opacity-60",
              )}
            >
              <DownloadIcon className="size-4 stroke-[2]" aria-hidden />
              {exportMutation.isPending ? "Preparing…" : "Download"}
            </button>
          ) : undefined
        }
      >
        {view === "academic" ? (
          <QueryState
            isLoading={academicQuery.isLoading}
            isError={academicQuery.isError}
            error={academicQuery.error}
            onRetry={() => void academicQuery.refetch()}
          >
            {academicQuery.data ? (
              <TimetableAcademicCalendarSection
                data={academicQuery.data}
                onLoadMore={() => setAcademicLimit((n) => n + CALENDAR_PAGE_SIZE)}
                loadingMore={academicQuery.isFetching && !academicQuery.isLoading}
              />
            ) : null}
          </QueryState>
        ) : (
          <QueryState
            isLoading={holidayQuery.isLoading}
            isError={holidayQuery.isError}
            error={holidayQuery.error}
            onRetry={() => void holidayQuery.refetch()}
          >
            {holidayQuery.data ? (
              <TimetableHolidayCalendarSection
                data={holidayQuery.data}
                onLoadMore={() => setHolidayLimit((n) => n + CALENDAR_PAGE_SIZE)}
                loadingMore={holidayQuery.isFetching && !holidayQuery.isLoading}
              />
            ) : null}
          </QueryState>
        )}
      </StAcademicsPageBlock>
    </div>
  );
}