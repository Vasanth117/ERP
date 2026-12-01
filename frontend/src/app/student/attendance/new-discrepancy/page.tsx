import { redirect } from "next/navigation";

type PageProps = {
  searchParams: Promise<{ session_id?: string }>;
};

export default async function Page({ searchParams }: PageProps) {
  const { session_id } = await searchParams;
  if (session_id) {
    redirect(
      `/student/attendance/requests?new=1&flow=checklist&session_id=${encodeURIComponent(session_id)}`,
    );
  }
  redirect("/student/attendance/requests?new=1&flow=checklist");
}