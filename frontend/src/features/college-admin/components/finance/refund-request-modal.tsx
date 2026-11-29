"use client";

import { useEffect, useMemo, useState } from "react";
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
  useCreateRefundRequest,
  useRefundCreatePage,
} from "@/features/college-admin/hooks/use-finance-aid-create";

type Props = { open: boolean; onClose: () => void };

export function RefundRequestModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useRefundCreatePage(open);
  const create = useCreateRefundRequest();
  const [studentUserId, setStudentUserId] = useState("");
  const [transactionId, setTransactionId] = useState("");
  const [amount, setAmount] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setStudentUserId("");
      setTransactionId("");
      setAmount("");
      setFormError(null);
    }
  }, [open]);

  const txOptions = useMemo(() => {
    if (!data) return [];
    if (!studentUserId) return data.transaction_options;
    return data.transaction_options.filter((t) => t.student_user_id === studentUserId);
  }, [data, studentUserId]);

  const selectedTx = useMemo(
    () => txOptions.find((t) => t.transaction_id === transactionId),
    [transactionId, txOptions],
  );

  useEffect(() => {
    if (selectedTx) setAmount(String(selectedTx.amount));
  }, [selectedTx]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!studentUserId || !transactionId) {
      setFormError("Select a student and transaction.");
      return;
    }
    const amt = Number(amount);
    if (!Number.isFinite(amt) || amt <= 0) {
      setFormError("Enter a valid refund amount.");
      return;
    }
    try {
      await create.mutateAsync({
        student_user_id: studentUserId,
        transaction_id: transactionId,
        amount: amt,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not submit refund.");
    }
  };

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div className="relative z-10 w-full max-w-md rounded-xl border border-[#e5e7eb] bg-white shadow-xl">
        <div className="flex items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New refund request"}</h2>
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
                  onChange={(e) => {
                    setStudentUserId(e.target.value);
                    setTransactionId("");
                    setAmount("");
                  }}
                  className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px]"
                >
                  <option value="">Select student</option>
                  {data.student_options.map((s) => (
                    <option key={s.student_user_id} value={s.student_user_id}>{s.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label>{data.transaction_label}</Label>
                <select
                  value={transactionId}
                  disabled={!studentUserId}
                  onChange={(e) => setTransactionId(e.target.value)}
                  className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] disabled:opacity-50"
                >
                  <option value="">Select transaction</option>
                  {txOptions.map((t) => (
                    <option key={t.transaction_id} value={t.transaction_id}>{t.label}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label>{data.amount_label}</Label>
                <Input type="number" min={0} step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} />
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