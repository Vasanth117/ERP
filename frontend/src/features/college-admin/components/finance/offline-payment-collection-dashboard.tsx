"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

import { CollegeAdminPlusActionLabel } from "@/features/college-admin/components/ui/college-admin-plus-action";
import {
  CollegeAdminKpiGrid,
  CollegeAdminUserDashboardKpiCard,
} from "@/features/college-admin/components/ui/college-admin-kpi-card";
import { CollegeAdminPrimaryButton } from "@/features/college-admin/components/ui/college-admin-page-buttons";
import { FinancePaymentPagination, FinancePaymentStatusPill } from "@/features/college-admin/components/finance/finance-payment-ui";
import { FinancePaymentsSubNav } from "@/features/college-admin/components/finance/finance-payments-sub-nav";
import { OfflinePaymentRecordModal } from "@/features/college-admin/components/finance/offline-payment-record-modal";
import {
  CollegeAdminPanelEmptyState,
  CollegeAdminTablePanel,
} from "@/features/college-admin/components/ui/dashboard-panel-ui";
import { QueryState } from "@/features/college-admin/components/ui/query-state";
import { useOfflinePaymentCollectionPage } from "@/features/college-admin/hooks/use-offline-payment-collection";
import { cn } from "@/lib/utils";

function RecordPaymentButton({
  label,
  onClick,
  className,
}: {
  label: string;
  onClick: () => void;
  className?: string;
}) {
  return (
    <CollegeAdminPrimaryButton type="button" onClick={onClick} className={className}>
      <CollegeAdminPlusActionLabel iconClassName="size-3.5" label={label} />
    </CollegeAdminPrimaryButton>
  );
}

export function OfflinePaymentCollectionDashboard() {
  const [page, setPage] = useState(1);
  const [recordOpen, setRecordOpen] = useState(false);
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const { data, isLoading, isError, error, refetch } = useOfflinePaymentCollectionPage({ page });

  const showHeaderRecord = !data || data.payment_rows.length > 0;
  const recordLabel = data?.record_payment_label ?? "Record payment";

  const openRecord = useCallback(() => setRecordOpen(true), []);

  useEffect(() => {
    if (searchParams.get("record") !== "1" || recordOpen) return;
    openRecord();
    const params = new URLSearchParams(searchParams.toString());
    params.delete("record");
    const qs = params.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [openRecord, pathname, recordOpen, router, searchParams]);

  return (
    <div className="space-y-5" data-figma-frame="finance-payments-offline">
      {data?.sub_nav?.length ? <FinancePaymentsSubNav items={data.sub_nav} /> : null}

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h2 className="text-[22px] font-bold tracking-[-0.02em] text-[#111827]">
            {data?.page_title ?? "Offline Payment Collection"}
          </h2>
          <p className="mt-1 text-[14px] text-[#6b7280]">
            {data?.page_subtitle ?? "Counter, cheque and bank collections"}
          </p>
        </div>
        {showHeaderRecord ? (
          <RecordPaymentButton label={recordLabel} onClick={openRecord} className="shrink-0" />
        ) : null}
      </div>

      <QueryState isLoading={isLoading} isError={isError} error={error} onRetry={() => void refetch()}>
        {data ? (
          <>
            <CollegeAdminKpiGrid>
              {data.kpis.map((kpi, index) => (
                <CollegeAdminUserDashboardKpiCard key={kpi.key} kpi={kpi} index={index} />
              ))}
            </CollegeAdminKpiGrid>

            <CollegeAdminTablePanel
              title={data.payments_section_title}
              footer={
                <>
                  <span>{data.showing_label}</span>
                  {data.pagination.total_pages > 0 ? (
                    <FinancePaymentPagination pagination={data.pagination} page={page} setPage={setPage} />
                  ) : null}
                </>
              }
            >
              {data.payment_rows.length ? (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[48rem] text-left text-[13px]">
                    <thead>
                      <tr className="border-b border-[#f1f5f9] text-[11px] font-semibold uppercase tracking-wide text-[#94a3b8]">
                        {data.table_headers.map((header, index) => (
                          <th
                            key={header}
                            className={cn(
                              "pb-3 pt-4 font-medium",
                              index === 0 ? "px-5" : "pr-3",
                              index === data.table_headers.length - 1 ? "pr-5 text-right" : "",
                            )}
                          >
                            {header}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#f1f5f9]">
                      {data.payment_rows.map((row) => (
                        <tr key={row.transaction_id} className="transition-colors hover:bg-[#f8fafc]">
                          <td className="px-5 py-3.5 font-mono text-[12px] font-medium text-[#111827]">
                            <Link href={row.detail_href} className="hover:text-[#245dd8]">
                              {row.reference}
                            </Link>
                          </td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.student_name}</td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.method_label}</td>
                          <td className="py-3.5 pr-3 tabular-nums font-medium text-[#111827]">{row.amount_label}</td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.counter_label}</td>
                          <td className="py-3.5 pr-5 text-right">
                            <FinancePaymentStatusPill label={row.status_label} tone={row.status_tone} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <CollegeAdminPanelEmptyState
                  title="No offline payments recorded"
                  description="Record a counter, cheque, or bank payment against an open student fee demand."
                  action={<RecordPaymentButton label={recordLabel} onClick={openRecord} />}
                />
              )}
            </CollegeAdminTablePanel>
          </>
        ) : null}
      </QueryState>

      <OfflinePaymentRecordModal open={recordOpen} onClose={() => setRecordOpen(false)} />
    </div>
  );
}