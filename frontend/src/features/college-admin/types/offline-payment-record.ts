import type { StudentFeeAssignStudentOption } from "@/features/college-admin/types/student-fee-assign";

export type OfflinePaymentRecordDemandOption = {
  demand_id: string;
  student_user_id: string;
  label: string;
  balance_amount: number;
  balance_label: string;
};

export type OfflinePaymentMethod = "cash" | "cheque" | "demand_draft" | "bank_transfer" | "upi";

export type OfflinePaymentRecordPage = {
  page_title: string;
  page_subtitle: string;
  student_label: string;
  demand_label: string;
  method_label: string;
  counter_label: string;
  amount_label: string;
  reference_label: string;
  reference_placeholder: string;
  submit_label: string;
  default_payment_method: OfflinePaymentMethod;
  default_counter_code: string;
  method_options: { value: string; label: string }[];
  counter_options: { value: string; label: string }[];
  student_options: StudentFeeAssignStudentOption[];
  demand_options: OfflinePaymentRecordDemandOption[];
  generated_at: string;
};

export type OfflineCollectionCreatePayload = {
  student_user_id: string;
  demand_id: string;
  amount: number;
  idempotency_key: string;
  offline_reference: string;
  payment_method: OfflinePaymentMethod;
  counter_code?: string;
};