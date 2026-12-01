import { redirect } from "next/navigation";

export default function Page() {
  redirect("/student/timetable/calendar?view=academic");
}