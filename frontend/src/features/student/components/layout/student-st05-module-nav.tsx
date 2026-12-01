"use client";

import { StudentModuleChrome } from "@/features/student/components/layout/student-module-chrome";
import { studentSt05Tabs } from "@/features/student/config/st05-tabs";

/** ST 05 — module header then horizontal tabs (parent gates on moduleKey timetable). */
export function StudentSt05ModuleNav() {
  return (
    <StudentModuleChrome
      moduleKey="timetable"
      tabs={studentSt05Tabs}
      figmaNode="164:14233"
    />
  );
}