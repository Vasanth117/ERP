import type { StudentFeeAssignStudentOption } from "@/features/college-admin/types/student-fee-assign";

export type FilterOption = { value: string; label: string };

export type HrVacancyCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  job_title_label: string;
  job_title_placeholder: string;
  department_label: string;
  openings_label: string;
  employment_type_label: string;
  description_label: string;
  description_placeholder: string;
  closes_label: string;
  publish_label: string;
  submit_label: string;
  department_options: FilterOption[];
  employment_type_options: FilterOption[];
  default_employment_type: string;
  default_openings: number;
  default_publish_now: boolean;
  generated_at: string;
};

export type HrVacancyCreatePayload = {
  job_title: string;
  department_id: string;
  vacancies?: number;
  employment_type?: string;
  job_description?: string;
  application_deadline?: string;
  publish_now?: boolean;
};

export type HrOnboardingCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  employee_label: string;
  joining_date_label: string;
  submit_label: string;
  employee_options: StudentFeeAssignStudentOption[];
  generated_at: string;
};

export type HrOnboardingCreatePayload = {
  user_id: string;
  joining_date?: string;
};