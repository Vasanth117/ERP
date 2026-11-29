import { apiRequest } from "@/lib/api/client";
import { apiBaseUrl } from "@/lib/env";
import { applyAuthHeaders } from "@/lib/api/auth-headers";

import type { OfflinePaymentCollectionPage, OfflinePaymentCollectionPageQuery } from "@/features/college-admin/types/offline-payment-collection";
import type {
  OfflineCollectionCreatePayload,
  OfflinePaymentRecordPage,
} from "@/features/college-admin/types/offline-payment-record";
import type { OnlinePaymentMonitoringPage, OnlinePaymentMonitoringPageQuery } from "@/features/college-admin/types/online-payment-monitoring";
import type { PaymentTransactionsPage, PaymentTransactionsPageQuery } from "@/features/college-admin/types/payment-transactions-page";

function toSearch(params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export function fetchOnlinePaymentMonitoringPage(params?: OnlinePaymentMonitoringPageQuery) {
  return apiRequest<OnlinePaymentMonitoringPage>(
    `/college-admin/finance-administration/payments/online/page${toSearch(params ?? {})}`,
  );
}

export function verifyPendingOnlinePayments() {
  return apiRequest<{ attempted: number; verified: number }>(
    "/college-admin/finance-administration/payments/online/verify-pending",
    { method: "POST" },
  );
}

export function fetchOfflinePaymentCollectionPage(params?: OfflinePaymentCollectionPageQuery) {
  return apiRequest<OfflinePaymentCollectionPage>(
    `/college-admin/finance-administration/payments/offline/page${toSearch(params ?? {})}`,
  );
}

export function fetchPaymentTransactionsPage(params?: PaymentTransactionsPageQuery) {
  return apiRequest<PaymentTransactionsPage>(
    `/college-admin/finance-administration/payments/transactions/page${toSearch(params ?? {})}`,
  );
}

export function fetchOfflinePaymentRecordPage() {
  return apiRequest<OfflinePaymentRecordPage>(
    "/college-admin/finance-administration/payments/offline/record/page",
  );
}

export function recordOfflineCollection(payload: OfflineCollectionCreatePayload) {
  return apiRequest<Record<string, unknown>>("/college-admin/finance-administration/collections/offline", {
    method: "POST",
    body: payload,
  });
}

export type PaymentTransactionsExportQuery = Omit<PaymentTransactionsPageQuery, "page">;

export async function downloadPaymentTransactionsExport(params?: PaymentTransactionsExportQuery) {
  const path = `/college-admin/finance-administration/payments/transactions/export${toSearch(params ?? {})}`;
  const headers = new Headers();
  applyAuthHeaders(headers);
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    method: "GET",
    headers,
    credentials: "include",
  });
  if (!response.ok) {
    throw new Error(`Export failed (${response.status})`);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "payment-transactions.csv";
  a.click();
  URL.revokeObjectURL(url);
}