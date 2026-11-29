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
  useCreateFinancialReport,
  useFinancialReportCreatePage,
} from "@/features/college-admin/hooks/use-finance-reconciliation-create";
import { cn } from "@/lib/utils";

type Props = { open: boolean; onClose: () => void };

export function FinancialReportCreateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useFinancialReportCreatePage(open);
  const create = useCreateFinancialReport();

  const [name, setName] = useState("");
  const [templateKey, setTemplateKey] = useState("fee_collection");
  const [periodLabel, setPeriodLabel] = useState("");
  const [formats, setFormats] = useState<string[]>(["PDF"]);
  const [scheduleKey, setScheduleKey] = useState("manual");
  const [shared, setShared] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !data) return;
    setName("");
    setTemplateKey(data.default_template_key);
    setPeriodLabel(data.default_period_label);
    setFormats(["PDF"]);
    setScheduleKey(data.default_schedule_key);
    setShared(false);
    setFormError(null);
  }, [data, open]);

  useEffect(() => {
    if (!data || !open) return;
    if (templateKey === "daily_collection") {
      setPeriodLabel(data.default_period_label);
    }
  }, [data, open, templateKey]);

  const toggleFormat = (value: string) => {
    setFormats((prev) => {
      const next = prev.includes(value) ? prev.filter((v) => v !== value) : [...prev, value];
      return next.length ? next : [value];
    });
  };

  const handleSubmit = async () => {
    setFormError(null);
    if (!name.trim()) {
      setFormError("Enter a report name.");
      return;
    }
    try {
      await create.mutateAsync({
        name: name.trim(),
        template_key: templateKey,
        period_label: periodLabel.trim() || undefined,
        formats,
        schedule_key: scheduleKey,
        shared,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create report.");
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
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "Create financial report"}</h2>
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
                <Label className="text-[13px] text-[#374151]">{data.name_label}</Label>
                <Input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={data.name_placeholder}
                  className="mt-1"
                />
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.template_label}</Label>
                <select className={selectClass} value={templateKey} onChange={(e) => setTemplateKey(e.target.value)}>
                  {data.template_options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.period_label}</Label>
                <Input
                  value={periodLabel}
                  onChange={(e) => setPeriodLabel(e.target.value)}
                  placeholder={data.period_placeholder}
                  className="mt-1"
                />
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.format_label}</Label>
                <div className="mt-2 flex flex-wrap gap-2">
                  {data.format_options.map((opt) => {
                    const active = formats.includes(opt.value);
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => toggleFormat(opt.value)}
                        className={cn(
                          "rounded-full border px-3 py-1 text-[12px] font-medium transition-colors",
                          active
                            ? "border-[#245dd8] bg-[#eff6ff] text-[#1d4ed8]"
                            : "border-[#e5e7eb] bg-white text-[#374151] hover:bg-[#f9fafb]",
                        )}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.schedule_label}</Label>
                <select className={selectClass} value={scheduleKey} onChange={(e) => setScheduleKey(e.target.value)}>
                  {data.schedule_options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <label className="flex cursor-pointer items-center gap-2 text-[13px] text-[#374151]">
                <input
                  type="checkbox"
                  checked={shared}
                  onChange={(e) => setShared(e.target.checked)}
                  className="size-4 rounded border-[#dce3ec]"
                />
                {data.shared_label}
              </label>
              {formError ? <p className="text-[13px] text-rose-600">{formError}</p> : null}
            </div>
          ) : null}
        </QueryState>

        <div className="flex shrink-0 justify-end gap-2 border-t border-[#f1f5f9] px-6 py-4">
          <CollegeAdminSecondaryButton type="button" onClick={onClose}>
            Cancel
          </CollegeAdminSecondaryButton>
          <CollegeAdminPrimaryButton type="button" disabled={create.isPending} onClick={() => void handleSubmit()}>
            {create.isPending ? "Creating…" : data?.submit_label ?? "Create report"}
          </CollegeAdminPrimaryButton>
        </div>
      </div>
    </div>,
    document.body,
  );
}