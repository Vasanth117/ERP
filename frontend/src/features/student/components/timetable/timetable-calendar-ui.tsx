"use client";

import { StAcademicsOutcomeBadge, StAcademicsSectionCard } from "@/features/student/components/ui/student-academics-figma-ui";
import type {
  TimetableAcademicCalendarPage,
  TimetableCalendarKeyDateRow,
  TimetableHolidayEventCalendarPage,
  TimetableHolidayEventRow,
} from "@/features/student/types/timetable";
import { cn } from "@/lib/utils";

const HEADER_CELL = "text-[11px] font-medium uppercase tracking-wide text-[#9ca3af]";
const BODY_CELL = "py-3 text-[13px] text-[#172b45]";
const ROW_BORDER = "border-b border-[#f1f5f9] last:border-b-0";

export function TimetableKeyDatesTable({
  headers,
  rows,
}: {
  headers: string[];
  rows: TimetableCalendarKeyDateRow[];
}) {
  return (
    <div className="overflow-x-auto px-5">
      <table className="w-full min-w-[520px] border-collapse text-left">
        <thead>
          <tr className={ROW_BORDER}>
            {headers.map((h) => (
              <th key={h} className={cn(HEADER_CELL, "pb-2 pr-4 font-semibold first:min-w-[160px]")}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.event_id} className={ROW_BORDER}>
              <td className={cn(BODY_CELL, "pr-4 font-medium")}>{row.event_name}</td>
              <td className={cn(BODY_CELL, "pr-4 whitespace-nowrap text-[#6b7280]")}>{row.start_label}</td>
              <td className={cn(BODY_CELL, "pr-4 whitespace-nowrap text-[#6b7280]")}>{row.end_label}</td>
              <td className={cn(BODY_CELL, "pr-2")}>
                <StAcademicsOutcomeBadge label={row.type_label} tone={row.type_tone} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function TimetableHolidayEventsTable({
  headers,
  rows,
}: {
  headers: string[];
  rows: TimetableHolidayEventRow[];
}) {
  return (
    <div className="overflow-x-auto px-5">
      <table className="w-full min-w-[400px] border-collapse text-left">
        <thead>
          <tr className={ROW_BORDER}>
            {headers.map((h) => (
              <th key={h} className={cn(HEADER_CELL, "pb-2 pr-4 font-semibold")}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.event_id} className={ROW_BORDER}>
              <td className={cn(BODY_CELL, "w-[120px] pr-4 whitespace-nowrap text-[#6b7280]")}>{row.date_label}</td>
              <td className={cn(BODY_CELL, "pr-4 font-medium")}>{row.name}</td>
              <td className={cn(BODY_CELL, "pr-2")}>
                <StAcademicsOutcomeBadge label={row.type_label} tone={row.type_tone} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function TimetableAcademicCalendarSection({
  data,
  onLoadMore,
  loadingMore,
}: {
  data: TimetableAcademicCalendarPage;
  onLoadMore?: () => void;
  loadingMore?: boolean;
}) {
  return (
    <StAcademicsSectionCard title={data.panel_title} footer={<span>{data.list_footer}</span>}>
      {data.rows.length === 0 ? (
        <p className="px-5 py-8 text-center text-[13px] text-[#9ca3af]">No key dates published for this semester yet.</p>
      ) : (
        <>
          <TimetableKeyDatesTable headers={data.table_headers} rows={data.rows} />
          {data.has_more && onLoadMore ? (
            <div className="border-t border-[#f1f5f9] px-5 py-3">
              <button
                type="button"
                onClick={onLoadMore}
                disabled={loadingMore}
                className="text-[13px] font-medium text-[#2563eb] hover:underline disabled:opacity-50"
              >
                {loadingMore ? "Loading…" : "Show more"}
              </button>
            </div>
          ) : null}
        </>
      )}
    </StAcademicsSectionCard>
  );
}

export function TimetableHolidayCalendarSection({
  data,
  onLoadMore,
  loadingMore,
}: {
  data: TimetableHolidayEventCalendarPage;
  onLoadMore?: () => void;
  loadingMore?: boolean;
}) {
  return (
    <StAcademicsSectionCard title={data.panel_title} footer={<span>{data.list_footer}</span>}>
      {data.rows.length === 0 ? (
        <p className="px-5 py-8 text-center text-[13px] text-[#9ca3af]">No upcoming holidays or campus events.</p>
      ) : (
        <>
          <TimetableHolidayEventsTable headers={data.table_headers} rows={data.rows} />
          {data.has_more && onLoadMore ? (
            <div className="border-t border-[#f1f5f9] px-5 py-3">
              <button
                type="button"
                onClick={onLoadMore}
                disabled={loadingMore}
                className="text-[13px] font-medium text-[#2563eb] hover:underline disabled:opacity-50"
              >
                {loadingMore ? "Loading…" : "Show more"}
              </button>
            </div>
          ) : null}
        </>
      )}
    </StAcademicsSectionCard>
  );
}