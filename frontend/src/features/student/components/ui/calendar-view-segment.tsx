"use client";

import { useRouter, useSearchParams } from "next/navigation";

import {
  TIMETABLE_CALENDAR_PATH,
  TIMETABLE_CALENDAR_VIEW_OPTIONS,
  buildCalendarQueryPath,
  parseTimetableCalendarView,
} from "@/features/student/config/timetable-calendar";
import { cn } from "@/lib/utils";

/** ST 05 — Academic calendar | Holidays & events (in-page, like timetable ?view=). */
export function CalendarViewSegment({ className }: { className?: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeView = parseTimetableCalendarView(searchParams.get("view"));
  const offset = Number(searchParams.get("offset") ?? "0") || 0;

  const switchView = (view: (typeof TIMETABLE_CALENDAR_VIEW_OPTIONS)[number]["key"]) => {
    router.push(buildCalendarQueryPath(TIMETABLE_CALENDAR_PATH, { view, offset: view === activeView ? offset : 0 }));
  };

  return (
    <div
      className={cn("inline-flex rounded-lg bg-[#eceff4] p-0.5", className)}
      role="tablist"
      aria-label="Calendar view"
    >
      {TIMETABLE_CALENDAR_VIEW_OPTIONS.map((view) => {
        const selected = activeView === view.key;
        return (
          <button
            key={view.key}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => switchView(view.key)}
            className={cn(
              "rounded-md px-3.5 py-1.5 text-[13px] font-medium transition-colors",
              selected
                ? "bg-white text-[#172b45] shadow-[0_1px_2px_rgba(23,43,69,0.08)]"
                : "text-[#6b7280] hover:text-[#172b45]",
            )}
          >
            {view.label}
          </button>
        );
      })}
    </div>
  );
}