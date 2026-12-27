"""Admin overview and offline evaluation routes for Documents 2.0 (T-005)."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request

from app.core.errors import Problem
from app.core.types import Schema, Slug
from app.ingest.objects import ObjectStore


class OverviewQuery(Schema):
    kb_id: Slug | None = None
    channel: Literal["internal", "public"] | None = None
    from_date: date | None = None
    to_date: date | None = None


class EvalQuery(Schema):
    kb_id: Slug | None = None


def _require_admin(s, member, kb_id: str | None):
    if not member["admin"]:
        raise Problem(403, "admin_required")
    if kb_id is not None and not s.one(
        "SELECT 1 FROM kbs WHERE tenant=? AND kb_id=?",
        (member["tenant"], kb_id),
    ):
        raise Problem(404, "kb_not_found")


def router(session, store: ObjectStore | None):
    routes = APIRouter(prefix="/v1/admin")

    @routes.get("/overview")
    def overview(request: Request, filters: Annotated[OverviewQuery, Query()]):
        with session(request) as (s, member):
            _require_admin(s, member, filters.kb_id)
            sql = "SELECT kb_id, channel, status, http_status, created_day FROM query_events WHERE tenant=?"
            params: list = [member["tenant"]]
            if filters.kb_id:
                sql += " AND kb_id=?"
                params.append(filters.kb_id)
            if filters.channel:
                sql += " AND channel=?"
                params.append(filters.channel)
            if filters.from_date:
                sql += " AND created_day>=?"
                params.append(filters.from_date.isoformat())
            if filters.to_date:
                sql += " AND created_day<=?"
                params.append(filters.to_date.isoformat())
            rows = s.all(sql, tuple(params))

        answered = sum(1 for r in rows if r["http_status"] < 500 and r["status"] == "answered")
        partial = sum(1 for r in rows if r["http_status"] < 500 and r["status"] == "partial")
        insufficient = sum(
            1 for r in rows if r["http_status"] < 500 and r["status"] == "insufficient_evidence"
        )
        system_errors = sum(1 for r in rows if r["http_status"] >= 500 or r["status"] == "error")
        total = answered + partial + insufficient
        daily = {}
        for row in rows:
            if row["http_status"] >= 500 or row["status"] not in {"answered","partial","insufficient_evidence"}:
                continue
            point = daily.setdefault(row["created_day"], {"day":row["created_day"],"guest":0,"staff":0})
            point["guest" if row["channel"]=="public" else "staff"] += 1
        return {
            "daily": [daily[key] for key in sorted(daily)],
            "timezone": "UTC+7",
            "measurement_status": "measured" if total > 0 else "Chưa đo",
            "total_queries": total,
            "answered": answered,
            "partial": partial,
            "insufficient_evidence": insufficient,
            "insufficient_rate": round(insufficient / total, 4) if total > 0 else None,
            "system_errors": system_errors,
            "services": {
                "database": "ok",
                "storage": "ok" if store is not None else "disabled",
            },
        }

    @routes.get("/evaluations")
    def evaluations(request: Request, filters: Annotated[EvalQuery, Query()]):
        with session(request) as (s, member):
            _require_admin(s, member, filters.kb_id)
            sql = """SELECT run_id, kb_id, config_name, group_name, sample_count, score, measured_at
                     FROM evaluation_runs WHERE tenant=?"""
            params: list = [member["tenant"]]
            if filters.kb_id:
                sql += " AND kb_id=?"
                params.append(filters.kb_id)
            rows = s.all(sql + " ORDER BY measured_at DESC, run_id", tuple(params))
        items = [dict(r) for r in rows]
        return {
            "measurement_status": "measured" if items else "Chưa đo",
            "items": items,
        }

    return routes
