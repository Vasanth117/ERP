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
import { useCreateHrVacancy, useHrVacancyCreatePage } from "@/features/college-admin/hooks/use-hr-recruitment-create";

type Props = { open: boolean; onClose: () => void };

export function HrVacancyCreateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useHrVacancyCreatePage(open);
  const create = useCreateHrVacancy();

  const [jobTitle, setJobTitle] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [openings, setOpenings] = useState("1");
  const [employmentType, setEmploymentType] = useState("full_time");
  const [description, setDescription] = useState("");
  const [closesOn, setClosesOn] = useState("");
  const [publishNow, setPublishNow] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !data) return;
    setJobTitle("");
    setDescription("");
    setClosesOn("");
    setOpenings(String(data.default_openings));
    setEmploymentType(data.default_employment_type);
    setPublishNow(data.default_publish_now);
    setDepartmentId(data.department_options[0]?.value ?? "");
    setFormError(null);
  }, [data, open]);

  const handleSubmit = async () => {
    setFormError(null);
    if (!jobTitle.trim()) {
      setFormError("Enter a position title.");
      return;
    }
    if (!departmentId) {
      setFormError("Select a department.");
      return;
    }
    const vacancies = Number(openings);
    if (!Number.isFinite(vacancies) || vacancies < 1) {
      setFormError("Enter a valid number of openings.");
      return;
    }
    try {
      await create.mutateAsync({
        job_title: jobTitle.trim(),
        department_id: departmentId,
        vacancies,
        employment_type: employmentType,
        job_description: description.trim() || undefined,
        application_deadline: closesOn || undefined,
        publish_now: publishNow,
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create vacancy.");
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
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New vacancy"}</h2>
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
                <Label className="text-[13px] text-[#374151]">{data.job_title_label}</Label>
                <Input
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                  placeholder={data.job_title_placeholder}
                  className="mt-1"
                />
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.department_label}</Label>
                <select className={selectClass} value={departmentId} onChange={(e) => setDepartmentId(e.target.value)}>
                  {data.department_options.map((opt) => (
                    <option key={opt.value || "empty"} value={opt.value} disabled={!opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-[13px] text-[#374151]">{data.openings_label}</Label>
                  <Input
                    type="number"
                    min={1}
                    value={openings}
                    onChange={(e) => setOpenings(e.target.value)}
                    className="mt-1"
                  />
                </div>
                <div>
                  <Label className="text-[13px] text-[#374151]">{data.employment_type_label}</Label>
                  <select
                    className={selectClass}
                    value={employmentType}
                    onChange={(e) => setEmploymentType(e.target.value)}
                  >
                    {data.employment_type_options.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.description_label}</Label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder={data.description_placeholder}
                  className="mt-1 min-h-[88px] w-full rounded-md border border-[#dce3ec] px-3 py-2 text-[13px] text-[#374151]"
                />
              </div>
              <div>
                <Label className="text-[13px] text-[#374151]">{data.closes_label}</Label>
                <Input type="date" value={closesOn} onChange={(e) => setClosesOn(e.target.value)} className="mt-1" />
              </div>
              <label className="flex cursor-pointer items-center gap-2 text-[13px] text-[#374151]">
                <input
                  type="checkbox"
                  checked={publishNow}
                  onChange={(e) => setPublishNow(e.target.checked)}
                  className="size-4 rounded border-[#dce3ec]"
                />
                {data.publish_label}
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
            {create.isPending ? "Creating…" : data?.submit_label ?? "Create vacancy"}
          </CollegeAdminPrimaryButton>
        </div>
      </div>
    </div>,
    document.body,
  );
}