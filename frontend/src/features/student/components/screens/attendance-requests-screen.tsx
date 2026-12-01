"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

import {
  AttendanceDiscrepancyChecklistSection,
  AttendanceDiscrepancyHistorySection,
  AttendanceDiscrepancySubmitSection,
} from "@/features/student/components/attendance/attendance-discrepancy-requests-ui";
import { QueryState } from "@/features/student/components/ui/student-screen-ui";
import {
  useAttendanceDiscrepancyRequestsPage,
  useAttendanceDiscrepancySubmitPage,
  useSubmitDiscrepancyRequest,
} from "@/features/student/hooks/use-student-attendance";

const REQUESTS_PATH = "/student/attendance/requests";

export function AttendanceRequestsScreen() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const flow = searchParams.get("flow");
  const sessionId = searchParams.get("session_id") ?? "";
  const selectedRequest = searchParams.get("request") ?? undefined;
  const wizardOpen = flow === "checklist" || flow === "submit" || searchParams.get("new") === "1";

  const historyQuery = useAttendanceDiscrepancyRequestsPage(selectedRequest);
  const showSubmit = wizardOpen && flow === "submit" && Boolean(sessionId);
  const checklistQuery = useAttendanceDiscrepancySubmitPage(
    showSubmit ? undefined : sessionId || undefined,
    wizardOpen && !showSubmit,
  );
  const submitQuery = useAttendanceDiscrepancySubmitPage(sessionId, showSubmit);
  const submitMutation = useSubmitDiscrepancyRequest();

  const pushParams = useCallback(
    (patch: Record<string, string | undefined>) => {
      const p = new URLSearchParams(searchParams.toString());
      Object.entries(patch).forEach(([k, v]) => {
        if (v === undefined || v === "") p.delete(k);
        else p.set(k, v);
      });
      const qs = p.toString();
      router.push(qs ? `${REQUESTS_PATH}?${qs}` : REQUESTS_PATH);
    },
    [router, searchParams],
  );

  const closeWizard = useCallback(() => {
    pushParams({ flow: undefined, session_id: undefined, new: undefined });
  }, [pushParams]);

  const onNewRequest = useCallback(() => {
    pushParams({ new: "1", flow: "checklist", session_id: undefined, request: undefined });
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, [pushParams]);

  const onContinue = useCallback(() => {
    if (!sessionId) return;
    pushParams({ flow: "submit", session_id: sessionId, new: "1" });
  }, [pushParams, sessionId]);

  const onSubmit = useCallback(
    (payload: { claimed_status: string; reason: string }) => {
      if (!sessionId) return;
      submitMutation.mutate(
        { session_id: sessionId, claimed_status: payload.claimed_status, reason: payload.reason },
        {
          onSuccess: () => {
            closeWizard();
            void historyQuery.refetch();
            void checklistQuery.refetch();
          },
        },
      );
    },
    [sessionId, submitMutation, closeWizard, historyQuery, checklistQuery],
  );

  return (
    <div className="space-y-10" data-figma-page="ST 06">
      {wizardOpen ? (
        showSubmit ? (
          <QueryState
            isLoading={submitQuery.isLoading}
            isError={submitQuery.isError}
            error={submitQuery.error}
            onRetry={() => void submitQuery.refetch()}
          >
            {submitQuery.data?.session_id ? (
              <AttendanceDiscrepancySubmitSection
                data={submitQuery.data}
                onCancel={() => pushParams({ flow: "checklist", session_id: sessionId, new: "1" })}
                onBack={closeWizard}
                onSubmit={onSubmit}
                submitting={submitMutation.isPending}
              />
            ) : null}
          </QueryState>
        ) : (
          <QueryState
            isLoading={checklistQuery.isLoading}
            isError={checklistQuery.isError}
            error={checklistQuery.error}
            onRetry={() => void checklistQuery.refetch()}
          >
            {checklistQuery.data ? (
              <AttendanceDiscrepancyChecklistSection
                data={checklistQuery.data}
                sessionId={sessionId}
                onSessionChange={(id) => pushParams({ flow: "checklist", session_id: id || undefined, new: "1" })}
                onContinue={onContinue}
                onCancel={closeWizard}
              />
            ) : null}
          </QueryState>
        )
      ) : null}

      <QueryState
        isLoading={historyQuery.isLoading}
        isError={historyQuery.isError}
        error={historyQuery.error}
        onRetry={() => void historyQuery.refetch()}
      >
        {historyQuery.data ? (
          <AttendanceDiscrepancyHistorySection
            data={historyQuery.data}
            selectedRequestId={selectedRequest ?? historyQuery.data.selected_request_id ?? null}
            onSelectRequest={(id) => pushParams({ request: id })}
            onNewRequest={onNewRequest}
          />
        ) : null}
      </QueryState>
    </div>
  );
}