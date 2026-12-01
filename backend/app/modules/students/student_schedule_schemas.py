"""Student timetable and attendance API schemas."""

from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.academics.enums import SessionType
from app.modules.attendance.enums import AttendanceMarkStatus
from app.modules.students.student_schedule_enums import AttendanceDataStatus, DiscrepancyRequestStatus


class FacultySlotInfo(BaseModel):
    faculty_user_id: str
    display_name: str
    role: str | None = None


class StudentTimetableSlotRead(BaseModel):
    id: str
    day_of_week: int
    start_time: time
    end_time: time
    course_code: str
    course_name: str
    section: str
    session_type: SessionType
    room: str | None = None
    laboratory: str | None = None
    status: str
    faculty: list[FacultySlotInfo] = Field(default_factory=list)


class StudentTimetableDayRead(BaseModel):
    anchor_date: date
    slots: list[StudentTimetableSlotRead]


class StudentTimetableWeekRead(BaseModel):
    anchor_date: date
    days: list[StudentTimetableDayRead]


class StudentTimetableSemesterRead(BaseModel):
    academic_year_label: str
    semester_label: str
    slots: list[StudentTimetableSlotRead]
    cancelled_slots: list[StudentTimetableSlotRead] = Field(default_factory=list)
    rescheduled_slots: list[StudentTimetableSlotRead] = Field(default_factory=list)


class CalendarEventStudentRead(BaseModel):
    id: str
    title: str
    description: str | None = None
    event_at: datetime
    event_type: str
    source: str = "academic"


class ExaminationScheduleStudentRead(BaseModel):
    id: str
    title: str
    course_code: str
    section: str | None = None
    exam_type: str
    scheduled_at: datetime
    room: str | None = None


class TimetableChangeStudentRead(BaseModel):
    id: str
    change_type: str
    summary: str
    effective_at: datetime
    related_session_id: str | None = None


class TimetableNotificationStudentRead(BaseModel):
    id: str
    title: str
    body: str
    notification_type: str
    created_at: datetime
    read_at: datetime | None = None


class ClassSessionStudentRead(BaseModel):
    id: str
    course_code: str
    section: str
    session_type: SessionType
    scheduled_start: datetime
    scheduled_end: datetime
    room: str | None = None
    laboratory: str | None = None
    status: str
    topic: str | None = None


class AttendanceMarkRead(BaseModel):
    session_id: str
    session_date: date
    course_code: str
    section: str
    status: AttendanceMarkStatus | None = None
    verified: bool = False


class SubjectAttendanceDetailRead(BaseModel):
    course_code: str
    section: str
    subject_id: str | None = None
    percentage: float | None = None
    sessions_held: int = 0
    sessions_recorded: int = 0
    min_required: float
    below_threshold: bool = False
    data_status: AttendanceDataStatus = AttendanceDataStatus.NOT_AVAILABLE


class AttendanceSemesterSummaryRead(BaseModel):
    academic_year_label: str
    semester_label: str
    overall_percentage: float | None = None
    min_required: float
    data_status: AttendanceDataStatus
    subjects: list[SubjectAttendanceDetailRead]
    shortage_warnings: list[str] = Field(default_factory=list)


class AttendanceEligibilityRead(BaseModel):
    eligible: bool
    overall_percentage: float | None = None
    min_required: float
    reasons: list[str] = Field(default_factory=list)
    data_status: AttendanceDataStatus


class AttendanceShortageRead(BaseModel):
    course_code: str
    section: str
    percentage: float | None
    min_required: float
    sessions_remaining_to_clear: int | None = None


class AttendanceShortageAlertRead(BaseModel):
    title: str
    description: str
    href: str
    link_label: str = "View shortage →"


class AttendanceOverviewKpisRead(BaseModel):
    overall_percentage: float | None = None
    sessions_conducted: int = 0
    attended_count: int = 0
    absent_count: int = 0


class AttendanceOverallSummaryRead(BaseModel):
    sessions_conducted: int = 0
    attended_count: int = 0
    absent_count: int = 0
    approved_leave_count: int = 0
    overall_percentage: float | None = None
    required_percentage: float


class AttendanceTrendPointRead(BaseModel):
    month_label: str
    percentage: float | None = None
    bar_tone: str = "muted"


class AttendanceOverviewPageRead(BaseModel):
    page_title: str = "Attendance Dashboard"
    page_subtitle: str
    anchor_date: date
    snapshot_footer: str
    academic_year_label: str
    semester_label: str
    data_status: AttendanceDataStatus
    raise_correction_available: bool = False
    shortage_alert: AttendanceShortageAlertRead | None = None
    dashboard_kpis: AttendanceOverviewKpisRead
    overall_summary: AttendanceOverallSummaryRead
    trend_points: list[AttendanceTrendPointRead] = Field(default_factory=list)
    disclaimer: str = "Live attendance from submitted class sessions · All times IST"


