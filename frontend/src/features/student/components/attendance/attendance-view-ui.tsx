"use client";

import Link from "next/link";

import { DownloadIcon } from "@/components/icons/erp/generated/download";
import { FilePenIcon } from "@/components/icons/erp/generated/file-pen";
import {
  CollegeAdminDashboardKpiCard,
  CollegeAdminKpiGrid,
} from "@/features/college-admin/components/ui/college-admin-kpi-card";
import {
  StAcademicsDetailField,
  StAcademicsOutcomeBadge,
  StAcademicsPageBlock,
  StAcademicsSectionCard,
  displayOrDash,
} from "@/features/student/components/ui/student-academics-figma-ui";
import { StNoticeBanner } from "@/features/student/components/ui/student-dashboard-ui";
import { STUDENT_BTN_OUTLINE, STUDENT_BTN_PRIMARY } from "@/features/student/components/ui/student-portal-tokens";
import type {
  AttendanceOverviewPage,
  AttendanceSubjectDetailPage,
  AttendanceSubjectsPage,
  AttendanceTrendPoint,
} from "@/features/student/types/attendance";
import { cn } from "@/lib/utils";

const TREND_BAR: Record<string, string> = {
  success: "bg-[#1f7a45]",
  info: "bg-[#2563eb]",
  warning: "bg-[#b45309]",
  muted: "bg-[#6b7280]",
};

function formatPercent(value: number | null | undefined): string {
  if (value == null) return "—";
  return `${value.toFixed(1)}%`;
}

function AttendanceTrendBar({ point }: { point: AttendanceTrendPoint }) {
  const pct = point.percentage ?? 0;
  const width = Math.min(100, Math.max(0, pct));
  return (
    <div className="flex items-center gap-3">
      <span className="w-8 shrink-0 text-[12px] font-medium text-[#6b7280]">{point.month_label}</span>
      <div className="min-w-0 flex-1">
        <div className="h-2 overflow-hidden rounded-full bg-[#eef1f5]">
          <div
            className={cn("h-full rounded-full", TREND_BAR[point.bar_tone] ?? TREND_BAR.muted)}
            style={{ width: `${width}%` }}
          />
        </div>
      </div>
      <span className="w-10 shrink-0 text-right text-[12px] font-semibold text-[#172b45]">
        {point.percentage != null ? `${Math.round(point.percentage)}%` : "—"}
      </span>
    </div>
  );
}

export function AttendanceOverviewContent({
  data,
  onDownload,
  downloading,
}: {
  data: AttendanceOverviewPage;
  onDownload: () => void;
  downloading: boolean;
}) {
  const { dashboard_kpis: dk, overall_summary: os } = data;

  return (
  <div className="space-y-6">
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode="164:17400"
      actions={
        data.raise_correction_available ? (
          <Link href="/student/attendance/requests?new=1&flow=checklist" className={STUDENT_BTN_PRIMARY}>
            <FilePenIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>Raise correction request</span>
          </Link>
        ) : null
      }
    >
      {data.shortage_alert ? (
        <StNoticeBanner
          title={data.shortage_alert.title}
          description={data.shortage_alert.description}
          href={data.shortage_alert.href}
          linkLabel={data.shortage_alert.link_label}
        />
      ) : null}

      <CollegeAdminKpiGrid className="grid-cols-2 gap-3 lg:grid-cols-4">
        <CollegeAdminDashboardKpiCard
          label="Overall"
          value={formatPercent(dk.overall_percentage)}
          index={0}
          kpiKey="st06-overall"
        />
        <CollegeAdminDashboardKpiCard
          label="Sessions held"
          value={String(dk.sessions_conducted)}
          index={1}
          kpiKey="st06-sessions"
        />
        <CollegeAdminDashboardKpiCard
          label="Attended"
          value={String(dk.attended_count)}
          index={2}
          kpiKey="st06-attended"
        />
        <CollegeAdminDashboardKpiCard
          label="Absent"
          value={String(dk.absent_count)}
          index={3}
          kpiKey="st06-absent"
        />
      </CollegeAdminKpiGrid>
    </StAcademicsPageBlock>

    <section className="space-y-4" data-figma-frame="164:17770">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-[18px] font-bold tracking-[-0.02em] text-[#111827]">
            Overall Attendance Summary
          </h2>
          <p className="mt-1 text-[13px] text-[#6b7280]">All subjects combined</p>
        </div>
        <button
          type="button"
          className={STUDENT_BTN_PRIMARY}
          disabled={downloading}
          onClick={onDownload}
        >
          <DownloadIcon className="size-3.5 stroke-[2]" aria-hidden />
          <span>{downloading ? "Preparing…" : "Download"}</span>
        </button>
      </header>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(220px,280px)]">
        <StAcademicsSectionCard title="Summary">
          <div className="grid grid-cols-2 gap-x-6 gap-y-4 p-5 sm:grid-cols-3">
            <StAcademicsDetailField label="Sessions conducted" value={String(os.sessions_conducted)} />
            <StAcademicsDetailField label="Attended" value={String(os.attended_count)} />
            <StAcademicsDetailField label="Absent" value={String(os.absent_count)} />
            <StAcademicsDetailField label="Approved leave" value={String(os.approved_leave_count)} />
            <StAcademicsDetailField label="Overall" value={formatPercent(os.overall_percentage)} />
            <StAcademicsDetailField label="Required" value={`${os.required_percentage}%`} />
          </div>
        </StAcademicsSectionCard>

        <StAcademicsSectionCard title="Trend">
          <div className="space-y-3 p-5">
            {data.trend_points.length === 0 ? (
              <p className="text-center text-[13px] text-[#9ca3af]">No monthly data yet.</p>
            ) : (
              data.trend_points.map((point) => (
                <AttendanceTrendBar key={point.month_label} point={point} />
              ))
            )}
          </div>
        </StAcademicsSectionCard>
      </div>

      <footer className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#9ca3af]">
        <span>{data.disclaimer}</span>
        <span>{data.snapshot_footer}</span>
      </footer>
    </section>
  </div>
  );
}

