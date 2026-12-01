"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";

import { CheckIcon } from "@/components/icons/erp/generated/check";
import {
  TimetableCancelledSessionsSection,
  TimetableChangesNotificationsSection,
} from "@/features/student/components/timetable/timetable-changes-ui";
import { ChangesViewSegment } from "@/features/student/components/ui/changes-view-segment";
import { StAcademicsPageBlock } from "@/features/student/components/ui/student-academics-figma-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import { STUDENT_BTN_PRIMARY } from "@/features/student/components/ui/student-portal-tokens";
import {
  CHANGES_PAGE_SIZE,
  TIMETABLE_CHANGES_VIEW_OPTIONS,
  parseTimetableChangesView,
} from "@/features/student/config/timetable-changes";
import {
  useMarkAllTimetableChangesRead,
  useTimetableCancelledSessionsPage,
  useTimetableChangeNotificationsPage,
} from "@/features/student/hooks/use-student-timetable";
import { cn } from "@/lib/utils";

export function TimetableChangesScreen() {
  const searchParams = useSearchParams();
  const view = parseTimetableChangesView(searchParams.get("view"));
  const frame =
    TIMETABLE_CHANGES_VIEW_OPTIONS.find((v) => v.key === view)?.figmaFrame ?? "164:17103";

  const [limit, setLimit] = useState(CHANGES_PAGE_SIZE);

  const notificationsQuery = useTimetableChangeNotificationsPage(limit, {
    enabled: view === "notifications",
  });
  const cancelledQuery = useTimetableCancelledSessionsPage({
    enabled: view === "cancelled",
  });
  const markAll = useMarkAllTimetableChangesRead();

  const pageTitle =
    view === "notifications"
      ? notificationsQuery.data?.page_title ?? "Timetable Change Notifications"
      : cancelledQuery.data?.page_title ?? "Cancelled & rescheduled sessions";
  const pageSubtitle =
    view === "notifications"
      ? notificationsQuery.data?.page_subtitle
      : cancelledQuery.data?.page_subtitle;

  return (
    <div className="space-y-5" data-figma-page="ST 05" data-figma-frame={frame}>
      <StAcademicsPageBlock
        title={pageTitle}
        description={pageSubtitle ?? ""}
        figmaNode={frame}
        belowDescription={<ChangesViewSegment className="mt-1" />}
        actions={
          view === "notifications" ? (
            <button
              type="button"
              onClick={() => void markAll.mutateAsync().then(() => void notificationsQuery.refetch())}
              disabled={!notificationsQuery.data?.mark_all_read_available || markAll.isPending}
              className={cn(
                STUDENT_BTN_PRIMARY,
                "inline-flex items-center gap-2",
                (!notificationsQuery.data?.mark_all_read_available || markAll.isPending) && "opacity-60",
              )}
            >
              <CheckIcon className="size-4 stroke-[2.5]" aria-hidden />
              {markAll.isPending ? "Updating…" : "Mark all read"}
            </button>
          ) : undefined
        }
      >
        {view === "notifications" ? (
          <QueryState
            isLoading={notificationsQuery.isLoading}
            isError={notificationsQuery.isError}
            error={notificationsQuery.error}
            onRetry={() => void notificationsQuery.refetch()}
          >
            {notificationsQuery.data ? (
              <TimetableChangesNotificationsSection
                data={notificationsQuery.data}
                onLoadMore={() => setLimit((n) => n + CHANGES_PAGE_SIZE)}
                loadingMore={notificationsQuery.isFetching && !notificationsQuery.isLoading}
              />
            ) : null}
          </QueryState>
        ) : (
          <QueryState
            isLoading={cancelledQuery.isLoading}
            isError={cancelledQuery.isError}
            error={cancelledQuery.error}
            onRetry={() => void cancelledQuery.refetch()}
          >
            {cancelledQuery.data ? (
              <TimetableCancelledSessionsSection data={cancelledQuery.data} />
            ) : null}
          </QueryState>
        )}
      </StAcademicsPageBlock>
    </div>
  );
}