class AttendanceSubjectRowRead(BaseModel):
    course_code: str
    section: str
    subject_label: str
    attended_count: int
    sessions_held: int
    missed_count: int
    percentage: float | None = None
    status_label: str
    status_tone: str
    detail_path: str


class AttendanceSubjectsPageRead(BaseModel):
    page_title: str = "Subject-wise Attendance"
    page_subtitle: str
    academic_year_label: str
    semester_label: str
    data_status: AttendanceDataStatus
    rows: list[AttendanceSubjectRowRead] = Field(default_factory=list)
    table_footer: str


class AttendanceSubjectSessionRowRead(BaseModel):
    session_id: str
    date_label: str
    time_label: str
    faculty_label: str
    session_type_label: str
    status_label: str
    status_tone: str


class AttendanceSubjectDetailPageRead(BaseModel):
    page_title: str = "Subject Attendance Details"
    page_subtitle: str
    course_code: str
    section: str
    subject_label: str
    percentage: float | None = None
    required_percentage: float
    percentage_hint: str | None = None
    percentage_hint_tone: str | None = None
    attended_count: int = 0
    sessions_held: int = 0
    missed_count: int = 0
    approved_leave_count: int = 0
    session_rows: list[AttendanceSubjectSessionRowRead] = Field(default_factory=list)
    table_footer: str
    total_sessions: int = 0
    page: int = 1
    page_size: int = 4
    total_pages: int = 1
    report_discrepancy_available: bool = False


class AttendanceHistorySessionRowRead(BaseModel):
    session_id: str
    session_date: date
    course_code: str
    section: str
    subject_label: str
    date_label: str
    time_label: str
    faculty_label: str
    session_type_label: str
    status_label: str
    status_tone: str
    mark_status: str


class AttendanceFilterOptionRead(BaseModel):
    value: str
    label: str


class AttendanceCalendarDayCellRead(BaseModel):
    anchor_date: date
    in_month: bool
    day_number: int | None = None
    session_count: int = 0
    is_today: bool = False
    day_tone: str = "muted"


class AttendanceCalendarPageRead(BaseModel):
    page_title: str = "Attendance Calendar"
    page_subtitle: str
    semester_chip: str
    academic_year_label: str
    semester_label: str
    anchor_date: date
    prev_month: date
    next_month: date
    weekday_labels: list[str] = Field(
        default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    )
    weeks: list[list[AttendanceCalendarDayCellRead]]
    month_footer: str


class AttendanceSessionHistoryPageRead(BaseModel):
    page_title: str = "Session-wise Attendance History"
    page_subtitle: str = "Every session this semester"
    snapshot_footer: str
    academic_year_label: str
    semester_label: str
    semester_chip: str
    subject_options: list[AttendanceFilterOptionRead] = Field(default_factory=list)
    status_options: list[AttendanceFilterOptionRead] = Field(default_factory=list)
    selected_course_code: str | None = None
    selected_status: str | None = None
    search_query: str | None = None
    selected_session_date: date | None = None
    rows: list[AttendanceHistorySessionRowRead] = Field(default_factory=list)
    table_footer: str
    total: int = 0
    page: int = 1
    page_size: int = 4
    total_pages: int = 1
    export_available: bool = True


class AttendanceShortageOverviewRowRead(BaseModel):
    course_code: str
    section: str
    subject_label: str
    current_percentage: float | None = None
    required_percentage: float
    extra_classes_needed: int | None = None
    status_label: str
    status_tone: str
    detail_path: str


class AttendanceShortagesOverviewPageRead(BaseModel):
    page_title: str = "Attendance Shortage Overview"
    page_subtitle: str
    required_percentage: float
    rows: list[AttendanceShortageOverviewRowRead] = Field(default_factory=list)
    table_footer: str
    policy_note_title: str = "Calculated from college policy"
    policy_note_body: str = (
        "The number of classes is an estimate based on the remaining scheduled sessions."
    )


class AttendanceShortageProjectionRead(BaseModel):
    label: str
    detail: str
    percentage: float | None = None
    bar_tone: str = "success"


class AttendanceShortageDetailPageRead(BaseModel):
    page_title: str = "Shortage Subject Details"
    page_subtitle: str
    course_code: str
    section: str
    subject_label: str
    attended_count: int = 0
    sessions_conducted: int = 0
    current_percentage: float | None = None
    required_percentage: float
    remaining_sessions: int = 0
    classes_needed: int | None = None
    projections: list[AttendanceShortageProjectionRead] = Field(default_factory=list)
    report_discrepancy_available: bool = False


