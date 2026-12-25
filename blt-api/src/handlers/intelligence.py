"""Public threat intelligence trends handler for BLT API."""

import logging
from typing import Any, Dict, List, Tuple

from libs.db import get_db_safe
from utils import convert_d1_results, convert_single_d1_result, error_response, json_response

logger = logging.getLogger(__name__)

_WINDOW_DAYS: Dict[str, int] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
}
_DEFAULT_WINDOW = "30d"
_DEFAULT_LIMIT = 10
_MAX_LIMIT = 20


def _parse_window(query_params: Dict[str, str]) -> Tuple[str, int]:
    raw = str(query_params.get("window", _DEFAULT_WINDOW)).strip().lower()
    if not raw:
        raw = _DEFAULT_WINDOW
    if raw not in _WINDOW_DAYS:
        raise ValueError("Invalid window parameter. Expected one of: 7d, 30d, 90d")
    return raw, _WINDOW_DAYS[raw]


def _parse_limit(query_params: Dict[str, str]) -> int:
    raw = query_params.get("limit")
    if raw is None or str(raw).strip() == "":
        return _DEFAULT_LIMIT
    if isinstance(raw, bool):
        raise ValueError("Invalid limit parameter. Expected an integer between 1 and 20")
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid limit parameter. Expected an integer between 1 and 20") from exc
    if value < 1 or value > _MAX_LIMIT:
        raise ValueError("Invalid limit parameter. Expected an integer between 1 and 20")
    return value


async def _query_rows(db: Any, sql: str, *params: Any) -> List[Dict[str, Any]]:
    result = await db.prepare(sql).bind(*params).all()
    raw_rows = getattr(result, "results", result)
    return convert_d1_results(raw_rows)


async def handle_intelligence(
    request: Any,
    env: Any,
    path_params: Dict[str, str],
    query_params: Dict[str, str],
    path: str,
) -> Any:
    """Return aggregated, non-PII public threat intelligence trends."""
    method = str(getattr(request, "method", "GET")).upper()
    if method != "GET":
        return error_response("Method Not Allowed", status=405, headers={"Allow": "GET"})

    params = query_params or {}
    try:
        window, days = _parse_window(params)
        limit = _parse_limit(params)
    except ValueError as exc:
        return error_response(str(exc), status=400)

    cutoff = f"-{days} days"

    try:
        db = await get_db_safe(env)

        summary_result = await db.prepare(
            "SELECT "
            "COUNT(*) AS total_public_bugs, "
            "COALESCE(SUM(CASE WHEN b.created >= datetime('now', ?) THEN 1 ELSE 0 END), 0) AS recent_reports, "
            "COALESCE(SUM(CASE WHEN COALESCE(b.verified, 0) = 1 THEN 1 ELSE 0 END), 0) AS verified_bugs, "
            "COALESCE(SUM(CASE WHEN b.cve_id IS NOT NULL AND TRIM(b.cve_id) != '' THEN 1 ELSE 0 END), 0) AS cve_tagged_bugs, "
            "COUNT(DISTINCT CASE WHEN b.domain IS NOT NULL THEN b.domain END) AS affected_domains "
            "FROM bugs b "
            "WHERE COALESCE(b.is_hidden, 0) = 0"
        ).bind(cutoff).first()
        summary_row = await convert_single_d1_result(summary_result) or {}

        status_rows = await _query_rows(
            db,
            "SELECT COALESCE(NULLIF(TRIM(b.status), ''), 'unknown') AS status, COUNT(*) AS count "
            "FROM bugs b "
            "WHERE COALESCE(b.is_hidden, 0) = 0 AND b.created >= datetime('now', ?) "
            "GROUP BY COALESCE(NULLIF(TRIM(b.status), ''), 'unknown') "
            "ORDER BY count DESC, status ASC "
            "LIMIT ?",
            cutoff,
            limit,
        )

        domain_rows = await _query_rows(
            db,
            "SELECT d.id, d.name, d.url, COUNT(b.id) AS report_count, "
            "COALESCE(SUM(CASE WHEN COALESCE(b.verified, 0) = 1 THEN 1 ELSE 0 END), 0) AS verified_count "
            "FROM bugs b "
            "INNER JOIN domains d ON b.domain = d.id "
            "WHERE COALESCE(b.is_hidden, 0) = 0 AND COALESCE(d.is_active, 1) = 1 "
            "AND b.created >= datetime('now', ?) "
            "GROUP BY d.id, d.name, d.url "
            "ORDER BY report_count DESC, d.id ASC "
            "LIMIT ?",
            cutoff,
            limit,
        )

        cve_rows = await _query_rows(
            db,
            "SELECT b.id, b.cve_id, b.cve_score, b.status, b.created, d.name AS domain_name "
            "FROM bugs b "
            "LEFT JOIN domains d ON b.domain = d.id "
            "WHERE COALESCE(b.is_hidden, 0) = 0 "
            "AND b.cve_id IS NOT NULL AND TRIM(b.cve_id) != '' "
            "AND b.created >= datetime('now', ?) "
            "ORDER BY b.created DESC, b.id DESC "
            "LIMIT ?",
            cutoff,
            limit,
        )

        daily_rows = await _query_rows(
            db,
            "SELECT SUBSTR(b.created, 1, 10) AS date, COUNT(*) AS count "
            "FROM bugs b "
            "WHERE COALESCE(b.is_hidden, 0) = 0 AND b.created IS NOT NULL "
            "AND b.created >= datetime('now', ?) "
            "GROUP BY SUBSTR(b.created, 1, 10) "
            "ORDER BY date ASC "
            "LIMIT ?",
            cutoff,
            days,
        )

        payload = {
            "success": True,
            "data": {
                "window": window,
                "window_days": days,
                "limit": limit,
                "summary": {
                    "total_public_bugs": int(summary_row.get("total_public_bugs", 0) or 0),
                    "recent_reports": int(summary_row.get("recent_reports", 0) or 0),
                    "verified_bugs": int(summary_row.get("verified_bugs", 0) or 0),
                    "cve_tagged_bugs": int(summary_row.get("cve_tagged_bugs", 0) or 0),
                    "affected_domains": int(summary_row.get("affected_domains", 0) or 0),
                },
                "by_status": [
                    {"status": row.get("status", "unknown"), "count": int(row.get("count", 0) or 0)}
                    for row in status_rows
                ],
                "top_domains": [
                    {
                        "id": row.get("id"),
                        "name": row.get("name"),
                        "url": row.get("url"),
                        "report_count": int(row.get("report_count", 0) or 0),
                        "verified_count": int(row.get("verified_count", 0) or 0),
                    }
                    for row in domain_rows
                ],
                "recent_cves": [
                    {
                        "id": row.get("id"),
                        "cve_id": row.get("cve_id"),
                        "cve_score": row.get("cve_score"),
                        "status": row.get("status"),
                        "domain_name": row.get("domain_name"),
                        "created": row.get("created"),
                    }
                    for row in cve_rows
                ],
                "daily_trends": [
                    {"date": row.get("date"), "count": int(row.get("count", 0) or 0)}
                    for row in daily_rows
                ],
            },
        }
        return json_response(payload, headers={"Cache-Control": "public, max-age=60"})
    except Exception:
        logger.exception("Error fetching threat intelligence trends")
        return error_response("An internal error occurred", status=500)
