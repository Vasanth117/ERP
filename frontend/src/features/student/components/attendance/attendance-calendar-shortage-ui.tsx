"use client";

import Link from "next/link";
import { type ChangeEvent, useState } from "react";

import { ChevronLeftIcon } from "@/components/icons/erp/generated/chevron-left";
import { ChevronRightIcon } from "@/components/icons/erp/generated/chevron-right";
import { DownloadIcon } from "@/components/icons/erp/generated/download";
import { FilePenIcon } from "@/components/icons/erp/generated/file-pen";
import { SearchIcon } from "@/components/icons/erp/generated/search";
import {
  StAcademicsDetailField,
  StAcademicsOutcomeBadge,
  StAcademicsPageBlock,
  StAcademicsSectionCard,
} from "@/features/student/components/ui/student-academics-figma-ui";
import { STUDENT_BTN_OUTLINE, STUDENT_BTN_PRIMARY } from "@/features/student/components/ui/student-portal-tokens";
import type {
  AttendanceCalendarPage,
  AttendanceSessionHistoryPage,
  AttendanceShortageDetailPage,
  AttendanceShortagesOverviewPage,
} from "@/features/student/types/attendance";
import { cn } from "@/lib/utils";

const DAY_TONE: Record<string, string> = {
  success: "bg-[#e7f6ed] text-[#1f7a45]",
  warning: "bg-[#fff7ed] text-[#c2410c]",
  info: "bg-[#ebf2ff] text-[#2563eb]",
  muted: "bg-[#f3f4f6] text-[#9ca3af]",
};

const BAR_TONE: Record<string, string> = {
  success: "bg-[#1f7a45]",
  warning: "bg-[#b45309]",
  info: "bg-[#2563eb]",
};

