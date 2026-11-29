"use client";

import { usePathname } from "next/navigation";

import { CollegeAdminSectionNav } from "@/features/college-admin/components/ui/college-admin-section-nav";
import type { HrRecruitmentSubNavItem } from "@/features/college-admin/types/hr-recruitment";

function isSubNavActive(pathname: string, href: string) {
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function HrRecruitmentSubNav({ items }: { items: HrRecruitmentSubNavItem[] }) {
  const pathname = usePathname() ?? "";
  if (!items.length) return null;

  return (
    <CollegeAdminSectionNav
      aria-label="HR section navigation"
      items={items.map((item) => ({
        key: item.key,
        label: item.label,
        href: item.href,
        active: isSubNavActive(pathname, item.href),
      }))}
    />
  );
}