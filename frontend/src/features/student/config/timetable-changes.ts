export const TIMETABLE_CHANGES_PATH = "/student/timetable/changes";

export type TimetableChangesViewKey = "notifications" | "cancelled";

export const TIMETABLE_CHANGES_VIEW_OPTIONS: {
  key: TimetableChangesViewKey;
  label: string;
  figmaFrame: string;
}[] = [
  { key: "notifications", label: "Notifications", figmaFrame: "164:17103" },
  { key: "cancelled", label: "Cancelled", figmaFrame: "ST 05" },
];

export function parseTimetableChangesView(raw: string | null): TimetableChangesViewKey {
  if (raw === "cancelled") return "cancelled";
  return "notifications";
}

export const CHANGES_PAGE_SIZE = 5;

export function buildChangesQueryPath(
  basePath: string,
  params: { view?: TimetableChangesViewKey },
): string {
  const search = new URLSearchParams();
  if (params.view && params.view !== "notifications") {
    search.set("view", params.view);
  }
  const q = search.toString();
  return q ? `${basePath}?${q}` : basePath;
}