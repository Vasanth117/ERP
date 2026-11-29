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
  useCreateScholarshipProgram,
  useScholarshipProgramCreatePage,
} from "@/features/college-admin/hooks/use-finance-aid-create";
import { cn } from "@/lib/utils";

type Props = { open: boolean; onClose: () => void };

export function ScholarshipProgramCreateModal({ open, onClose }: Props) {
  const { data, isLoading, isError, error, refetch } = useScholarshipProgramCreatePage(open);
  const create = useCreateScholarshipProgram();

  const [title, setTitle] = useState("");
  const [code, setCode] = useState("");
  const [description, setDescription] = useState("");
  const [academicYear, setAcademicYear] = useState("");
  const [programmeCode, setProgrammeCode] = useState("");
  const [scholarshipType, setScholarshipType] = useState("merit");
  const [fundingSource, setFundingSource] = useState("institutional");
  const [categories, setCategories] = useState<string[]>([]);
  const [maxAward, setMaxAward] = useState("");
  const [maxAwards, setMaxAwards] = useState("");
  const [appStart, setAppStart] = useState("");
  const [appDeadline, setAppDeadline] = useState("");
  const [programStatus, setProgramStatus] = useState("draft");
  const [applicationsOpen, setApplicationsOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setTitle("");
    setCode("");
    setDescription("");
    setProgrammeCode("");
    setCategories([]);
    setMaxAward("");
    setMaxAwards("");
    setAppStart("");
    setAppDeadline("");
    setFormError(null);
    if (data) {
      setAcademicYear(data.default_academic_year);
      setScholarshipType(data.default_scholarship_type);
      setFundingSource(data.default_funding_source);
      setProgramStatus(data.default_status);
      setApplicationsOpen(data.default_status === "open");
    }
  }, [data, open]);

  const applicableProgrammes = useMemo(
    () => (programmeCode ? [programmeCode] : []),
    [programmeCode],
  );

  const toggleCategory = (value: string) => {
    setCategories((prev) => (prev.includes(value) ? prev.filter((v) => v !== value) : [...prev, value]));
  };

  const handleSubmit = async () => {
    setFormError(null);
    if (!title.trim()) {
      setFormError("Enter a programme name.");
      return;
    }
    const maxAwardNum = maxAward ? Number(maxAward) : undefined;
    if (maxAward && (!Number.isFinite(maxAwardNum) || (maxAwardNum ?? 0) < 0)) {
      setFormError("Enter a valid max award amount.");
      return;
    }
    try {
      await create.mutateAsync({
        title: title.trim(),
        scholarship_code: code.trim() || undefined,
        description: description.trim() || undefined,
        academic_year_label: academicYear || undefined,
        applicable_programmes: applicableProgrammes,
        eligible_student_categories: categories,
        scholarship_type: scholarshipType,
        funding_source: fundingSource,
        max_award_amount: maxAwardNum,
        max_awards: maxAwards ? Number(maxAwards) || undefined : undefined,
        application_start: appStart || undefined,
        application_deadline: appDeadline || undefined,
        program_status: programStatus,
        applications_open: applicationsOpen || programStatus === "open",
      });
      onClose();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create programme.");
    }
  };

  if (!open) return null;

  const selectClass =
    "h-10 w-full rounded-md border border-[#dce3ec] bg-white px-3 text-[13px] text-[#374151]";

  return createPortal(
    <div className="fixed inset-0 z-[120] flex items-center justify-center p-4">
      <button type="button" className="absolute inset-0 bg-black/40" aria-label="Close" onClick={onClose} />
      <div className="relative z-10 flex max-h-[90vh] w-full max-w-2xl flex-col rounded-xl border border-[#e5e7eb] bg-white shadow-xl">
        <div className="flex shrink-0 items-start justify-between border-b border-[#f1f5f9] px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-[#111827]">{data?.modal_title ?? "New scholarship programme"}</h2>
            <p className="mt-0.5 text-[13px] text-[#6b7280]">{data?.modal_subtitle}</p>
          </div>
          <button type="button" className="rounded-md p-1 text-[#6b7280] hover:bg-[#f3f4f6]" onClick={onClose}>
            <XIcon className="size-5" aria-hidden />
          </button>
        </div>
        <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
          {data ? (
            <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
              <div className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="sch-title">{data.title_label}</Label>
                    <Input id="sch-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder={data.title_placeholder} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="sch-code">{data.code_label}</Label>
                    <Input id="sch-code" value={code} onChange={(e) => setCode(e.target.value)} placeholder={data.code_placeholder} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="sch-year">{data.academic_year_label}</Label>
                    <select id="sch-year" value={academicYear} onChange={(e) => setAcademicYear(e.target.value)} className={selectClass}>
                      {data.academic_year_options.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="sch-desc">{data.description_label}</Label>
                    <textarea
                      id="sch-desc"
                      rows={2}
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder={data.description_placeholder}
                      className={cn(selectClass, "min-h-[4rem] py-2")}
                    />
                  </div>
                </div>
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="space-y-2">
                    <Label>{data.scholarship_type_label}</Label>
                    <select value={scholarshipType} onChange={(e) => setScholarshipType(e.target.value)} className={selectClass}>
                      {data.scholarship_type_options.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label>{data.funding_source_label}</Label>
                    <select value={fundingSource} onChange={(e) => setFundingSource(e.target.value)} className={selectClass}>
                      {data.funding_source_options.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label>{data.programme_filter_label}</Label>
                    <select value={programmeCode} onChange={(e) => setProgrammeCode(e.target.value)} className={selectClass}>
                      {data.programme_options.map((o) => (
                        <option key={`${o.value}-${o.label}`} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <fieldset className="space-y-2">
                  <legend className="text-[13px] font-medium text-[#374151]">{data.student_category_label}</legend>
                  <div className="flex flex-wrap gap-2">
                    {data.student_category_options.map((o) => (
                      <label key={o.value} className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-[#e5e7eb] px-2.5 py-1.5 text-[12px]">
                        <input
                          type="checkbox"
                          checked={categories.includes(o.value)}
                          onChange={() => toggleCategory(o.value)}
                        />
                        {o.label}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="sch-max">{data.max_award_label}</Label>
                    <Input id="sch-max" type="number" min={0} value={maxAward} onChange={(e) => setMaxAward(e.target.value)} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="sch-maxn">{data.max_awards_label}</Label>
                    <Input id="sch-maxn" type="number" min={0} value={maxAwards} onChange={(e) => setMaxAwards(e.target.value)} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="sch-start">{data.application_start_label}</Label>
                    <Input id="sch-start" type="date" value={appStart} onChange={(e) => setAppStart(e.target.value)} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="sch-end">{data.application_deadline_label}</Label>
                    <Input id="sch-end" type="date" value={appDeadline} onChange={(e) => setAppDeadline(e.target.value)} />
                  </div>
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label>{data.status_label}</Label>
                    <select
                      value={programStatus}
                      onChange={(e) => {
                        setProgramStatus(e.target.value);
                        setApplicationsOpen(e.target.value === "open");
                      }}
                      className={selectClass}
                    >
                      {data.status_options.map((o) => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <label className="mt-7 flex items-center gap-2 text-[13px] text-[#374151]">
                    <input
                      type="checkbox"
                      checked={applicationsOpen}
                      onChange={(e) => setApplicationsOpen(e.target.checked)}
                    />
                    {data.applications_open_label}
                  </label>
                </div>
                {formError ? <p className="text-[13px] text-red-600">{formError}</p> : null}
              </div>
            </div>
          ) : null}
        </QueryState>
        {data ? (
          <div className="flex shrink-0 justify-end gap-2 border-t border-[#f1f5f9] px-6 py-4">
            <CollegeAdminSecondaryButton type="button" onClick={onClose}>Cancel</CollegeAdminSecondaryButton>
            <CollegeAdminPrimaryButton type="button" disabled={create.isPending} onClick={() => void handleSubmit()}>
              {data.submit_label}
            </CollegeAdminPrimaryButton>
          </div>
        ) : null}
      </div>
    </div>,
    document.body,
  );
}