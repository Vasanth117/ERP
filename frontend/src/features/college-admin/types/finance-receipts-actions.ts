export type ReceiptBulkGeneratePage = {
  modal_title: string;
  modal_subtitle: string;
  eligible_count: number;
  eligible_amount_label: string;
  empty_message: string;
  submit_label: string;
  generated_at: string;
};

export type ReceiptBulkGenerateResult = {
  attempted: number;
  issued: number;
  skipped: number;
  failed: { transaction_id: string; message: string }[];
};

export type DuesRemindersConfirmPage = {
  modal_title: string;
  modal_subtitle: string;
  eligible_demands: number;
  eligible_students: number;
  total_balance_label: string;
  empty_message: string;
  submit_label: string;
  generated_at: string;
};

export type DuesRemindersSendResult = {
  queued: number;
  students: number;
};