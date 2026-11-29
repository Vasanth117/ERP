import { NextResponse } from "next/server";

import { type ApiResponse } from "@/lib/api/envelope";
import { serverApiBaseUrl } from "@/lib/env";
import type { AuthUser } from "@/lib/auth/types";

export async function GET(request: Request) {
  const authorization = request.headers.get("authorization");
  if (!authorization?.trim()) {
    return NextResponse.json({ message: "Unauthorized" }, { status: 401 });
  }

  const headers = new Headers({ Authorization: authorization });
  const tenantId = request.headers.get("x-tenant-id");
  if (tenantId) {
    headers.set("X-Tenant-Id", tenantId);
  }
  const demoView = request.headers.get("x-demo-college-view");
  if (demoView) {
    headers.set("X-Demo-College-View", demoView);
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${serverApiBaseUrl()}/auth/me`, {
      method: "GET",
      headers,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      {
        message:
          "Authentication service is unavailable. Please try again later.",
      },
      { status: 503 },
    );
  }

  const raw = await upstream.text();
  if (!raw.trim()) {
    return NextResponse.json(
      { message: "Empty response from authentication service" },
      { status: upstream.ok ? 502 : upstream.status },
    );
  }

  let envelope: ApiResponse<AuthUser>;
  try {
    envelope = JSON.parse(raw) as ApiResponse<AuthUser>;
  } catch {
    return NextResponse.json(
      { message: "Invalid response from authentication service" },
      { status: 502 },
    );
  }

  return NextResponse.json(envelope, { status: upstream.status });
}