function HistorySessionsTable({ data, basePath }: { data: AttendanceSessionHistoryPage; basePath: string }) {
  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[800px] text-left text-[13px]">
          <thead>
            <tr className="border-b border-[#e8ecf2] text-[11px] font-medium uppercase tracking-wide text-[#6b7280]">
              <th className="px-4 py-2.5">Date</th>
              <th className="px-4 py-2.5">Time</th>
              <th className="px-4 py-2.5">Faculty</th>
              <th className="px-4 py-2.5">Type</th>
              <th className="px-4 py-2.5">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#e8ecf2]">
            {data.rows.map((row) => (
              <tr key={row.session_id} className="text-[#172b45]">
                <td className="px-4 py-3">
                  <span className="block text-[11px] text-[#6b7280]">{row.subject_label}</span>
                  {row.date_label}
                </td>
                <td className="px-4 py-3">{row.time_label}</td>
                <td className="px-4 py-3">{row.faculty_label}</td>
                <td className="px-4 py-3">{row.session_type_label}</td>
                <td className="px-4 py-3">
                  <StAcademicsOutcomeBadge label={row.status_label} tone={row.status_tone} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <PaginationFooter data={data} basePath={basePath} />
    </>
  );
}

function pageHref(basePath: string, page: number) {
  const join = basePath.includes("?") ? "&" : "?";
  return `${basePath}${join}page=${page}`;
}

function PaginationFooter({
  data,
  basePath,
}: {
  data: { page: number; total_pages: number; table_footer: string };
  basePath: string;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#e8ecf2] px-4 py-3">
      <span className="text-[12px] text-[#6b7280]">{data.table_footer}</span>
      {data.total_pages > 1 ? (
        <div className="flex items-center gap-2">
          {data.page > 1 ? (
            <Link
              href={pageHref(basePath, data.page - 1)}
              className="rounded border border-[#dce3ec] px-2 py-1 text-[12px] font-medium text-[#374151] hover:bg-[#f9fafb]"
            >
              ‹
            </Link>
          ) : null}
          <span className="text-[12px] text-[#6b7280]">
            {data.page} / {data.total_pages}
          </span>
          {data.page < data.total_pages ? (
            <Link
              href={pageHref(basePath, data.page + 1)}
              className="rounded border border-[#dce3ec] px-2 py-1 text-[12px] font-medium text-[#374151] hover:bg-[#f9fafb]"
            >
              ›
            </Link>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function AttendanceCalendarSection({
  data,
  onMonthChange,
  onDaySelect,
  selectedDate,
}: {
  data: AttendanceCalendarPage;
  onMonthChange: (iso: string) => void;
  onDaySelect: (iso: string | null) => void;
  selectedDate: string | null;
}) {
  return (
    <section className="space-y-3" data-figma-frame="164:18772">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[18px] font-bold tracking-[-0.02em] text-[#111827]">{data.page_title}</h2>
          <p className="text-[13px] text-[#6b7280]">{data.page_subtitle}</p>
        </div>
        <span className="rounded-full bg-[#ebf2ff] px-3 py-1 text-[11px] font-semibold text-[#2563eb]">
          {data.semester_chip}
        </span>
      </div>
      <StAcademicsSectionCard title="Calendar" footer={<span>{data.month_footer}</span>}>
        <div className="flex items-center justify-between border-b border-[#e8ecf2] px-4 py-2">
          <button
            type="button"
            className="rounded p-1 hover:bg-[#f3f4f6]"
            onClick={() => onMonthChange(data.prev_month)}
            aria-label="Previous month"
          >
            <ChevronLeftIcon className="size-4" />
          </button>
          <button
            type="button"
            className="rounded p-1 hover:bg-[#f3f4f6]"
            onClick={() => onMonthChange(data.next_month)}
            aria-label="Next month"
          >
            <ChevronRightIcon className="size-4" />
          </button>
        </div>
        <div className="grid grid-cols-7 gap-1 px-3 py-3 text-center text-[11px] font-medium text-[#6b7280]">
          {data.weekday_labels.map((d) => (
            <div key={d}>{d}</div>
          ))}
        </div>
        <div className="space-y-1 px-3 pb-4">
          {data.weeks.map((week, wi) => (
            <div key={wi} className="grid grid-cols-7 gap-1">
              {week.map((cell) => {
                const iso = cell.anchor_date;
                const selected = selectedDate === iso;
                return (
                  <button
                    key={iso}
                    type="button"
                    disabled={!cell.in_month}
                    onClick={() => (cell.in_month ? onDaySelect(selected ? null : iso) : undefined)}
                    className={cn(
                      "flex min-h-[52px] flex-col items-center justify-center rounded-md text-[12px] transition-colors",
                      !cell.in_month && "opacity-30",
                      cell.in_month && DAY_TONE[cell.day_tone],
                      selected && "ring-2 ring-[#2563eb]",
                      cell.is_today && cell.in_month && "font-bold",
                    )}
                  >
                    <span>{cell.day_number ?? ""}</span>
                    {cell.in_month && cell.session_count > 0 ? (
                      <span className="text-[10px] opacity-80">{cell.session_count}</span>
                    ) : null}
                  </button>
                );
              })}
            </div>
          ))}
        </div>
      </StAcademicsSectionCard>
    </section>
  );
}

export function AttendanceCalendarHistoryContent({
  calendar,
  history,
  basePath,
  onFilterChange,
  onDownload,
  downloading,
}: {
  calendar: AttendanceCalendarPage;
  history: AttendanceSessionHistoryPage;
  basePath: string;
  onFilterChange: (patch: Record<string, string | undefined>) => void;
  onDownload: () => void;
  downloading: boolean;
}) {
  const [searchDraft, setSearchDraft] = useState(history.search_query ?? "");

  return (
    <div className="space-y-8">
      <AttendanceCalendarSection
        data={calendar}
        onMonthChange={(iso) => onFilterChange({ month: iso, session_date: undefined, page: "1" })}
        onDaySelect={(iso) => onFilterChange({ session_date: iso ?? undefined, page: "1" })}
        selectedDate={history.selected_session_date}
      />

      <StAcademicsPageBlock
        title={history.page_title}
        description={history.page_subtitle}
        figmaNode="164:19104"
        actions={
          <button
            type="button"
            className={STUDENT_BTN_PRIMARY}
            onClick={onDownload}
            disabled={downloading}
          >
            <DownloadIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>{downloading ? "Downloading…" : "Download"}</span>
          </button>
        }
      >
        <p className="text-[11px] text-[#9ca3af]">{history.snapshot_footer}</p>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-[#ebf2ff] px-3 py-1 text-[11px] font-semibold text-[#2563eb]">
            {history.semester_chip}
          </span>
          <label className="relative min-w-[200px] flex-1">
            <SearchIcon className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-[#9ca3af]" />
            <input
              className="h-9 w-full rounded-lg border border-[#dce3ec] pl-9 pr-3 text-[13px]"
              placeholder="Search subject"
              value={searchDraft}
              onChange={(e: ChangeEvent<HTMLInputElement>) => setSearchDraft(e.target.value)}
              onBlur={() => onFilterChange({ q: searchDraft || undefined, page: "1" })}
            />
          </label>
          <select
            className="h-9 rounded-lg border border-[#dce3ec] px-3 text-[13px]"
            value={history.selected_course_code ?? ""}
            onChange={(e) => onFilterChange({ course_code: e.target.value || undefined, page: "1" })}
          >
            {history.subject_options.map((o) => (
              <option key={o.value || "all"} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
          <select
            className="h-9 rounded-lg border border-[#dce3ec] px-3 text-[13px]"
            value={history.selected_status ?? ""}
            onChange={(e) => onFilterChange({ status: e.target.value || undefined, page: "1" })}
          >
            {history.status_options.map((o) => (
              <option key={o.value || "all"} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>

        <StAcademicsSectionCard title="Sessions" footer={<span>{history.table_footer}</span>}>
          {history.rows.length === 0 ? (
            <p className="px-4 py-8 text-center text-[13px] text-[#9ca3af]">No sessions match your filters.</p>
          ) : (
            <HistorySessionsTable data={history} basePath={basePath} />
          )}
        </StAcademicsSectionCard>
      </StAcademicsPageBlock>
    </div>
  );
}

export function AttendanceShortagesOverviewContent({
  data,
  onDownload,
  downloading,
}: {
  data: AttendanceShortagesOverviewPage;
  onDownload: () => void;
  downloading: boolean;
}) {
  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode="164:19465"
      actions={
        <button
          type="button"
          className={STUDENT_BTN_PRIMARY}
          onClick={onDownload}
          disabled={downloading}
        >
          <DownloadIcon className="size-3.5 stroke-[2]" aria-hidden />
          <span>{downloading ? "Downloading…" : "Download"}</span>
        </button>
      }
    >
      <StAcademicsSectionCard title="Shortage" footer={<span>{data.table_footer}</span>}>
        {data.rows.length === 0 ? (
          <p className="px-4 py-8 text-center text-[13px] text-[#9ca3af]">
            No subjects below {data.required_percentage}% right now.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-[13px]">
              <thead>
                <tr className="border-b border-[#e8ecf2] text-[11px] font-medium uppercase tracking-wide text-[#6b7280]">
                  <th className="px-4 py-2.5">Subject</th>
                  <th className="px-4 py-2.5">Current</th>
                  <th className="px-4 py-2.5">Required</th>
                  <th className="px-4 py-2.5">Extra classes needed</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#e8ecf2]">
                {data.rows.map((row) => (
                  <tr key={`${row.course_code}-${row.section}`}>
                    <td className="px-4 py-3 font-medium">{row.subject_label}</td>
                    <td className="px-4 py-3">
                      {row.current_percentage != null ? `${row.current_percentage}%` : "—"}
                    </td>
                    <td className="px-4 py-3">{row.required_percentage}%</td>
                    <td className="px-4 py-3">{row.extra_classes_needed ?? "—"}</td>
                    <td className="px-4 py-3">
                      <StAcademicsOutcomeBadge label={row.status_label} tone={row.status_tone} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link href={row.detail_path} className={cn(STUDENT_BTN_OUTLINE, "h-8 px-3 text-[11px]")}>
                        View →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </StAcademicsSectionCard>
      <div className="rounded-md border border-[#bfdbfe] bg-[#eff6ff] px-4 py-3 text-[12px] text-[#1e40af]">
        <p className="font-semibold">{data.policy_note_title}</p>
        <p className="mt-1 font-normal opacity-90">{data.policy_note_body}</p>
      </div>
    </StAcademicsPageBlock>
  );
}

export function AttendanceShortageDetailContent({ data }: { data: AttendanceShortageDetailPage }) {
  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode="164:19766"
      belowDescription={
        <Link href="/student/attendance/shortages" className="text-[13px] font-medium text-[#245dd8] hover:underline">
          ← Back to shortage overview
        </Link>
      }
      actions={
        data.report_discrepancy_available ? (
          <Link href="/student/attendance/requests?new=1&flow=checklist" className={STUDENT_BTN_PRIMARY}>
            <FilePenIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>Report discrepancy</span>
          </Link>
        ) : null
      }
    >
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(240px,300px)]">
        <StAcademicsSectionCard title="Calculation">
          <div className="grid grid-cols-2 gap-4 p-5 sm:grid-cols-3">
            <StAcademicsDetailField label="Attended" value={String(data.attended_count)} />
            <StAcademicsDetailField label="Conducted" value={String(data.sessions_conducted)} />
            <StAcademicsDetailField
              label="Current"
              value={data.current_percentage != null ? `${data.current_percentage}%` : "—"}
            />
            <StAcademicsDetailField label="Required" value={`${data.required_percentage}%`} />
            <StAcademicsDetailField label="Remaining sessions" value={String(data.remaining_sessions)} />
            <StAcademicsDetailField
              label="Classes needed"
              value={data.classes_needed != null ? String(data.classes_needed) : "—"}
            />
          </div>
        </StAcademicsSectionCard>
        <StAcademicsSectionCard title="Required">
          <div className="space-y-4 p-5">
            {data.projections.map((p) => (
              <div key={p.label}>
                <div className="flex items-center justify-between text-[12px]">
                  <span className="font-medium text-[#172b45]">{p.label}</span>
                  <span className="text-[#6b7280]">{p.detail}</span>
                </div>
                {p.percentage != null ? (
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#eef1f5]">
                    <div
                      className={cn("h-full rounded-full", BAR_TONE[p.bar_tone] ?? BAR_TONE.info)}
                      style={{ width: `${Math.min(100, p.percentage)}%` }}
                    />
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </StAcademicsSectionCard>
      </div>
    </StAcademicsPageBlock>
  );
}