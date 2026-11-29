"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createConcessionRequest,
  createRefundRequest,
  createScholarshipProgram,
  fetchConcessionCreatePage,
  fetchRefundCreatePage,
  fetchScholarshipProgramCreatePage,
} from "@/features/college-admin/api/finance-aid";
import { collegeAdminQueryKeys } from "@/features/college-admin/query-keys";

export function useScholarshipProgramCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.scholarshipProgramCreatePage(),
    queryFn: fetchScholarshipProgramCreatePage,
    enabled,
  });
}

export function useCreateScholarshipProgram() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createScholarshipProgram,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.scholarshipManagementPage() });
    },
  });
}

export function useConcessionCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.concessionCreatePage(),
    queryFn: fetchConcessionCreatePage,
    enabled,
  });
}

export function useCreateConcessionRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createConcessionRequest,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.feeConcessionWaiverManagementPage() });
    },
  });
}

export function useRefundCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.refundCreatePage(),
    queryFn: fetchRefundCreatePage,
    enabled,
  });
}

export function useCreateRefundRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createRefundRequest,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.refundManagementPage() });
    },
  });
}