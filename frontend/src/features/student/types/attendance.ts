export type AttendanceMark = {
  session_id: string;
  session_date: string;
  course_code: string;
  section: string;
  status: string | null;
  verified: boolean;
};

export type SubjectAttendanceDetail = {
  course_code: string;
  section: string;
  subject_id: string | null;
  percentage: number | null;
  sessions_held: number;
  sessions_recorded: number;
  min_required: number;
  below_threshold: boolean;
  data_status: string;
};

export type AttendanceSemesterSummary = {
  academic_year_label: string;
  semester_label: string;
  overall_percentage: number | null;
  min_required: number;
  data_status: string;
  subjects: SubjectAttendanceDetail[];
  shortage_warnings: string[];
};

export type AttendanceEligibility = {
  eligible: boolean;
  overall_percentage: number | null;
  min_required: number;
  reasons: string[];
  data_status: string;
};

export type AttendanceShortage = {
  course_code: string;
  section: string;
  percentage: number | null;
  min_required: number;
  sessions_remaining_to_clear: number | null;
};

export type DiscrepancyRequestCreate = {
  session_id: string;
  claimed_status: string;
  reason: string;
};

export type DiscrepancyRequest = {
  id: string;
  session_id: string;
  course_code: string;
  section: string;
  session_date: string;
  recorded_status: string | null;
  claimed_status: string;
  reason: string;
  status: string;
  reviewer_note: string | null;
  submitted_at: string;
  resolved_at: string | null;
};

export type AttendanceSummaryExport = {
  generated_at: string;
  academic_year_label: string;
  semester_label: string;
  data_status: string;
  csv_content: string;
};

export type AttendanceShortageAlert = {
  title: string;
  description: string;
  href: string;
  link_label: string;
};

export type AttendanceOverviewKpis = {
  overall_percentage: number | null;
  sessions_conducted: number;
  attended_count: number;
  absent_count: number;
};

export type AttendanceOverallSummary = {
  sessions_conducted: number;
  attended_count: number;
  absent_count: number;
  approved_leave_count: number;
  overall_percentage: number | null;
  required_percentage: number;
};

export type AttendanceTrendPoint = {
  month_label: string;
  percentage: number | null;
  bar_tone: string;
};

export type AttendanceOverviewPage = {
  page_title: string;
  page_subtitle: string;
  anchor_date: string;
  snapshot_footer: string;
  academic_year_label: string;
  semester_label: string;
  data_status: string;
  raise_correction_available: boolean;
  shortage_alert: AttendanceShortageAlert | null;
  dashboard_kpis: AttendanceOverviewKpis;
  overall_summary: AttendanceOverallSummary;
  trend_points: AttendanceTrendPoint[];
  disclaimer: string;
};

export type AttendanceSubjectRow = {
  course_code: string;
  section: string;
  subject_label: string;
  attended_count: number;
  sessions_held: number;
  missed_count: number;
  percentage: number | null;
  status_label: string;
  status_tone: string;
  detail_path: string;
};

export type AttendanceSubjectsPage = {
  page_title: string;
  page_subtitle: string;
  academic_year_label: string;
  semester_label: string;
  data_status: string;
  rows: AttendanceSubjectRow[];
  table_footer: string;
};

export type AttendanceSubjectSessionRow = {
  session_id: string;
  date_label: string;
  time_label: string;
  faculty_label: string;
  session_type_label: string;
  status_label: string;
  status_tone: string;
};

export type AttendanceSubjectDetailPage = {
  page_title: string;
  page_subtitle: string;
  course_code: string;
  section: string;
  subject_label: string;
  percentage: number | null;
  required_percentage: number;
  percentage_hint: string | null;
  percentage_hint_tone: string | null;
  attended_count: number;
  sessions_held: number;
  missed_count: number;
  approved_leave_count: number;
  session_rows: AttendanceSubjectSessionRow[];
  table_footer: string;
  total_sessions: number;
  page: number;
  page_size: number;
  total_pages: number;
  report_discrepancy_available: boolean;
};

export type AttendanceFilterOption = { value: string; label: string };