class DiscrepancyRequestCreate(BaseModel):
    session_id: str
    claimed_status: AttendanceMarkStatus
    reason: str = Field(min_length=10, max_length=2000)

    model_config = {"extra": "forbid"}


class DiscrepancyRequestRead(BaseModel):
    id: str
    session_id: str
    course_code: str
    section: str
    session_date: date
    recorded_status: AttendanceMarkStatus | None = None
    claimed_status: AttendanceMarkStatus
    reason: str
    status: DiscrepancyRequestStatus
    reviewer_note: str | None = None
    submitted_at: datetime
    resolved_at: datetime | None = None


class DiscrepancyStatusOptionRead(BaseModel):
    value: str
    label: str


class DiscrepancyEligibleSessionRead(BaseModel):
    session_id: str
    subject_label: str
    date_label: str
    short_date_label: str
    recorded_status_label: str


class DiscrepancyRequestTimelineStepRead(BaseModel):
    label: str
    detail: str
    step_tone: str
    reached: bool = False


class DiscrepancyRequestHistoryRowRead(BaseModel):
    request_id: str
    display_request_id: str
    subject_label: str
    session_date_label: str
    expected_status_label: str
    status_label: str
    status_tone: str
    timeline: list[DiscrepancyRequestTimelineStepRead] = Field(default_factory=list)


class AttendanceDiscrepancyRequestsPageRead(BaseModel):
    page_title: str = "Request Status and History"
    page_subtitle: str = "Your attendance requests"
    history_figma_node: str = "164:20709"
    new_request_available: bool = False
    snapshot_footer: str
    rows: list[DiscrepancyRequestHistoryRowRead] = Field(default_factory=list)
    table_footer: str
    selected_request_id: str | None = None
    selected_display_request_id: str | None = None
    selected_timeline: list[DiscrepancyRequestTimelineStepRead] = Field(default_factory=list)


class AttendanceDiscrepancySubmitPageRead(BaseModel):
    checklist_page_title: str = "Attendance discrepancy request"
    checklist_page_subtitle: str = "Confirm these items before you submit a correction."
    page_title: str = "Submit Attendance Correction Request"
    checklist_figma_node: str = "164:20064"
    checklist_items: list[str] = Field(default_factory=list)
    eligible_sessions_hint: str | None = None
    session_id: str | None = None
    context_subtitle: str | None = None
    subject_label: str | None = None
    session_date_label: str | None = None
    recorded_status_label: str | None = None
    expected_status_options: list[DiscrepancyStatusOptionRead] = Field(default_factory=list)
    default_expected_status: str = AttendanceMarkStatus.PRESENT.value
    reviewer_name: str | None = None
    decision_time_label: str = "Up to 3 working days"
    supporting_file_available: bool = False
    supporting_file_label: str = "File upload is not enabled for your institution"
    eligible_sessions: list[DiscrepancyEligibleSessionRead] = Field(default_factory=list)


class AttendanceSummaryExportRead(BaseModel):
    generated_at: datetime
    academic_year_label: str
    semester_label: str
    data_status: AttendanceDataStatus
    csv_content: str


class TimetableOverviewKpisRead(BaseModel):
    classes_today: int
    classes_this_week: int
    next_exam_label: str | None = None
    next_exam_hint: str | None = None
    changes_count: int
    changes_new_count: int
    changes_hint: str | None = None


class TimetableOverviewTodayRowRead(BaseModel):
    id: str
    start_time: time
    end_time: time
    subject_label: str
    session_type_label: str
    room_label: str
    faculty_label: str


class TimetableOverviewHighlightRead(BaseModel):
    id: str
    kind: Literal["change", "holiday", "calendar"]
    title: str
    subtitle: str | None = None
    badge_label: str
    badge_tone: str


class TimetableOverviewPageRead(BaseModel):
    page_title: str = "Timetable Dashboard"
    anchor_date: date
    iso_week_number: int
    academic_year_label: str
    semester_label: str
    kpis: TimetableOverviewKpisRead
    today_rows: list[TimetableOverviewTodayRowRead]
    today_sessions_footer: str
    highlights: list[TimetableOverviewHighlightRead] = Field(default_factory=list)


class TimetableCourseFilterOptionRead(BaseModel):
    value: str
    label: str


class TimetableDailySessionRowRead(BaseModel):
    slot_id: str
    start_time: time
    end_time: time
    course_code: str
    subject_label: str
    session_type_label: str
    room_label: str
    faculty_label: str
    status_label: str
    status_tone: str


class TimetableSessionDetailFieldRead(BaseModel):
    label: str
    value: str


class TimetableSessionRelatedMaterialRead(BaseModel):
    material_id: str
    title: str
    material_type: str


class TimetableSessionDetailRead(BaseModel):
    slot_id: str
    panel_title: str = "Class session details"
    headline: str
    subheadline: str | None = None
    fields: list[TimetableSessionDetailFieldRead] = Field(default_factory=list)
    related_materials: list[TimetableSessionRelatedMaterialRead] = Field(default_factory=list)


