"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { XIcon } from "@/components/icons/erp/generated/x";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  CollegeAdminPrimaryButton,
  CollegeAdminSecondaryButton,
} from "@/features/college-admin/components/ui/college-admin-action-button";
import { QueryState } from "@/features/college-admin/components/ui/query-state";
import { useHrOnboardingCreatePage, useStartHrOnboarding } from "@/features/college-admin/hooks/use-hr-recruitment-create";

type Props = { open: boolean; onClose: () => void };

export function HrOnboardingCreateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useHrOnboardingCreatePage(open);
  const start = useStartHrOnboarding();

  const [userId, setUserId] = useState("");
  const [joiningDate, setJoiningDate] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !data) return;
    setUserId(data.employee_options[0]?.student_user_id ?? "");
    setJoiningDate("");
    setFormError(null);
  }, [data, open]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!userId) {
      setFormError("Select an employee.");
      return;
    }
    try {
      await start.mutateAsync({
        user_id: userId,
        joining_date: joiningDate || undefined,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not start onboarding.");
    }
  };

  if (!open) return null;

  const selectClass =
    "h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]";

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div className="relative z-10 flex max-h-[90vh] w-full max-w-md flex-col rounded-xl border border-[#e5e7eb] bg-white shadow-xl">
        <div className="flex shrink-0 items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New onboarding"}</h2>
            <p className="mt-0.5 text-[13px] text-[#6b7280]">{data?.modal_subtitle}</p>
          </div>
          <button type="button" className="rounded-md p-1 text-[#6b7280] hover:bg-[#f3f4f6]" onClick={onClose}>
            <XIcon className="size-5" />
          </button>
        </div>

        <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
          {data ? (
            <div className="flex-1 space-y-4 overflow-y-auto px-6 py-5">
              <div>
                <Label className="text-[13px] text-[#374151]">{data.employee_label}</Label>
                {data.employee_options.length ? (
                  <select className={selectClass} value={userId} onChange={(e) => setUserId(e.target.value)}>
                    {data.employee_options.map((opt) => (
                      <option key={opt.student_user_id} value={opt.student_user_id}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                ) : (
                  <p className="mt-1 text-[13px] text-[#6b7280]">No employees available for onboarding.</p>
                )}
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.joining_date_label}</Label>
                <Input
                  type="date"
                  value={joiningDate}
                  onChange={(e) => setJoiningDate(e.target.value)}
                  className="mt-1"
                />
              </div>
              {formError ? <p className="text-[13px] text-rose-600">{formError}</p> : null}
            </div>
          ) : null}
        </QueryState>

        <div className="flex shrink-0 justify-end gap-2 border-t border-[#f1f5f9] px-6 py-4">
          <CollegeAdminSecondaryButton type="button" onClick={onClose}>
            Cancel
          </CollegeAdminSecondaryButton>
          <CollegeAdminPrimaryButton
            type="button"
            disabled={start.isPending || !data?.employee_options.length}
            onClick={() => void handleSubmit()}
          >
            {start.isPending ? "Starting…" : data?.submit_label ?? "Start onboarding"}
          </CollegeAdminPrimaryButton>
        </div>
      </div>
    </div>,
    document.body,
  );
}