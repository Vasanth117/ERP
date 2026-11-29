"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  bulkGenerateReceipts,
  fetchDuesRemindersConfirmPage,
  fetchReceiptBulkGeneratePage,
  sendOutstandingDuesReminders,
} from "@/features/college-admin/api/finance-receipts-dues";
import { collegeAdminQueryKeys } from "@/features/college-admin/query-keys";

export function useReceiptBulkGeneratePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.receiptBulkGeneratePage(),
    queryFn: fetchReceiptBulkGeneratePage,
    enabled,
  });
}

export function useBulkGenerateReceipts() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: bulkGenerateReceipts,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.receiptManagementPage() });
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.receiptBulkGeneratePage() });
    },
  });
}

export function useDuesRemindersConfirmPage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.duesRemindersConfirmPage(),
    queryFn: fetchDuesRemindersConfirmPage,
    enabled,
  });
}

export function useSendOutstandingDuesReminders() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: sendOutstandingDuesReminders,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.outstandingDuesManagementPage() });
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.duesRemindersConfirmPage() });
    },
  });
}