class TimetableDailyPageRead(BaseModel):
    page_title: str = "Daily timetable"
    page_subtitle: str
    anchor_date: date
    prev_date: date
    next_date: date
    academic_year_label: str
    semester_label: str
    course_filter_options: list[TimetableCourseFilterOptionRead]
    selected_course_code: str | None = None
    timeline_rows: list[TimetableDailySessionRowRead]
    timeline_footer: str
    session_detail: TimetableSessionDetailRead | None = None


class TimetableWeeklyDayColumnRead(BaseModel):
    anchor_date: date
    day_label: str
    short_label: str
    session_count: int
    slots: list[TimetableDailySessionRowRead]


class TimetableWeeklyPageRead(BaseModel):
    page_title: str = "Weekly timetable"
    page_subtitle: str
    anchor_date: date
    academic_year_label: str
    semester_label: str
    course_filter_options: list[TimetableCourseFilterOptionRead]
    selected_course_code: str | None = None
    days: list[TimetableWeeklyDayColumnRead]
    week_footer: str


class TimetableMonthlyDayCellRead(BaseModel):
    anchor_date: date
    in_month: bool
    day_number: int | None = None
    session_count: int
    is_today: bool = False


class TimetableMonthlyPageRead(BaseModel):
    page_title: str = "Monthly timetable"
    page_subtitle: str
    anchor_date: date
    academic_year_label: str
    semester_label: str
    weekday_labels: list[str]
    weeks: list[list[TimetableMonthlyDayCellRead]]
    month_footer: str


class TimetableLaboratoryPageRead(BaseModel):
    page_title: str = "Laboratory timetable"
    page_subtitle: str
    anchor_date: date
    prev_date: date
    next_date: date
    academic_year_label: str
    semester_label: str
    course_filter_options: list[TimetableCourseFilterOptionRead]
    selected_course_code: str | None = None
    timeline_rows: list[TimetableDailySessionRowRead]
    timeline_footer: str
    session_detail: TimetableSessionDetailRead | None = None


class TimetableCalendarKeyDateRowRead(BaseModel):
    event_id: str
    event_name: str
    start_label: str
    end_label: str
    type_label: str
    type_tone: str


class TimetableAcademicCalendarPageRead(BaseModel):
    page_title: str = "Academic Calendar"
    page_subtitle: str
    academic_year_label: str
    semester_label: str
    panel_title: str = "Key dates"
    table_headers: list[str] = Field(default_factory=lambda: ["Event", "Start", "End", "Type"])
    rows: list[TimetableCalendarKeyDateRowRead]
    list_footer: str
    total: int
    download_available: bool
    has_more: bool


class TimetableHolidayEventRowRead(BaseModel):
    event_id: str
    date_label: str
    name: str
    type_label: str
    type_tone: str


class TimetableHolidayEventCalendarPageRead(BaseModel):
    page_title: str = "Holiday and Event Calendar"
    page_subtitle: str = "Holidays and campus events"
    panel_title: str = "Upcoming"
    table_headers: list[str] = Field(default_factory=lambda: ["Date", "Name", "Type"])
    rows: list[TimetableHolidayEventRowRead]
    list_footer: str
    total: int
    has_more: bool


class TimetableCalendarExportRead(BaseModel):
    filename: str
    content_type: str = "text/csv"
    csv_content: str


class TimetableChangeNotificationRowRead(BaseModel):
    notification_id: str
    when_label: str
    change_summary: str
    subject_label: str
    status_label: str
    status_tone: str
    is_unread: bool


class TimetableChangeNotificationsPageRead(BaseModel):
    page_title: str = "Timetable Change Notifications"
    page_subtitle: str = "Recent schedule changes"
    panel_title: str = "Changes"
    table_headers: list[str] = Field(
        default_factory=lambda: ["When", "Change", "Subject", "Status"]
    )
    rows: list[TimetableChangeNotificationRowRead]
    list_footer: str
    total: int
    unread_count: int
    mark_all_read_available: bool
    has_more: bool


class TimetableCancelledSessionRowRead(BaseModel):
    session_id: str
    when_label: str
    course_code: str
    subject_label: str
    status_label: str
    status_tone: str
    detail_label: str


class TimetableCancelledSessionsPageRead(BaseModel):
    page_title: str = "Cancelled & rescheduled sessions"
    page_subtitle: str = "Updates to scheduled classes"
    panel_title: str = "Sessions"
    table_headers: list[str] = Field(
        default_factory=lambda: ["When", "Course", "Subject", "Status", "Details"]
    )
    rows: list[TimetableCancelledSessionRowRead]
    list_footer: str
    total: int
