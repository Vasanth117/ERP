export const TIMETABLE_CALENDAR_PATH = "/student/timetable/calendar";

export type TimetableCalendarViewKey = "academic" | "holidays";

export const TIMETABLE_CALENDAR_VIEW_OPTIONS: {
  key: TimetableCalendarViewKey;
  label: string;
  figmaFrame: string;
}[] = [
  { key: "academic", label: "Academic calendar", figmaFrame: "164:16491" },
  { key: "holidays", label: "Holidays & events", figmaFrame: "164:16810" },
];

export function parseTimetableCalendarView(raw: string | null): TimetableCalendarViewKey {
  if (raw === "holidays" || raw === "events") return "holidays";
  return "academic";
}

export const CALENDAR_PAGE_SIZE = 5;

export function buildCalendarQueryPath(
  basePath: string,
  params: { view?: TimetableCalendarViewKey; offset?: number },
): string {
  const search = new URLSearchParams();
  if (params.view && params.view !== "academic") {
    search.set("view", params.view);
  }
  if (params.offset && params.offset > 0) {
    search.set("offset", String(params.offset));
  }
  const q = search.toString();
  return q ? `${basePath}?${q}` : basePath;
}