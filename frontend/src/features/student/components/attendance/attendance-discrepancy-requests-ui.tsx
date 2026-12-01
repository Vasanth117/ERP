"use client";

import Link from "next/link";
import { type ChangeEvent, useEffect, useMemo, useState } from "react";

import { ChevronLeftIcon } from "@/components/icons/erp/generated/chevron-left";
import { LockIcon } from "@/components/icons/erp/generated/lock";
import { PlusIcon } from "@/components/icons/erp/generated/plus";
import { SendIcon } from "@/components/icons/erp/generated/send";
import { XIcon } from "@/components/icons/erp/generated/x";
import { CollegeAdminIcon } from "@/features/college-admin/components/layout/college-admin-icon";
import {
  StAcademicsOutcomeBadge,
  StAcademicsPageBlock,
  StAcademicsSectionCard,
} from "@/features/student/components/ui/student-academics-figma-ui";
import { STUDENT_BTN_OUTLINE, STUDENT_BTN_PRIMARY } from "@/features/student/components/ui/student-portal-tokens";
import type {
  AttendanceDiscrepancyRequestsPage,
  AttendanceDiscrepancySubmitPage,
  DiscrepancyRequestHistoryRow,
  DiscrepancyRequestTimelineStep,
} from "@/features/student/types/attendance";
import { cn } from "@/lib/utils";

const TIMELINE_DOT: Record<string, string> = {
  success: "bg-[#1f7a45]",
  warning: "bg-[#c2410c]",
  danger: "bg-[#dc2626]",
  muted: "bg-[#9ca3af]",
};

function LockedField({ label, value }: { label: string; value: string }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-[11px] text-[#6b7280]">{label}</span>
      <span className="flex h-10 items-center gap-2 rounded-lg border border-[#dce3ec] bg-[#f9fafb] px-3 text-[13px] text-[#374151]">
        <LockIcon className="size-3.5 text-[#9ca3af]" aria-hidden />
        <span className="truncate">{value}</span>
      </span>
    </label>
  );
}

