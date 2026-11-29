"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { XIcon } from "@/components/icons/erp/generated/x";
import {
  CollegeAdminPrimaryButton,
  CollegeAdminSecondaryButton,
} from "@/features/college-admin/components/ui/college-admin-action-button";
import { QueryState } from "@/features/college-admin/components/ui/query-state";
import {
  useBulkGenerateReceipts,
  useReceiptBulkGeneratePage,
} from "@/features/college-admin/hooks/use-finance-receipts-actions";

type Props = {
  open: boolean;
  onClose: () => void;
};

export function ReceiptBulkGenerateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useReceiptBulkGeneratePage(open);
  const generate = useBulkGenerateReceipts();
  const [summary, setSummary] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setSummary(null);
      setFormError(null);
    }
  }, [open]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!data?.eligible_count) {
      setFormError(data?.empty_message ?? "Nothing to generate.");
      return;
    }
    try {
      const result = await generate.mutateAsync();
      setSummary(
        `Issued ${result.issued} of ${result.attempted} receipts` +
          (result.skipped ? ` (${result.skipped} skipped)` : "") +
          (result.failed.length ? `; ${result.failed.length} failed` : "") +
          ".",
      );
      if (result.issued > 0) {
        window.setTimeout(onClose, 1200);
      }
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Bulk generate failed.");
    }
  };

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div
        className="relative z-10 w-full max-w-md rounded-xl border border-[#e5e7eb] bg-white shadow-xl"
        role="dialog"
        aria-modal="true"
      >
        <div className="flex items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "Bulk generate receipts"}</h2>
            <p className="mt-0.5 text-[13px] text-[#6b7280]">
              {data?.modal_subtitle ?? "Issue receipts for verified payments missing a receipt"}
            </p>
          </div>
          <button type="button" className="rounded-md p-1 text-[#6b7280] hover:bg-[#f3f4f6]" onClick={onClose}>
            <XIcon className="size-5" aria-hidden />
          </button>
        </div>
        <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
          {data ? (
            <div className="space-y-4 px-6 py-5">
              <dl className="grid grid-cols-2 gap-3 rounded-lg border border-[#f1f5f9] bg-[#f8fafc] p-4 text-[13px]">
                <div>
                  <dt className="text-[#6b7280]">Payments ready</dt>
                  <dd className="text-lg font-semibold tabular-nums text-[#111827]">{data.eligible_count}</dd>
                </div>
                <div>
                  <dt className="text-[#6b7280]">Total amount</dt>
                  <dd className="text-lg font-semibold text-[#111827]">{data.eligible_amount_label}</dd>
                </div>
              </dl>
              {data.eligible_count === 0 ? (
                <p className="text-[13px] text-[#6b7280]">{data.empty_message}</p>
              ) : null}
              {summary ? <p className="text-[13px] text-[#047857]">{summary}</p> : null}
              {formError ? <p className="text-[13px] text-red-600">{formError}</p> : null}
              <div className="flex justify-end gap-2 border-t border-[#f1f5f9] pt-4">
                <CollegeAdminSecondaryButton type="button" onClick={onClose}>
                  Close
                </CollegeAdminSecondaryButton>
                <CollegeAdminPrimaryButton
                  type="button"
                  disabled={generate.isPending || data.eligible_count === 0}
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