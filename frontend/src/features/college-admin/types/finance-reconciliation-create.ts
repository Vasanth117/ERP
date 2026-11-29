export type FilterOption = { value: string; label: string };

export type ReconciliationBatchCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  period_select_label: string;
  period_name_label: string;
  period_name_placeholder: string;
  period_start_label: string;
  period_end_label: string;
  source_type_label: string;
  submit_label: string;
  period_options: FilterOption[];
  source_type_options: FilterOption[];
  default_period_id: string;
  default_period_label: string;
  default_period_start: string;
  default_period_end: string;
  default_source_type: string;
  new_period_option_value: string;
  generated_at: string;
};

export type ReconciliationBatchCreatePayload = {
  period_id?: string;
  period_label?: string;
  period_start?: string;
  period_end?: string;
  source_type: string;
};

export type FinancialReportCreatePage = {
  modal_title: string;
  modal_subtitle: string;
  name_label: string;
  name_placeholder: string;
  template_label: string;
  period_label: string;
  period_placeholder: string;
  format_label: string;
  schedule_label: string;
  shared_label: string;
  submit_label: string;
  template_options: FilterOption[];
  format_options: FilterOption[];
  schedule_options: FilterOption[];
  default_template_key: string;
  default_period_label: string;
  default_schedule_key: string;
  generated_at: string;
};

export type FinancialReportCreatePayload = {
  name: string;
  template_key: string;
  period_label?: string;
  formats: string[];
  schedule_key: string;
  shared?: boolean;
};