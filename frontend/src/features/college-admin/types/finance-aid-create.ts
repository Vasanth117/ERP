import type { StudentFeeAssignStudentOption } from "@/features/college-admin/types/student-fee-assign";

export type ScholarshipProgramCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  title_label: string;
  title_placeholder: string;
  code_label: string;
  code_placeholder: string;
  description_label: string;
  description_placeholder: string;
  academic_year_label: string;
  programme_filter_label: string;
  scholarship_type_label: string;
  funding_source_label: string;
  student_category_label: string;
  max_award_label: string;
  max_awards_label: string;
  application_start_label: string;
  application_deadline_label: string;
  status_label: string;
  applications_open_label: string;
  submit_label: string;
  academic_year_options: { value: string; label: string }[];
  programme_options: { value: string; label: string }[];
  scholarship_type_options: { value: string; label: string }[];
  funding_source_options: { value: string; label: string }[];
  student_category_options: { value: string; label: string }[];
  status_options: { value: string; label: string }[];
  default_academic_year: string;
  default_scholarship_type: string;
  default_funding_source: string;
  default_status: string;
  generated_at: string;
};

export type ScholarshipProgramUpsertPayload = {
  title: string;
  scholarship_code?: string;
  description?: string;
  funding_source?: string;
  scholarship_type?: string;
  academic_year_label?: string;
  applicable_programmes?: string[];
  eligible_student_categories?: string[];
  max_award_amount?: number;
  max_awards?: number;
  application_start?: string;
  application_deadline?: string;
  program_status?: string;
  applications_open?: boolean;
};

export type ConcessionCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  student_label: string;
  title_label: string;
  title_placeholder: string;
  amount_label: string;
  percent_label: string;
  submit_label: string;
  student_options: StudentFeeAssignStudentOption[];
  generated_at: string;
};

export type ConcessionCreatePayload = {
  student_user_id: string;
  title: string;
  amount: number;
  percent?: number;
};

export type RefundCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  student_label: string;
  transaction_label: string;
  amount_label: string;
  submit_label: string;
  student_options: StudentFeeAssignStudentOption[];
  transaction_options: { transaction_id: string; student_user_id: string; label: string; amount: number }[];
  generated_at: string;
};