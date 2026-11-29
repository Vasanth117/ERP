"""Smoke-test college-admin dashboard APIs against the GHIT demo tenant."""

from __future__ import annotations

import asyncio
import json
import sys

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
TENANT = "ghit-demo"
EMAIL = "admin@ghit-demo.edu"
PASSWORD = "DemoCollege123!"


ENDPOINTS = [
    ("/college-admin/dashboard", {"range": "semester"}),
    ("/college-admin/dashboard/statistics", {}),
    ("/college-admin/dashboard/operations", {}),
    ("/college-admin/dashboard/pending-approvals", {"limit": 20, "offset": 0}),
    ("/college-admin/dashboard/activities", {"limit": 20, "offset": 0, "range": "month"}),
    ("/college-admin/dashboard/faculty-statistics", {"range": "today"}),
    ("/college-admin/dashboard/department-performance", {}),
    ("/college-admin/dashboard/academic-performance", {}),
    ("/college-admin/dashboard/attendance-overview", {"range": "month"}),
    ("/college-admin/dashboard/finance-summary", {}),
]


def _ok_stats(data: dict) -> list[str]:
    notes: list[str] = []
    stats = data.get("statistics") or {}
    if (stats.get("total_students") or 0) < 100:
        notes.append("low total_students")
    trend = data.get("attendance_trend") or []
    if not trend:
        notes.append("empty attendance_trend")
    elif all(p.get("faculty_pct") is None for p in trend):
        notes.append("faculty_pct missing in attendance_trend")
    fees = data.get("fee_monthly_collection") or []
    if not fees:
        notes.append("empty fee_monthly_collection")
    if (data.get("pending_approval_count") or 0) < 1:
        notes.append("no pending approvals on overview")
    return notes


async def main() -> int:
    async with httpx.AsyncClient(base_url=BASE, timeout=180.0) as client:
        login = await client.post(
            "/auth/login",
            json={"email": EMAIL, "password": PASSWORD, "tenant_code": TENANT},
        )
        if login.status_code != 200:
            print("LOGIN FAILED", login.status_code, login.text[:500])
            return 1
        token = login.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-Demo-College-View": "1"}
        failures = 0
        for path, params in ENDPOINTS:
            r = await client.get(path, headers=headers, params=params)
            if r.status_code != 200:
                print(f"FAIL {path} -> {r.status_code}")
                failures += 1
                continue
            body = r.json()
            if not body.get("success"):
                print(f"FAIL {path} success=false")
                failures += 1
                continue
            payload = body.get("data") or {}
            if path.endswith("/dashboard"):
                issues = _ok_stats(payload)
                print(
                    f"OK  {path} students={payload.get('statistics', {}).get('total_students')} "
                    f"trend_pts={len(payload.get('attendance_trend') or [])} "
                    f"fee_pts={len(payload.get('fee_monthly_collection') or [])} "
                    f"pending={payload.get('pending_approval_count')}"
                )
                for issue in issues:
                    print(f"    warn: {issue}")
            elif "items" in payload:
                print(f"OK  {path} items={len(payload['items'])} total={payload.get('total')}")
            else:
                print(f"OK  {path} keys={list(payload.keys())[:6]}")
        if failures:
            return 1
        print("College admin demo audit passed.")
        return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))