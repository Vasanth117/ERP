import { AttendanceShortageDetailScreen } from "@/features/student/components/screens/attendance-shortage-detail-screen";

type PageProps = {
  params: Promise<{ courseCode: string }>;
};

export default async function Page({ params }: PageProps) {
  const { courseCode } = await params;
  return <AttendanceShortageDetailScreen courseCode={decodeURIComponent(courseCode)} />;
}