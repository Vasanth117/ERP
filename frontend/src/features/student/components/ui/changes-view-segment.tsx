"use client";

import { useRouter, useSearchParams } from "next/navigation";

import {
  TIMETABLE_CHANGES_PATH,
  TIMETABLE_CHANGES_VIEW_OPTIONS,
  buildChangesQueryPath,
  parseTimetableChangesView,
} from "@/features/student/config/timetable-changes";
import { cn } from "@/lib/utils";

export function ChangesViewSegment({ className }: { className?: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeView = parseTimetableChangesView(searchParams.get("view"));

  const switchView = (view: (typeof TIMETABLE_CHANGES_VIEW_OPTIONS)[number]["key"]) => {
    router.push(buildChangesQueryPath(TIMETABLE_CHANGES_PATH, { view }));
  };

  return (
    <div
      className={cn("inline-flex rounded-lg bg-[#eceff4] p-0.5", className)}
      role="tablist"
      aria-label="Changes view"
    >
      {TIMETABLE_CHANGES_VIEW_OPTIONS.map((view) => {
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