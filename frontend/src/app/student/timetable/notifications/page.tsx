import { redirect } from "next/navigation";

export default function Page() {
  redirect("/student/timetable/changes?view=notifications");
}