function TimelinePanel({
  displayId,
  steps,
}: {
  displayId: string | null;
  steps: DiscrepancyRequestTimelineStep[];
}) {
  if (!displayId) {
    return (
      <div className="flex min-h-[200px] items-center justify-center px-4 text-[13px] text-[#9ca3af]">
        Select a request to view progress.
      </div>
    );
  }
  return (
    <div className="space-y-4 p-5">
      <p className="text-[13px] font-semibold text-[#172b45]">{displayId}</p>
      <ol className="space-y-0">
        {steps.map((step, i) => (
          <li key={step.label} className="flex gap-3">
            <div className="flex flex-col items-center">
              <span
                className={cn(
                  "size-2.5 rounded-full",
                  TIMELINE_DOT[step.step_tone] ?? TIMELINE_DOT.muted,
                  !step.reached && "opacity-40",
                )}
              />
              {i < steps.length - 1 ? (
                <span className="my-0.5 min-h-[28px] w-px flex-1 bg-[#dce3ec]" aria-hidden />
              ) : null}
            </div>
            <div className="pb-5">
              <p className="text-[13px] font-medium text-[#172b45]">{step.label}</p>
              <p className="text-[12px] text-[#6b7280]">{step.detail}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function AttendanceDiscrepancyChecklistSection({
  data,
  sessionId,
  onSessionChange,
  onContinue,
  onCancel,
}: {
  data: AttendanceDiscrepancySubmitPage;
  sessionId: string;
  onSessionChange: (id: string) => void;
  onContinue: () => void;
  onCancel: () => void;
}) {
  const [checked, setChecked] = useState<Record<number, boolean>>({});

  useEffect(() => {
    setChecked({});
  }, [sessionId, data.checklist_items.length]);

  const selectedSession = useMemo(
    () => data.eligible_sessions.find((s) => s.session_id === sessionId),
    [data.eligible_sessions, sessionId],
  );

  const allChecked =
    data.checklist_items.length > 0 && data.checklist_items.every((_, i) => checked[i]);
  const canContinue = Boolean(sessionId) && allChecked;

  let continueHint = "Select a session and confirm every declaration to continue.";
  if (sessionId && !allChecked) continueHint = "Confirm every declaration to continue.";
  if (!sessionId && data.eligible_sessions.length === 0) {
    continueHint = "No sessions available yet.";
  }

  return (
    <StAcademicsPageBlock
      title={data.checklist_page_title}
      description={data.checklist_page_subtitle}
      figmaNode={data.checklist_figma_node}
      actions={
        <div className="flex flex-wrap gap-2">
          <button type="button" className={STUDENT_BTN_OUTLINE} onClick={onCancel}>
            <XIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>Cancel</span>
          </button>
          <button
            type="button"
            className={STUDENT_BTN_PRIMARY}
            onClick={onContinue}
            disabled={!canContinue}
            title={!canContinue ? continueHint : undefined}
          >
            Continue
          </button>
        </div>
      }
    >
      <StAcademicsSectionCard title="Session">
        <div className="space-y-4 p-5">
          {data.eligible_sessions.length === 0 ? (
            <div className="space-y-2 text-[13px] text-[#6b7280]">
              <p>{data.eligible_sessions_hint ?? "No sessions are available for a new request yet."}</p>
              <Link href="/student/attendance/calendar-history" className="font-medium text-[#245dd8] hover:underline">
                Open Calendar &amp; history →
              </Link>
            </div>
          ) : (
            <>
              <label className="block space-y-1.5">
                <span className="text-[11px] text-[#6b7280]">Choose session</span>
                <select
                  className="h-10 w-full max-w-md rounded-lg border border-[#dce3ec] px-3 text-[13px]"
                  value={sessionId}
                  onChange={(e) => onSessionChange(e.target.value)}
                >
                  <option value="">Select a session</option>
                  {data.eligible_sessions.map((s) => (
                    <option key={s.session_id} value={s.session_id}>
                      {s.subject_label} · {s.short_date_label} · Recorded: {s.recorded_status_label}
                    </option>
                  ))}
                </select>
              </label>
              {selectedSession ? (
                <dl className="grid max-w-md grid-cols-2 gap-3 rounded-lg border border-[#e8ecf2] bg-[#f8fafc] p-3 text-[12px]">
                  <div>
                    <dt className="text-[#9ca3af]">Subject</dt>
                    <dd className="font-medium text-[#172b45]">{selectedSession.subject_label}</dd>
                  </div>
                  <div>
                    <dt className="text-[#9ca3af]">Date</dt>
                    <dd className="font-medium text-[#172b45]">{selectedSession.date_label}</dd>
                  </div>
                  <div className="col-span-2">
                    <dt className="text-[#9ca3af]">Recorded status</dt>
                    <dd className="font-medium text-[#172b45]">{selectedSession.recorded_status_label}</dd>
                  </div>
                </dl>
              ) : null}
            </>
          )}
        </div>
      </StAcademicsSectionCard>

      <StAcademicsSectionCard title="Declaration">
        <p className="border-b border-[#e8ecf2] px-5 py-2 text-[11px] text-[#6b7280]">
          Pulled from college policy for your selected session where applicable.
        </p>
        <ul className="divide-y divide-[#e8ecf2]">
          {data.checklist_items.map((item, index) => (
            <li key={`${index}-${item}`} className="flex items-start gap-3 px-5 py-3.5">
              <input
                type="checkbox"
                className="mt-0.5 size-4 rounded border-[#dce3ec]"
                checked={Boolean(checked[index])}
                onChange={(e) => setChecked((prev) => ({ ...prev, [index]: e.target.checked }))}
              />
              <span className="text-[13px] text-[#172b45]">{item}</span>
            </li>
          ))}
        </ul>
        {!canContinue ? (
          <p className="border-t border-[#e8ecf2] px-5 py-3 text-[12px] text-[#6b7280]">{continueHint}</p>
        ) : null}
      </StAcademicsSectionCard>
    </StAcademicsPageBlock>
  );
}

export function AttendanceDiscrepancySubmitSection({
  data,
  onCancel,
  onBack,
  onSubmit,
  submitting,
}: {
  data: AttendanceDiscrepancySubmitPage;
  onCancel: () => void;
  onBack: () => void;
  onSubmit: (payload: { claimed_status: string; reason: string }) => void;
  submitting: boolean;
}) {
  const [expected, setExpected] = useState(data.default_expected_status);
  const [reason, setReason] = useState("");

  useEffect(() => {
    setExpected(data.default_expected_status);
    setReason("");
  }, [data.session_id, data.default_expected_status]);

  const subtitle = data.context_subtitle ?? "—";

  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={subtitle}
      figmaNode={data.checklist_figma_node}
      belowDescription={
        <button type="button" className="inline-flex items-center gap-1 text-[13px] font-medium text-[#245dd8]" onClick={onCancel}>
          <ChevronLeftIcon className="size-4" aria-hidden />
          Back to checklist
        </button>
      }
      actions={
        <div className="flex flex-wrap gap-2">
          <button type="button" className={STUDENT_BTN_OUTLINE} onClick={onBack} disabled={submitting}>
            <XIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>Cancel</span>
          </button>
          <button
            type="button"
            className={STUDENT_BTN_PRIMARY}
            disabled={submitting || reason.trim().length < 10 || !data.session_id}
            onClick={() =>
              onSubmit({
                claimed_status: expected,
                reason: reason.trim(),
              })
            }
          >
            <SendIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>{submitting ? "Submitting…" : "Submit"}</span>
          </button>
        </div>
      }
    >
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(240px,300px)]">
        <StAcademicsSectionCard title="Request">
          <div className="space-y-4 p-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <LockedField label="Subject" value={data.subject_label ?? "—"} />
              <LockedField label="Date" value={data.session_date_label ?? "—"} />
              <LockedField label="Recorded status" value={data.recorded_status_label ?? "—"} />
              <label className="block space-y-1.5">
                <span className="text-[11px] text-[#6b7280]">
                  Expected status<span className="text-[#dc2626]">*</span>
                </span>
                <select
                  className="h-10 w-full rounded-lg border border-[#dce3ec] px-3 text-[13px]"
                  value={expected}
                  onChange={(e) => setExpected(e.target.value)}
                >
                  {data.expected_status_options.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label className="block space-y-1.5">
              <span className="text-[11px] text-[#6b7280]">
                Explanation<span className="text-[#dc2626]">*</span>
              </span>
              <textarea
                className="min-h-[100px] w-full rounded-lg border border-[#dce3ec] px-3 py-2 text-[13px]"
                value={reason}
                onChange={(e: ChangeEvent<HTMLTextAreaElement>) => setReason(e.target.value)}
                placeholder="I attended the class; I was seated in the second row."
              />
            </label>
            <LockedField label="Supporting file" value={data.supporting_file_label} />
          </div>
        </StAcademicsSectionCard>
        <StAcademicsSectionCard title="Review">
          <div className="space-y-1">
            <div className="flex gap-3 border-b border-[#e8ecf2] px-5 py-4 last:border-b-0">
              <CollegeAdminIcon name="user" size={18} className="mt-0.5 text-[#6b7280]" />
              <div>
                <p className="text-[13px] font-medium text-[#172b45]">Reviewer</p>
                <p className="text-[12px] text-[#6b7280]">{data.reviewer_name ?? "Faculty reviewer"}</p>
              </div>
            </div>
            <div className="flex gap-3 px-5 py-4">
              <CollegeAdminIcon name="clock" size={18} className="mt-0.5 text-[#6b7280]" />
              <div>
                <p className="text-[13px] font-medium text-[#172b45]">Decision time</p>
                <p className="text-[12px] text-[#6b7280]">{data.decision_time_label}</p>
              </div>
            </div>
          </div>
        </StAcademicsSectionCard>
      </div>
    </StAcademicsPageBlock>
  );
}

function RequestRow({
  row,
  selected,
  onSelect,
}: {
  row: DiscrepancyRequestHistoryRow;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <tr
      className={cn("cursor-pointer text-[#172b45]", selected && "bg-[#f8fafc]")}
      onClick={onSelect}
    >
      <td className="px-4 py-3 font-semibold">{row.display_request_id}</td>
      <td className="px-4 py-3">{row.subject_label}</td>
      <td className="px-4 py-3">{row.session_date_label}</td>
      <td className="px-4 py-3">{row.expected_status_label}</td>
      <td className="px-4 py-3">
        <StAcademicsOutcomeBadge label={row.status_label} tone={row.status_tone} />
      </td>
    </tr>
  );
}

export function AttendanceDiscrepancyHistorySection({
  data,
  selectedRequestId,
  onSelectRequest,
  onNewRequest,
}: {
  data: AttendanceDiscrepancyRequestsPage;
  selectedRequestId: string | null;
  onSelectRequest: (id: string) => void;
  onNewRequest: () => void;
}) {
  const selectedRow = useMemo(
    () => data.rows.find((r) => r.request_id === selectedRequestId) ?? data.rows[0],
    [data.rows, selectedRequestId],
  );

  const timeline = selectedRow?.timeline ?? data.selected_timeline;
  const displayId = selectedRow?.display_request_id ?? data.selected_display_request_id;

  return (
    <StAcademicsPageBlock
      title={data.page_title}
      description={data.page_subtitle}
      figmaNode={data.history_figma_node}
      actions={
        data.new_request_available ? (
          <button type="button" className={STUDENT_BTN_PRIMARY} onClick={onNewRequest}>
            <PlusIcon className="size-3.5 stroke-[2]" aria-hidden />
            <span>New request</span>
          </button>
        ) : null
      }
    >
      <p className="text-[11px] text-[#9ca3af]">{data.snapshot_footer}</p>
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(240px,300px)]">
        <StAcademicsSectionCard title="Requests" footer={<span>{data.table_footer}</span>}>
          {data.rows.length === 0 ? (
            <p className="px-4 py-8 text-center text-[13px] text-[#9ca3af]">No requests yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-[13px]">
                <thead>
                  <tr className="border-b border-[#e8ecf2] text-[11px] font-medium uppercase tracking-wide text-[#6b7280]">
                    <th className="px-4 py-2.5">Request</th>
                    <th className="px-4 py-2.5">Subject</th>
                    <th className="px-4 py-2.5">Date</th>
                    <th className="px-4 py-2.5">Expected</th>
                    <th className="px-4 py-2.5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#e8ecf2]">
                  {data.rows.map((row) => (
                    <RequestRow
                      key={row.request_id}
                      row={row}
                      selected={row.request_id === (selectedRow?.request_id ?? null)}
                      onSelect={() => onSelectRequest(row.request_id)}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </StAcademicsSectionCard>
        <StAcademicsSectionCard title="Progress">
          <TimelinePanel displayId={displayId ?? null} steps={timeline} />
        </StAcademicsSectionCard>
      </div>
    </StAcademicsPageBlock>
  );
}