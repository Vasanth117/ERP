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
import { FinanceReceiptsSubNav } from "@/features/college-admin/components/finance/finance-receipts-sub-nav";
import { ReceiptBulkGenerateModal } from "@/features/college-admin/components/finance/receipt-bulk-generate-modal";
import {
  CollegeAdminPanelEmptyState,
  CollegeAdminTablePanel,
} from "@/features/college-admin/components/ui/dashboard-panel-ui";
import { QueryState } from "@/features/college-admin/components/ui/query-state";
import { useReceiptManagementPage } from "@/features/college-admin/hooks/use-receipt-management";
import { cn } from "@/lib/utils";

function BulkGenerateButton({ label, onClick, className }: { label: string; onClick: () => void; className?: string }) {
  return (
    <CollegeAdminPrimaryButton type="button" onClick={onClick} className={className}>
      <CollegeAdminPlusActionLabel iconClassName="size-3.5" label={label} />
    </CollegeAdminPrimaryButton>
  );
}

export function ReceiptManagementDashboard() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const highlightReceiptId = searchParams.get("receipt");
  const [page, setPage] = useState(1);
  const [bulkOpen, setBulkOpen] = useState(false);
  const { data, isLoading, isError, error, refetch } = useReceiptManagementPage({ page });

  const bulkLabel = data?.bulk_generate_label ?? "Bulk generate";
  const showHeaderBulk = !data || data.receipt_rows.length > 0;

  const openBulk = useCallback(() => setBulkOpen(true), []);

  useEffect(() => {
    if (searchParams.get("bulk") !== "1" || bulkOpen) return;
    openBulk();
    const params = new URLSearchParams(searchParams.toString());
    params.delete("bulk");
    const qs = params.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [bulkOpen, openBulk, pathname, router, searchParams]);

  useEffect(() => {
    if (!highlightReceiptId || !data?.receipt_rows.length) return;
    const row = document.getElementById(`receipt-row-${highlightReceiptId}`);
    row?.scrollIntoView({ block: "center", behavior: "smooth" });
  }, [data?.receipt_rows.length, highlightReceiptId]);

  return (
    <div className="space-y-5" data-figma-frame="finance-receipts">
      {data?.sub_nav?.length ? <FinanceReceiptsSubNav items={data.sub_nav} /> : null}

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h2 className="text-[22px] font-bold tracking-[-0.02em] text-[#111827]">
            {data?.page_title ?? "Receipt Management"}
          </h2>
          <p className="mt-1 text-[14px] text-[#6b7280]">
            {data?.page_subtitle ?? "Official receipts and reissues"}
          </p>
        </div>
        {showHeaderBulk ? <BulkGenerateButton label={bulkLabel} onClick={openBulk} className="shrink-0" /> : null}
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
              title={data.receipts_section_title}
              footer={
                <>
                  <span>{data.showing_label}</span>
                  {data.pagination.total_pages > 0 ? (
                    <FinancePaymentPagination pagination={data.pagination} page={page} setPage={setPage} />
                  ) : null}
                </>
              }
            >
              {data.receipt_rows.length ? (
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
                      {data.receipt_rows.map((row) => (
                        <tr
                          key={row.receipt_id}
                          id={`receipt-row-${row.receipt_id}`}
                          className={cn(
                            "transition-colors hover:bg-[#f8fafc]",
                            highlightReceiptId === row.receipt_id && "bg-[#eff6ff] ring-1 ring-inset ring-[#93c5fd]",
                          )}
                        >
                          <td className="px-5 py-3.5 font-mono text-[12px] font-medium text-[#111827]">
                            <Link href={row.detail_href} className="hover:text-[#245dd8]">
                              {row.receipt_label}
                            </Link>
                          </td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.student_name}</td>
                          <td className="py-3.5 pr-3 text-[12px] text-[#6b7280]">{row.invoice_label}</td>
                          <td className="py-3.5 pr-3 tabular-nums font-medium text-[#111827]">{row.amount_label}</td>
                          <td className="py-3.5 pr-3 text-[#374151]">{row.date_label}</td>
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
                  title="No receipts generated yet"
                  description="Generate receipts for verified payments that do not have an official receipt yet."
                  action={<BulkGenerateButton label={bulkLabel} onClick={openBulk} />}
                />
              )}
            </CollegeAdminTablePanel>
          </>
        ) : null}
      </QueryState>

      <ReceiptBulkGenerateModal open={bulkOpen} onClose={() => setBulkOpen(false)} />
    </div>
  );
}