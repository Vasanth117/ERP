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
import {
  useConcessionCreatePage,
  useCreateConcessionRequest,
} from "@/features/college-admin/hooks/use-finance-aid-create";

type Props = { open: boolean; onClose: () => void };

export function ConcessionRequestModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useConcessionCreatePage(open);
  const create = useCreateConcessionRequest();
  const [studentUserId, setStudentUserId] = useState("");
  const [title, setTitle] = useState("");
  const [amount, setAmount] = useState("");
  const [percent, setPercent] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setStudentUserId("");
      setTitle("");
      setAmount("");
      setPercent("");
      setFormError(null);
    }
  }, [open]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!studentUserId || !title.trim()) {
      setFormError("Select a student and enter a title.");
      return;
    }
    const amt = Number(amount);
    if (!Number.isFinite(amt) || amt < 0) {
      setFormError("Enter a valid amount.");
      return;
    }
    try {
      await create.mutateAsync({
        student_user_id: studentUserId,
        title: title.trim(),
        amount: amt,
        percent: percent ? Number(percent) || undefined : undefined,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not submit request.");
    }
  };

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div className="relative z-10 w-full max-w-md rounded-xl border border-[#e5e7eb] bg-white shadow-xl">
        <div className="flex items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New concession request"}</h2>
            <p className="mt-0.5 text-[13px] text-[#6b7280]">{data?.modal_subtitle}</p>
          </div>
          <button type="button" className="rounded-md p-1 text-[#6b7280] hover:bg-[#f3f4f6]" onClick={onClose}>
            <XIcon className="size-5" aria-hidden />
          </button>
        </div>
        <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
          {data ? (
            <div className="space-y-4 px-6 py-5">
              <div className="space-y-2">
                <Label>{data.student_label}</Label>
                <select
                  value={studentUserId}
                  onChange={(e) => setStudentUserId(e.target.value)}
                  className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px]"
                >
                  <option value="">Select student</option>
                  {data.student_options.map((s) => (
                    <option key={s.student_user_id} value={s.student_user_id}>{s.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label>{data.title_label}</Label>
                <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder={data.title_placeholder} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-2">
                  <Label>{data.amount_label}</Label>
                  <Input type="number" min={0} value={amount} onChange={(e) => setAmount(e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label>{data.percent_label}</Label>
                  <Input type="number" min={0} max={100} value={percent} onChange={(e) => setPercent(e.target.value)} />
                </div>
              </div>
              {formError ? <p className="text-[13px] text-red-600">{formError}</p> : null}
              <div className="flex justify-end gap-2 border-t border-[#f1f5f9] pt-4">
                <CollegeAdminSecondaryButton type="button" onClick={onClose}>Cancel</CollegeAdminSecondaryButton>
                <CollegeAdminPrimaryButton type="button" disabled={create.isPending} onClick={() => void handleSubmit()}>
                  {data.submit_label}
                </CollegeAdminPrimaryButton>
              </div>
            </div>
          ) : null}
        </QueryState>
      </div>
    </div>,
    document.body,
  );
}