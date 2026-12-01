import { AttendanceSubjectDetailScreen } from "@/features/student/components/screens/attendance-subject-detail-screen";

type PageProps = {
  params: Promise<{ courseCode: string }>;
};

export default async function Page({ params }: PageProps) {
  const { courseCode } = await params;
  return <AttendanceSubjectDetailScreen courseCode={decodeURIComponent(courseCode)} />;
}