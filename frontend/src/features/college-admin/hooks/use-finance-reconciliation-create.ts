"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createFinancialReport,
  createReconciliationBatch,
  fetchFinancialReportCreatePage,
  fetchReconciliationBatchCreatePage,
} from "@/features/college-admin/api/finance-reconciliation-reports";
import { collegeAdminQueryKeys } from "@/features/college-admin/query-keys";

export function useReconciliationBatchCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.reconciliationBatchCreatePage(),
    queryFn: fetchReconciliationBatchCreatePage,
    enabled,
  });
}

export function useCreateReconciliationBatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createReconciliationBatch,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.paymentReconciliationPage() });
    },
  });
}

export function useFinancialReportCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.financialReportCreatePage(),
    queryFn: fetchFinancialReportCreatePage,
    enabled,
  });
}

export function useCreateFinancialReport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createFinancialReport,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.financialReportsPage() });
    },
  });
}