export function AttendanceSubjectsTable({ data }: { data: AttendanceSubjectsPage }) {
  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode="164:1841"
    >
      <StAcademicsSectionCard title="Subject-wise attendance" footer={<span>{data.table_footer}</span>}>
        {data.rows.length === 0 ? (
          <p className="px-4 py-8 text-center text-[13px] text-[#9ca3af]">No subjects in your enrollment.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[800px] text-left text-[13px]">
              <thead>
                <tr className="border-b border-[#e8ecf2] text-[11px] font-medium uppercase tracking-wide text-[#6b7280]">
                  <th className="px-4 py-2.5">Code</th>
                  <th className="px-4 py-2.5">Subject</th>
                  <th className="px-4 py-2.5">Attended</th>
                  <th className="px-4 py-2.5">Missed</th>
                  <th className="px-4 py-2.5">Percentage</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#e8ecf2]">
                {data.rows.map((row) => (
                  <tr key={`${row.course_code}-${row.section}`} className="text-[#172b45] hover:bg-[#f9fafb]">
                    <td className="px-4 py-3 font-medium text-[#172b45]">{row.course_code}</td>
                    <td className="px-4 py-3">{row.subject_label}</td>
                    <td className="px-4 py-3">
                      {row.attended_count} / {row.sessions_held}
                    </td>
                    <td className="px-4 py-3">{row.missed_count}</td>
                    <td className="px-4 py-3">
                      {row.percentage != null ? `${Math.round(row.percentage)}%` : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <StAcademicsOutcomeBadge label={row.status_label} tone={row.status_tone} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={row.detail_path}
                        className={cn(STUDENT_BTN_OUTLINE, "h-8 px-3 text-[11px]")}
                        aria-label={`View attendance for ${row.subject_label}`}
                      >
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
    </StAcademicsPageBlock>
  );
}

export function AttendanceSubjectDetailContent({ data }: { data: AttendanceSubjectDetailPage }) {
  const basePath = `/student/attendance/subjects/${encodeURIComponent(data.course_code)}?section=${encodeURIComponent(data.section)}`;

  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode="164:18078"
      belowDescription={
        <Link
          href="/student/attendance/subjects"
          className="inline-flex items-center gap-1 text-[13px] font-medium text-[#245dd8] hover:underline"
        >
          ← Back to subjects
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
      <CollegeAdminKpiGrid className="grid-cols-2 gap-3 lg:grid-cols-4">
        <CollegeAdminDashboardKpiCard
          label="Percentage"
          value={data.percentage != null ? `${Math.round(data.percentage)}%` : "—"}
          hint={data.percentage_hint ?? undefined}
          hintTone={data.percentage_hint_tone === "warning" ? "warning" : undefined}
          index={0}
          kpiKey="st06-subject-pct"
        />
        <CollegeAdminDashboardKpiCard
          label="Attended"
          value={`${data.attended_count} of ${data.sessions_held}`}
          index={1}
          kpiKey="st06-subject-attended"
        />
        <CollegeAdminDashboardKpiCard
          label="Missed"
          value={String(data.missed_count)}
          index={2}
          kpiKey="st06-subject-missed"
        />
        <CollegeAdminDashboardKpiCard
          label="Approved leave"
          value={String(data.approved_leave_count)}
          index={3}
          kpiKey="st06-subject-leave"
        />
      </CollegeAdminKpiGrid>

      <StAcademicsSectionCard title="Sessions" footer={<span>{data.table_footer}</span>}>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-[13px]">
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
              {data.session_rows.map((row) => (
                <tr key={row.session_id} className="text-[#172b45]">
                  <td className="px-4 py-3">{row.date_label}</td>
                  <td className="px-4 py-3">{displayOrDash(row.time_label)}</td>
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
        {data.total_pages > 1 ? (
          <div className="flex items-center justify-end gap-2 border-t border-[#e8ecf2] px-4 py-3">
            {data.page > 1 ? (
              <Link
                href={`${basePath}&page=${data.page - 1}`}
                className="rounded border border-[#dce3ec] px-2 py-1 text-[12px] font-medium text-[#374151] hover:bg-[#f9fafb]"
              >
                Previous
              </Link>
            ) : null}
            <span className="text-[12px] text-[#6b7280]">
              Page {data.page} of {data.total_pages}
            </span>
            {data.page < data.total_pages ? (
              <Link
                href={`${basePath}&page=${data.page + 1}`}
                className="rounded border border-[#dce3ec] px-2 py-1 text-[12px] font-medium text-[#374151] hover:bg-[#f9fafb]"
              >
                Next
              </Link>
            ) : null}
          </div>
        ) : null}
      </StAcademicsSectionCard>
    </StAcademicsPageBlock>
  );
}