export type AttendanceHistorySessionRow = AttendanceSubjectSessionRow & {
  session_date: string;
  course_code: string;
  section: string;
  subject_label: string;
  mark_status: string;
};

export type AttendanceCalendarDayCell = {
  anchor_date: string;
  in_month: boolean;
  day_number: number | null;
  session_count: number;
  is_today: boolean;
  day_tone: string;
};

export type AttendanceCalendarPage = {
  page_title: string;
  page_subtitle: string;
  semester_chip: string;
  academic_year_label: string;
  semester_label: string;
  anchor_date: string;
  prev_month: string;
  next_month: string;
  weekday_labels: string[];
  weeks: AttendanceCalendarDayCell[][];
  month_footer: string;
};

export type AttendanceSessionHistoryPage = {
  page_title: string;
  page_subtitle: string;
  snapshot_footer: string;
  academic_year_label: string;
  semester_label: string;
  semester_chip: string;
  subject_options: AttendanceFilterOption[];
  status_options: AttendanceFilterOption[];
  selected_course_code: string | null;
  selected_status: string | null;
  search_query: string | null;
  selected_session_date: string | null;
  rows: AttendanceHistorySessionRow[];
  table_footer: string;
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  export_available: boolean;
};

export type AttendanceShortageOverviewRow = {
  course_code: string;
  section: string;
  subject_label: string;
  current_percentage: number | null;
  required_percentage: number;
  extra_classes_needed: number | null;
  status_label: string;
  status_tone: string;
  detail_path: string;
};

export type AttendanceShortagesOverviewPage = {
  page_title: string;
  page_subtitle: string;
  required_percentage: number;
  rows: AttendanceShortageOverviewRow[];
  table_footer: string;
  policy_note_title: string;
  policy_note_body: string;
};

export type AttendanceShortageProjection = {
  label: string;
  detail: string;
  percentage: number | null;
  bar_tone: string;
};

export type AttendanceShortageDetailPage = {
  page_title: string;
  page_subtitle: string;
  course_code: string;
  section: string;
  subject_label: string;
  attended_count: number;
  sessions_conducted: number;
  current_percentage: number | null;
  required_percentage: number;
  remaining_sessions: number;
  classes_needed: number | null;
  projections: AttendanceShortageProjection[];
  report_discrepancy_available: boolean;
};

export type DiscrepancyRequestTimelineStep = {
  label: string;
  detail: string;
  step_tone: string;
  reached: boolean;
};

export type DiscrepancyRequestHistoryRow = {
  request_id: string;
  display_request_id: string;
  subject_label: string;
  session_date_label: string;
  expected_status_label: string;
  status_label: string;
  status_tone: string;
  timeline: DiscrepancyRequestTimelineStep[];
};

export type AttendanceDiscrepancyRequestsPage = {
  page_title: string;
  page_subtitle: string;
  history_figma_node: string;
  new_request_available: boolean;
  snapshot_footer: string;
  rows: DiscrepancyRequestHistoryRow[];
  table_footer: string;
  selected_request_id: string | null;
  selected_display_request_id: string | null;
  selected_timeline: DiscrepancyRequestTimelineStep[];
};

export type DiscrepancyEligibleSession = {
  session_id: string;
  subject_label: string;
  date_label: string;
  short_date_label: string;
  recorded_status_label: string;
};

export type DiscrepancyStatusOption = {
  value: string;
  label: string;
};

export type AttendanceDiscrepancySubmitPage = {
  checklist_page_title: string;
  checklist_page_subtitle: string;
  page_title: string;
  checklist_figma_node: string;
  checklist_items: string[];
  eligible_sessions_hint: string | null;
  session_id: string | null;
  context_subtitle: string | null;
  subject_label: string | null;
  session_date_label: string | null;
  recorded_status_label: string | null;
  expected_status_options: DiscrepancyStatusOption[];
  default_expected_status: string;
  reviewer_name: string | null;
  decision_time_label: string;
  supporting_file_available: boolean;
  supporting_file_label: string;
  eligible_sessions: DiscrepancyEligibleSession[];
};