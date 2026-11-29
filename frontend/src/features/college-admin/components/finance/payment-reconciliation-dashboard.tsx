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
import { FinanceReconciliationSubNav } from "@/features/college-admin/components/finance/finance-reconciliation-sub-nav";
import { ReconciliationBatchCreateModal } from "@/features/college-admin/components/finance/reconciliation-batch-create-modal";
import { FinancePaymentPagination, FinancePaymentStatusPill } from "@/features/college-admin/components/finance/finance-payment-ui";
import {
  CollegeAdminPanelEmptyState,
  CollegeAdminTablePanel,
} from "@/features/college-admin/components/ui/dashboard-panel-ui";
import { QueryState } from "@/features/college-admin/components/ui/query-state";
import { usePaymentReconciliationPage } from "@/features/college-admin/hooks/use-payment-reconciliation";
import { cn } from "@/lib/utils";

function NewBatchButton({ label, onClick, className }: { label: string; onClick: () => void; className?: string }) {
  return (
    <CollegeAdminPrimaryButton type="button" onClick={onClick} className={className}>
      <CollegeAdminPlusActionLabel iconClassName="size-3.5" label={label} />
    </CollegeAdminPrimaryButton>
  );
}

export function PaymentReconciliationDashboard() {
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { data, isLoading, isError, error, refetch } = usePaymentReconciliationPage({ page });

  const batchLabel = data?.new_batch_label ?? "New batch";
  const showHeaderAction = !data || data.batch_rows.length > 0;
  const openCreate = useCallback(() => setCreateOpen(true), []);

  useEffect(() => {
    if (searchParams.get("batch") !== "1" || createOpen) return;
    openCreate();
    const params = new URLSearchParams(searchParams.toString());
    params.delete("batch");
    const qs = params.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [createOpen, openCreate, pathname, router, searchParams]);

  return (
    <div className="space-y-5" data-figma-frame="finance-reconciliation">
      {data?.sub_nav?.length ? <FinanceReconciliationSubNav items={data.sub_nav} /> : null}

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h2 className="text-[22px] font-bold tracking-[-0.02em] text-[#111827]">
            {data?.page_title ?? "Payment Reconciliation"}
          </h2>
          <p className="mt-1 text-[14px] text-[#6b7280]">
            {data?.page_subtitle ?? "Match ERP payments with bank and gateway files"}
          </p>
        </div>
        {showHeaderAction ? <NewBatchButton label={batchLabel} onClick={openCreate} className="shrink-0" /> : null}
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
              title={data.batches_section_title}
              footer={
                <>
                  <span>{data.showing_label}</span>
                  {data.pagination.total_pages > 0 ? (
                    <FinancePaymentPagination pagination={data.pagination} page={page} setPage={setPage} />
                  ) : null}
                </>
              }
            >
              {data.batch_rows.length ? (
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
                              header === "Matched" || header === "Unmatched" ? "text-right" : "",
                            )}
                          >
                            {header}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#f1f5f9]">
                      {data.batch_rows.map((row) => (
                        <tr key={row.batch_label} className="transition-colors hover:bg-[#f8fafc]">
                          <td className="px-5 py-3.5 font-mono text-[12px] font-medium text-[#111827]">
                            <Link href={row.detail_href} className="hover:text-[#245dd8]">
                              {row.batch_label}
                            </Link>
                          </td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.source_label}</td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.period_label}</td>
                          <td className="py-3.5 pr-3 text-right tabular-nums text-[#374151]">{row.matched_label}</td>
                          <td className="py-3.5 pr-3 text-right tabular-nums text-[#374151]">{row.unmatched_label}</td>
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
                  title="No reconciliation batches yet"
                  description="Start a batch for a period, import a bank or gateway file, then match payments."
                  action={<NewBatchButton label={batchLabel} onClick={openCreate} />}
                />
              )}
            </CollegeAdminTablePanel>
          </>
        ) : null}
      </QueryState>

      <ReconciliationBatchCreateModal open={createOpen} onClose={() => setCreateOpen(false)} />
    </div>
  );
}