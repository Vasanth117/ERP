import { apiRequest } from "@/lib/api/client";

import type {
  ConcessionWaiverManagementPage,
  ConcessionWaiverManagementPageQuery,
} from "@/features/college-admin/types/fee-concession-waiver-management";
import type { RefundManagementPage, RefundManagementPageQuery } from "@/features/college-admin/types/refund-management-page";
import type {
  ConcessionCreatePage,
  ConcessionCreatePayload,
  RefundCreatePage,
  ScholarshipProgramCreatePage,
  ScholarshipProgramUpsertPayload,
} from "@/features/college-admin/types/finance-aid-create";
import type { ScholarshipManagementPage, ScholarshipManagementPageQuery } from "@/features/college-admin/types/scholarship-management";

function toSearch(params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export function fetchScholarshipManagementPage(params?: ScholarshipManagementPageQuery) {
  return apiRequest<ScholarshipManagementPage>(
    `/college-admin/finance-administration/aid/scholarships/page${toSearch(params ?? {})}`,
  );
}

export function fetchConcessionWaiverManagementPage(params?: ConcessionWaiverManagementPageQuery) {
  return apiRequest<ConcessionWaiverManagementPage>(
    `/college-admin/finance-administration/aid/concessions/page${toSearch(params ?? {})}`,
  );
}

export function fetchRefundManagementPage(params?: RefundManagementPageQuery) {
  return apiRequest<RefundManagementPage>(
    `/college-admin/finance-administration/aid/refunds/page${toSearch(params ?? {})}`,
  );
}

export function fetchScholarshipProgramCreatePage() {
  return apiRequest<ScholarshipProgramCreatePage>(
    "/college-admin/finance-administration/aid/scholarships/program/create/page",
  );
}

export function createScholarshipProgram(payload: ScholarshipProgramUpsertPayload) {
  return apiRequest<Record<string, unknown>>(
    "/college-admin/finance-administration/aid/scholarships/programs",
    { method: "POST", body: payload },
  );
}

export function fetchConcessionCreatePage() {
  return apiRequest<ConcessionCreatePage>("/college-admin/finance-administration/aid/concessions/create/page");
}

export function createConcessionRequest(payload: ConcessionCreatePayload) {
  return apiRequest<Record<string, unknown>>("/college-admin/finance-administration/concessions", {
    method: "POST",
    body: payload,
  });
}

export function fetchRefundCreatePage() {
  return apiRequest<RefundCreatePage>("/college-admin/finance-administration/aid/refunds/create/page");
}

export function createRefundRequest(payload: { student_user_id: string; transaction_id: string; amount: number }) {
  const search = new URLSearchParams({
    student_user_id: payload.student_user_id,
    transaction_id: payload.transaction_id,
    amount: String(payload.amount),
  });
  return apiRequest<Record<string, unknown>>(
    `/college-admin/finance-administration/refunds?${search.toString()}`,
    { method: "POST" },
  );
}