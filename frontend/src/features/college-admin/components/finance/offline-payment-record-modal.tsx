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
  useOfflinePaymentRecordPage,
  useRecordOfflineCollection,
} from "@/features/college-admin/hooks/use-offline-payment-record";
import type { OfflinePaymentMethod } from "@/features/college-admin/types/offline-payment-record";
import { cn } from "@/lib/utils";

type Props = {
  open: boolean;
  onClose: () => void;
};

export function OfflinePaymentRecordModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useOfflinePaymentRecordPage(open);
  const record = useRecordOfflineCollection();

  const [studentUserId, setStudentUserId] = useState("");
  const [demandId, setDemandId] = useState("");
  const [amount, setAmount] = useState("");
  const [reference, setReference] = useState("");
  const [paymentMethod, setPaymentMethod] = useState<OfflinePaymentMethod>("cash");
  const [counterCode, setCounterCode] = useState("counter_1");
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setStudentUserId("");
      setDemandId("");
      setAmount("");
      setReference("");
      setPaymentMethod("cash");
      setCounterCode("counter_1");
      setFormError(null);
    }
  }, [open]);

  useEffect(() => {
    if (data?.default_payment_method) {
      setPaymentMethod(data.default_payment_method);
    }
    if (data?.default_counter_code) {
      setCounterCode(data.default_counter_code);
    }
  }, [data?.default_counter_code, data?.default_payment_method]);

  const demandOptions = useMemo(() => {
    if (!data || !studentUserId) return [];
    return data.demand_options.filter((d) => d.student_user_id === studentUserId);
  }, [data, studentUserId]);

  const selectedDemand = useMemo(
    () => demandOptions.find((d) => d.demand_id === demandId),
    [demandId, demandOptions],
  );

  useEffect(() => {
    if (selectedDemand) {
      setAmount(String(selectedDemand.balance_amount));
    }
  }, [selectedDemand]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!studentUserId || !demandId) {
      setFormError("Select a student and an open fee demand.");
      return;
    }
    const amt = Number(amount);
    if (!Number.isFinite(amt) || amt <= 0) {
      setFormError("Enter a valid amount.");
      return;
    }
    const ref = reference.trim();
    if (!ref) {
      setFormError("Enter a reference or receipt number.");
      return;
    }
    try {
      await record.mutateAsync({
        student_user_id: studentUserId,
        demand_id: demandId,
        amount: amt,
        idempotency_key: crypto.randomUUID(),
        offline_reference: ref,
        payment_method: paymentMethod,
        counter_code: paymentMethod === "cash" ? counterCode : undefined,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not save payment.");
    }
  };

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div
        className="relative z-10 w-full max-w-lg rounded-xl border border-[#e5e7eb] bg-white shadow-xl"
        role="dialog"
        aria-modal="true"
        aria-labelledby="offline-payment-record-title"
      >
        <div className="flex items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 id="offline-payment-record-title" className="text-lg font-semibold text-[#111827]">
              {data?.page_title ?? "Record offline payment"}
            </h2>
            <p className="mt-0.5 text-[13px] text-[#6b7280]">
              {data?.page_subtitle ?? "Counter, cheque, or bank transfer linked to a fee demand"}
            </p>
          </div>
          <button
            type="button"
            className="rounded-md p-1 text-[#6b7280] hover:bg-[#f3f4f6]"
            onClick={onClose}
            aria-label="Close dialog"
          >
            <XIcon className="size-5" aria-hidden />
          </button>
        </div>

        <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
          {data ? (
            <div className="space-y-4 px-6 py-5">
              <div className="space-y-2">
                <Label htmlFor="offline-record-student">{data.student_label}</Label>
                <select
                  id="offline-record-student"
                  value={studentUserId}
                  onChange={(e) => {
                    setStudentUserId(e.target.value);
                    setDemandId("");
                    setAmount("");
                  }}
                  className={cn(
                    "h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]",
                  )}
                >
                  <option value="">Select student</option>
                  {data.student_options.map((s) => (
                    <option key={s.student_user_id} value={s.student_user_id}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="offline-record-demand">{data.demand_label}</Label>
                <select
                  id="offline-record-demand"
                  value={demandId}
                  disabled={!studentUserId}
                  onChange={(e) => setDemandId(e.target.value)}
                  className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151] disabled:opacity-50"
                >
                  <option value="">{studentUserId ? "Select demand" : "Choose a student first"}</option>
                  {demandOptions.map((d) => (
                    <option key={d.demand_id} value={d.demand_id}>
                      {d.label}
                    </option>
                  ))}
                </select>
                {studentUserId && !demandOptions.length ? (
                  <p className="text-[12px] text-[#9ca3af]">No open demands with balance for this student.</p>
                ) : null}
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="offline-record-method">{data.method_label}</Label>
                  <select
                    id="offline-record-method"
                    value={paymentMethod}
                    onChange={(e) => setPaymentMethod(e.target.value as OfflinePaymentMethod)}
                    className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]"
                  >
                    {data.method_options.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                {paymentMethod === "cash" ? (
                  <div className="space-y-2">
                    <Label htmlFor="offline-record-counter">{data.counter_label}</Label>
                    <select
                      id="offline-record-counter"
                      value={counterCode}
                      onChange={(e) => setCounterCode(e.target.value)}
                      className="h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]"
                    >
                      {data.counter_options.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                ) : null}
              </div>

              <div className="space-y-2">
                <Label htmlFor="offline-record-amount">{data.amount_label}</Label>
                <Input
                  id="offline-record-amount"
                  type="number"
                  min={0}
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="offline-record-ref">{data.reference_label}</Label>
                <Input
                  id="offline-record-ref"
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                  placeholder={data.reference_placeholder}
                />
              </div>

              {formError ? <p className="text-[13px] text-red-600">{formError}</p> : null}

              <div className="flex justify-end gap-2 border-t border-[#f1f5f9] pt-4">
                <CollegeAdminSecondaryButton type="button" onClick={onClose}>
                  Cancel
                </CollegeAdminSecondaryButton>
                <CollegeAdminPrimaryButton
                  type="button"
                  disabled={record.isPending}
                  onClick={() => void handleSubmit()}
                >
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