"use client";

import { StudentModuleChrome } from "@/features/student/components/layout/student-module-chrome";
import { studentSt06Tabs } from "@/features/student/config/st06-tabs";

/** ST 06 — module header then horizontal tabs (parent gates on moduleKey attendance). */
export function StudentSt06ModuleNav() {
  return (
    <StudentModuleChrome moduleKey="attendance" tabs={studentSt06Tabs} figmaNode="164:17399" />
  );
}