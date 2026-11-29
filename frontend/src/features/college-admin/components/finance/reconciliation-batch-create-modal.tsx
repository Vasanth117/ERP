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
  useCreateReconciliationBatch,
  useReconciliationBatchCreatePage,
} from "@/features/college-admin/hooks/use-finance-reconciliation-create";

type Props = { open: boolean; onClose: () => void };

export function ReconciliationBatchCreateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useReconciliationBatchCreatePage(open);
  const create = useCreateReconciliationBatch();

  const [periodId, setPeriodId] = useState("");
  const [periodLabel, setPeriodLabel] = useState("");
  const [periodStart, setPeriodStart] = useState("");
  const [periodEnd, setPeriodEnd] = useState("");
  const [sourceType, setSourceType] = useState("bank");
  const [formError, setFormError] = useState<string | null>(null);

  const newPeriodValue = data?.new_period_option_value ?? "__new__";
  const isNewPeriod = !periodId || periodId === newPeriodValue;

  useEffect(() => {
    if (!open || !data) return;
    setPeriodId(data.default_period_id);
    setPeriodLabel(data.default_period_label);
    setPeriodStart(data.default_period_start.slice(0, 10));
    setPeriodEnd(data.default_period_end.slice(0, 10));
    setSourceType(data.default_source_type);
    setFormError(null);
  }, [data, open]);

  const handleSubmit = async () => {
    setFormError(null);
    if (isNewPeriod) {
      if (!periodLabel.trim()) {
        setFormError("Enter a period name.");
        return;
      }
      if (!periodStart || !periodEnd) {
        setFormError("Select period start and end dates.");
        return;
      }
    }
    try {
      await create.mutateAsync({
        period_id: isNewPeriod ? newPeriodValue : periodId,
        period_label: isNewPeriod ? periodLabel.trim() : undefined,
        period_start: isNewPeriod ? periodStart : undefined,
        period_end: isNewPeriod ? periodEnd : undefined,
        source_type: sourceType,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create batch.");
    }
  };

  if (!open) return null;

  const selectClass =
    "h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]";

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div className="relative z-10 flex max-h-[90vh] w-full max-w-lg flex-col rounded-xl border border-[#e5e7eb] bg-white shadow-xl">
        <div className="flex shrink-0 items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New reconciliation batch"}</h2>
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
                <Label className="text-[13px] text-[#374151]">{data.period_select_label}</Label>
                <select className={selectClass} value={periodId} onChange={(e) => setPeriodId(e.target.value)}>
                  {data.period_options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              {isNewPeriod ? (
                <>
                  <div>
                    <Label className="text-[13px] text-[#374151]">{data.period_name_label}</Label>
                    <Input
                      value={periodLabel}
                      onChange={(e) => setPeriodLabel(e.target.value)}
                      placeholder={data.period_name_placeholder}
                      className="mt-1"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <Label className="text-[13px] text-[#374151]">{data.period_start_label}</Label>
                      <Input
                        type="date"
                        value={periodStart}
                        onChange={(e) => setPeriodStart(e.target.value)}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <Label className="text-[13px] text-[#374151]">{data.period_end_label}</Label>
                      <Input
                        type="date"
                        value={periodEnd}
                        onChange={(e) => setPeriodEnd(e.target.value)}
                        className="mt-1"
                      />
                    </div>
                  </div>
                </>
              ) : null}

              <div>
                <Label className="text-[13px] text-[#374151]">{data.source_type_label}</Label>
                <select className={selectClass} value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
                  {data.source_type_options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              {formError ? <p className="text-[13px] text-rose-600">{formError}</p> : null}
            </div>
          ) : null}
        </QueryState>

        <div className="flex shrink-0 justify-end gap-2 border-t border-[#f1f5f9] px-6 py-4">
          <CollegeAdminSecondaryButton type="button" onClick={onClose}>
            Cancel
          </CollegeAdminSecondaryButton>
          <CollegeAdminPrimaryButton type="button" disabled={create.isPending} onClick={() => void handleSubmit()}>
            {create.isPending ? "Creating…" : data?.submit_label ?? "Create batch"}
          </CollegeAdminPrimaryButton>
        </div>
      </div>
    </div>,
    document.body,
  );
}