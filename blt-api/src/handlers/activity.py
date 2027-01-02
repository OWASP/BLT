"""Public activity feed handler for the BLT API."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from libs.db import get_db_safe
from utils import convert_d1_results, error_response, json_response

logger = logging.getLogger(__name__)

_DEFAULT_LIMIT = 20
_MAX_LIMIT = 50

# Mapping from activity category to (singular_item_type, sql_query).
_ACTIVITY_SOURCES: Dict[str, Tuple[str, str]] = {
    "bugs": (
        "bug",
        "SELECT id, url, description, status, created FROM bugs "
        "WHERE COALESCE(is_hidden, 0) = 0 "
        "ORDER BY created DESC LIMIT ?",
    ),
    "hunts": (
        "hunt",
        "SELECT id, title, description, starts_at, ends_at, created FROM hunts "
        "WHERE is_active = 1 "
        "ORDER BY created DESC LIMIT ?",
    ),
    "projects": (
        "project",
        "SELECT id, organization_id, name, description, status, created FROM projects "
        "WHERE COALESCE(status, 'active') = 'active' "
        "ORDER BY created DESC LIMIT ?",
    ),
    "organizations": (
        "organization",
        "SELECT id, name, slug, tagline, url, created FROM organization "
        "WHERE is_active = 1 "
        "ORDER BY created DESC LIMIT ?",
    ),
}


def _sort_key(entry: Dict[str, Any]) -> Tuple[float, str]:
    """Parse ISO/SQLite timestamps into a UTC epoch key with string fallback."""
    raw = str(entry.get("created") or "").strip()
    if not raw:
        return (0.0, "")
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (dt.timestamp(), raw)
    except ValueError:
        return (0.0, raw)


def _parse_limit(raw_limit: Any) -> Tuple[int | None, str | None]:
    """Validate optional activity feed limit (1..50, default 20)."""
    if raw_limit is None or raw_limit == "":
        return _DEFAULT_LIMIT, None
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return None, "Query parameter 'limit' must be an integer"
    if limit < 1 or limit > _MAX_LIMIT:
        return None, f"Query parameter 'limit' must be between 1 and {_MAX_LIMIT}"
    return limit, None


def _parse_types(raw_types: Any) -> Tuple[List[str] | None, str | None]:
    """Validate optional comma-separated activity types filter."""
    if raw_types is None or str(raw_types).strip() == "":
        return list(_ACTIVITY_SOURCES.keys()), None

    requested = [
        item.strip().lower() for item in str(raw_types).split(",") if item.strip()
    ]
    if not requested:
        return None, "Query parameter 'types' must include at least one valid type"

    invalid = [item for item in requested if item not in _ACTIVITY_SOURCES]
    if invalid:
        allowed = ", ".join(_ACTIVITY_SOURCES.keys())
        return (
            None,
            f"Unsupported activity type(s): {', '.join(invalid)}. Allowed: {allowed}",
        )

    return list(dict.fromkeys(requested)), None


async def handle_activity(
    request: Any,
    env: Any,
    path_params: Dict[str, str],
    query_params: Dict[str, str],
    path: str,
) -> Any:
    """
    Handle public activity feed requests ordered chronologically (newest first).

    Endpoints:
        GET /activity?types=bugs,hunts,projects,organizations&limit=20
        GET /v2/activity?types=bugs,hunts,projects,organizations&limit=20

    The `/v2/activity` route intentionally shares this handler and its base
    `ROUTE_METADATA` entry via `_add_v2_route`.
    """
    selected_types, types_err = _parse_types(query_params.get("types"))
    if types_err or selected_types is None:
        return error_response(types_err or "Invalid 'types' parameter", status=400)

    limit, limit_err = _parse_limit(query_params.get("limit"))
    if limit_err or limit is None:
        return error_response(limit_err or "Invalid 'limit' parameter", status=400)

    try:
        db = await get_db_safe(env)
    except Exception:
        logger.exception("Database connection failed in handle_activity")
        return error_response("Database connection error", status=503)

    items: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}

    try:
        for category in selected_types:
            item_type, sql = _ACTIVITY_SOURCES[category]
            raw_res = await db.prepare(sql).bind(limit).all()
            rows = convert_d1_results(
                raw_res.results if hasattr(raw_res, "results") else []
            )
            for row in rows:
                items.append(
                    {
                        "type": item_type,
                        "created": row.get("created"),
                        "data": row,
                    }
                )

        items.sort(key=_sort_key, reverse=True)
        sliced = items[:limit]

        for category in selected_types:
            item_type = _ACTIVITY_SOURCES[category][0]
            counts[category] = sum(1 for entry in sliced if entry["type"] == item_type)

        return json_response(
            {
                "success": True,
                "types": selected_types,
                "limit": limit,
                "returned": len(sliced),
                "counts": counts,
                "data": sliced,
            }
        )
    except Exception:
        logger.exception("Error fetching public activity feed")
        return error_response("Failed to fetch activity feed", status=500)
