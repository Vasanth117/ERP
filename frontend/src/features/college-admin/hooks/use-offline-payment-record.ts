"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  fetchOfflinePaymentRecordPage,
  recordOfflineCollection,
} from "@/features/college-admin/api/finance-payments";
import { collegeAdminQueryKeys } from "@/features/college-admin/query-keys";

export function useOfflinePaymentRecordPage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.offlinePaymentRecordPage(),
    queryFn: fetchOfflinePaymentRecordPage,
    enabled,
  });
}

export function useRecordOfflineCollection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: recordOfflineCollection,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.offlinePaymentCollectionPage() });
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.paymentTransactionsPage() });
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.receiptManagementPage() });
    },
  });
}