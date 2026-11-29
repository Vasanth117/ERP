"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createHrVacancy,
  fetchHrOnboardingCreatePage,
  fetchHrVacancyCreatePage,
  startHrOnboarding,
} from "@/features/college-admin/api/hr-recruitment";
import { collegeAdminQueryKeys } from "@/features/college-admin/query-keys";

export function useHrVacancyCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.hrVacancyCreatePage(),
    queryFn: fetchHrVacancyCreatePage,
    enabled,
  });
}

export function useCreateHrVacancy() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createHrVacancy,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.hrRecruitmentManagementPage() });
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.hrDashboardPage() });
    },
  });
}

export function useHrOnboardingCreatePage(enabled = true) {
  return useQuery({
    queryKey: collegeAdminQueryKeys.hrOnboardingCreatePage(),
    queryFn: fetchHrOnboardingCreatePage,
    enabled,
  });
}

export function useStartHrOnboarding() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: startHrOnboarding,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: collegeAdminQueryKeys.hrEmployeeOnboardingPage() });
    },
  });
}