"""
Bugs handler for the BLT API.
"""

from typing import Any, Dict
from utils import error_response, json_response, parse_pagination_params, parse_json_body, convert_d1_results
from libs.db import get_db_safe
from libs.db_errors import database_error_response
from libs.auth_context import get_authenticated_user_id
from libs.jwt_utils import decode_jwt
from models import Bug, User, UserBugUpvote, UserBugFlag
from workers import Response
from libs.api_key import require_scope, SCOPE_WRITE_BUGS
import logging
from libs.rate_limit import get_client_ip, is_rate_limited

BUG_RATE_LIMIT: Dict[str, list] = {}
_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 10

# Upvote and flag changes, counted together per signed-in user.
REACTION_RATE_LIMIT: Dict[str, list] = {}
_REACTION_MAX_REQUESTS = 30


_REPORTER_FIELDS = {
    "title", "description", "markdown_description", "steps_to_reproduce",
    "severity", "bug_type", "github_url", "label",
}

_PRIVILEGED_FIELDS = {
    "verified", "score", "status", "cve_id",
    "cve_score", "closed_by", "closed_date", "is_hidden",
}

_UPDATABLE_FIELDS = _REPORTER_FIELDS | _PRIVILEGED_FIELDS

_VALID_STATUSES = {"open", "closed", "in-progress", "reviewing"}

# Stored for abuse handling only; never returned by the API (GET /bugs/{id} is public).
_PRIVATE_FIELDS = ("reporter_ip_address",)

# D1 can't bind integers from 2**53 - 1 up: they reach it as a BigInt, which it rejects.
_MAX_BUG_ID = 2**53 - 2

# Per-user reactions on a bug: path suffix -> (model, state key, count key).
_REACTIONS = {
    "upvote": (UserBugUpvote, "upvoted", "upvotes"),
    "flag": (UserBugFlag, "flagged", "flags"),
}


def _without_private_fields(bug: Dict[str, Any]) -> Dict[str, Any]:
    for field in _PRIVATE_FIELDS:
        bug.pop(field, None)
    return bug


def _get_header(request: Any, name: str) -> str:
    """Safely read a request header in Workers and tests."""
    headers = getattr(request, "headers", None)
    if headers and hasattr(headers, "get"):
        value = headers.get(name)
        return str(value) if value is not None else ""
    return ""

async def handle_bugs(
    request: Any,
    env: Any,
    path_params: Dict[str, str],
    query_params: Dict[str, str],
    path: str
) -> Any:
    """
    Handle all bug-related API requests with full CRUD operations.
    
    Endpoints:
        GET /bugs - List bugs with pagination and optional filters (status, domain, verified)
        GET /bugs/{id} - Get detailed bug info with screenshots and tags
        POST /bugs - Create a new bug report (requires url and description)
        PATCH /bugs/{id} - Update a bug (auth required; owner can edit content, staff can edit privileged fields)
        POST/DELETE /bugs/{id}/upvote - Add or remove the signed-in user's upvote
        POST/DELETE /bugs/{id}/flag - Add or remove the signed-in user's flag
        GET /bugs/search - Search bugs by URL or description text (requires 'q' param)
    
    Query parameters for listing:
        - page: Page number (default: 1)
        - per_page: Items per page (default: 20, max: 100)
        - status: Filter by bug status (e.g., 'open', 'closed')
        - domain: Filter by domain ID
        - verified: Filter by verification status ('true'/'false')
    
    Search parameters:
        - q: Search query string (required for /bugs/search)
        - limit: Max results (default: 10, max: 100)
    
    Returns:
        JSON response with bug data, pagination info, or error on failure.
        Single bug requests include nested screenshots and tags arrays.
    """
    method = str(request.method).upper()
    logger = logging.getLogger(__name__)
    try: 
        db = await get_db_safe(env)  
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}")
        return error_response(f"Database connection error: {str(e)}", status=500)

    client_ip = get_client_ip(request)
    
    if path.endswith("/search"):
        query = query_params.get("q", "")
        if not query:
            return error_response("Search query 'q' is required", status=400)
        
        limit = query_params.get("limit", "10")
        try:
            limit_int = min(max(int(limit), 1), 100)
        except ValueError:
            limit_int = 10
        
        search_result = await db.prepare('''
            SELECT 
                b.id,
                b.url,
                b.title,
                b.severity,
                b.bug_type,
                b.description,
                b.status,   
                b.verified,
                b.score,
                b.views,    
                b.created,
                b.modified,
                b.is_hidden,
                b.rewarded, 
                b.cve_id,
                b.cve_score,    
                b.domain,
                d.name as domain_name,
                d.url as domain_url 
            FROM bugs b   
            LEFT JOIN domains d ON b.domain = d.id
            WHERE b.url LIKE ? OR b.description LIKE ? OR b.title LIKE ?
            ORDER BY b.created DESC
            LIMIT ? OFFSET 0
        ''').bind(f"%{query}%", f"%{query}%", f"%{query}%", limit_int).all()
        
        response_data = convert_d1_results(search_result.results if hasattr(search_result, 'results') else [])
        return Response.json({
            "success": True,
            "query": query,
            "data": response_data
        })
    
    # Upvote or flag a bug (must be checked before DELETE /bugs/{id}).
    # The endswith check keeps GET /bugs/upvote (id "upvote") from being treated as a reaction.
    reaction = path.rsplit("/", 1)[-1]
    if "id" in path_params and reaction in _REACTIONS and path.endswith(f"/{path_params['id']}/{reaction}"):
        if method not in ("POST", "DELETE"):
            return error_response("Method Not Allowed", status=405, headers={"Allow": "POST, DELETE"})
        return await set_bug_reaction(db, request, env, path_params["id"], reaction, method == "POST", logger)

    # Update bug (must be checked before GET /bugs/{id})
    if method == "PATCH" and "id" in path_params:
        return await update_bug(db, request, env, path_params["id"], logger)

    # Delete bug
    if method == "DELETE" and "id" in path_params:
        return await delete_bug(db, request, env, path_params["id"], logger)

    # Get specific bug
    if "id" in path_params:
        try:
            bug_id = int(path_params["id"])
        except ValueError:
            logger.warning(f"Invalid bug id format: {path_params['id']}")
            return error_response("Invalid bug id format", status=400)

        bug_query = db.prepare('''
            SELECT 
                b.id,
                b.url,
                b.title,
                b.severity,
                b.bug_type,
                b.steps_to_reproduce,
                b.description,
                b.markdown_description,
                b.label,
                b.views,
                b.verified,
                b.score,
                b.status,
                b.user_agent,
                b.ocr,
                b.screenshot,
                b.closed_date,
                b.github_url,
                b.created,
                b.modified,
                b.is_hidden,
                b.rewarded,
                b.cve_id,
                b.cve_score,
                b.hunt,
                b.domain,
                b.user,
                b.closed_by,
                d.id as domain_id,
                d.name as domain_name,
                d.url as domain_url,
                d.logo as domain_logo,
                (SELECT COUNT(*) FROM user_bug_upvotes WHERE bug_id = b.id) AS upvotes,
                (SELECT COUNT(*) FROM user_bug_flags WHERE bug_id = b.id) AS flags
            FROM bugs b
            LEFT JOIN domains d ON b.domain = d.id
            WHERE b.id = ?
        ''').bind(bug_id)
        try:
            result = await bug_query.first()
        except Exception as e:
            # A missing table (such as user_bug_upvotes) is a 503, not a raw database error.
            db_error = database_error_response(e)
            if db_error is None:
                raise
            logger.error(f"Error fetching bug: {e}")
            return db_error
        
        # Convert JsProxy result directly to Python dict
        if result and hasattr(result, 'to_py'):
            bug_data = result.to_py()
        elif result and isinstance(result, dict):
            bug_data = dict(result)
        else:
            bug_data = None
        
        if not bug_data:
            return error_response("Bug not found", status=404)
        _without_private_fields(bug_data)
        
        # Get screenshots for this bug
        screenshots_result = await db.prepare('''
            SELECT id, image, created
            FROM bug_screenshots
            WHERE bug = ?
            ORDER BY created DESC
        ''').bind(bug_id).all()
        
        # Get tags for this bug
        tags_result = await db.prepare('''
            SELECT t.id, t.name
            FROM bug_tags bt
            JOIN tags t ON bt.tag_id = t.id
            WHERE bt.bug_id = ?
            ORDER BY t.name
        ''').bind(bug_id).all()
        
        # Convert results
        screenshots_data = convert_d1_results(screenshots_result.results if hasattr(screenshots_result, 'results') else [])
        tags_data = convert_d1_results(tags_result.results if hasattr(tags_result, 'results') else [])
        
        # Add screenshots and tags to bug data
        bug_data['screenshots'] = screenshots_data
        bug_data['tags'] = tags_data
        
        return Response.json({
            "success": True,
            "data": bug_data
        })
    
    # Create bug
    if method == "POST":
        if is_rate_limited(client_ip, BUG_RATE_LIMIT, _RATE_LIMIT_WINDOW_SECONDS, _RATE_LIMIT_MAX_REQUESTS):
            return error_response("Too many requests. Please try again later.", status=429)
        err = require_scope(request, SCOPE_WRITE_BUGS)
        if err:
            return err
        
        body = await parse_json_body(request)
        
        if not body:
            return error_response("Request body is required", status=400)
        
        # Validate required fields
        required_fields = ["url", "description"]
        missing_fields = [f for f in required_fields if f not in body]
        
        if missing_fields:
            return error_response(
                f"Missing required fields: {', '.join(missing_fields)}",
                status=400
            )
        

        # Positive allowlist: only copy keys clients are allowed to write.
        # score, cve_id and cve_score are staff-set triage fields (score feeds the
        # leaderboards), so a reporter can't set them here either; see _PRIVILEGED_FIELDS.
        client_writable_fields = {
            "url",
            "description",
            "markdown_description",
            "label",
            "user_agent",
            "ocr",
            "screenshot",
            "github_url",
            "hunt",
            "domain",
            "title",
            "severity",
            "bug_type",
            "steps_to_reproduce",
        }

        forbidden = sorted(set(body.keys()) - client_writable_fields)
        if forbidden:
            return error_response(
                "The following fields are not allowed: " + ", ".join(forbidden),
                status=400,
            )

        sanitized_body = {k: v for k, v in body.items() if k in client_writable_fields}

        url = sanitized_body.get("url")

        if not isinstance(url, str):
            return error_response("URL must be a string", status=400)

        url = url.strip()
        if not url:
            return error_response("URL is required", status=400)
        
        
        # Validate URL length
        if len(url) > 200:
            return error_response("URL must be 200 characters or less", status=400)

        # Validate URL format and protocol
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https"):
                return error_response(
                    "URL must use http or https protocol",
                    status=400
                )
            if not parsed.netloc:
                return error_response(
                    "URL must include a valid domain",
                    status=400
                )
        except Exception:
            return error_response("Invalid URL format", status=400)
        
        # Validate description
        description = sanitized_body.get("description")
        
        if not isinstance(description, str):
            return error_response("Description must be a string", status=400)
        
        description = description.strip()
        if not description:
            return error_response("Description is required", status=400)
        
        try:
            # Use a trusted edge header when available; never accept this from JSON body.
            reporter_ip = None
            if hasattr(request, "headers") and request.headers:
                try:
                    reporter_ip = request.headers.get("CF-Connecting-IP")
                except Exception:
                    reporter_ip = None

            # Server-side identity (if an auth layer attaches one to request).
            user_id = None
            if hasattr(request, "user_id"):
                user_id = getattr(request, "user_id")
            elif hasattr(request, "user"):
                request_user = getattr(request, "user")
                if isinstance(request_user, dict):
                    user_id = request_user.get("id")
                else:
                    user_id = getattr(request_user, "id", None)

            # Dynamically build the insert query to avoid passing None (which Pyodide maps to undefined and crashes D1).
            insert_fields = {
                "url": url,
                "description": description,
                "views": 0,
                "verified": 0,
                "status": "open",
                "is_hidden": 0,
                "rewarded": 0,
            }

            if "markdown_description" in sanitized_body and sanitized_body["markdown_description"] is not None:
                insert_fields["markdown_description"] = sanitized_body["markdown_description"]
            if "label" in sanitized_body and sanitized_body["label"] is not None:
                insert_fields["label"] = sanitized_body["label"]
            if "user_agent" in sanitized_body and sanitized_body["user_agent"] is not None:
                insert_fields["user_agent"] = sanitized_body["user_agent"]
            if "ocr" in sanitized_body and sanitized_body["ocr"] is not None:
                insert_fields["ocr"] = sanitized_body["ocr"]
            if "screenshot" in sanitized_body and sanitized_body["screenshot"] is not None:
                insert_fields["screenshot"] = sanitized_body["screenshot"]
            if "github_url" in sanitized_body and sanitized_body["github_url"] is not None:
                insert_fields["github_url"] = sanitized_body["github_url"]
            if reporter_ip is not None:
                insert_fields["reporter_ip_address"] = reporter_ip
            if "hunt" in sanitized_body and sanitized_body["hunt"] is not None:
                insert_fields["hunt"] = sanitized_body["hunt"]
            if "domain" in sanitized_body and sanitized_body["domain"] is not None:
                insert_fields["domain"] = sanitized_body["domain"]
            if "title" in sanitized_body and sanitized_body["title"] is not None:
                insert_fields["title"] = sanitized_body["title"]
            if "severity" in sanitized_body and sanitized_body["severity"] is not None:
                insert_fields["severity"] = sanitized_body["severity"]
            if "bug_type" in sanitized_body and sanitized_body["bug_type"] is not None:
                insert_fields["bug_type"] = sanitized_body["bug_type"]
            if "steps_to_reproduce" in sanitized_body and sanitized_body["steps_to_reproduce"] is not None:
                insert_fields["steps_to_reproduce"] = sanitized_body["steps_to_reproduce"]
            if user_id is not None:
                insert_fields["user"] = user_id

            columns = ", ".join(insert_fields.keys())
            placeholders = ", ".join(["?"] * len(insert_fields))
            values = list(insert_fields.values())

            # Insert the new bug
            result = await db.prepare(f'''
                INSERT INTO bugs ({columns}) VALUES ({placeholders})
            ''').bind(*values).run()
            
            # Get the last inserted row ID
            last_id_result = await db.prepare(
                'SELECT last_insert_rowid() as id'
            ).first()
            
            if last_id_result:
                if hasattr(last_id_result, 'to_py'):
                    last_id = last_id_result.to_py().get('id')
                elif hasattr(last_id_result, 'id'):
                    last_id = last_id_result.id
                elif isinstance(last_id_result, dict):
                    last_id = last_id_result.get('id')
                else:
                    last_id = None
            else:
                last_id = None
            
            # Fetch the created bug
            if last_id:
                created_bug = await db.prepare(
                    'SELECT * FROM bugs WHERE id = ?'
                ).bind(last_id).first()
                
                # Convert JsProxy result directly to Python dict
                if created_bug and hasattr(created_bug, 'to_py'):
                    bug_data = created_bug.to_py()
                elif created_bug and isinstance(created_bug, dict):
                    bug_data = dict(created_bug)
                else:
                    bug_data = {"id": last_id}
                
                return Response.json({
                    "success": True,
                    "message": "Bug created successfully",
                    "data": _without_private_fields(bug_data)
                }, status=201)
            else:
                return Response.json({
                    "success": True,
                    "message": "Bug created successfully"
                }, status=201)
                
        except Exception as e:
            logger.error(f"Error creating bug: {str(e)}")
            return error_response(f"Failed to create bug: {str(e)}", status=500)

    # List bugs with pagination
    page, per_page = parse_pagination_params(query_params)

    try:
        # Build ORM queryset for counting (safe parameterized filters)
        count_qs = Bug.objects(db)

        # Build WHERE conditions for the JOIN list query simultaneously.
        # Field names here are hardcoded constants (not from user input), so
        # they are safe to embed in SQL.  Values come from query_params and
        # are always passed as bound parameters.
        where_conditions = []
        where_params = []

        status = query_params.get("status")
        if status:
            count_qs = count_qs.filter(status=status)
            where_conditions.append("b.status = ?")
            where_params.append(status)

        domain = query_params.get("domain")
        if domain and domain.isdigit():
            count_qs = count_qs.filter(domain=int(domain))
            where_conditions.append("b.domain = ?")
            where_params.append(int(domain))

        verified = query_params.get("verified")
        if verified:
            verified_int = 1 if verified.lower() == "true" else 0
            count_qs = count_qs.filter(verified=verified_int)
            where_conditions.append("b.verified = ?")
            where_params.append(verified_int)

        total = await count_qs.count()

        where_sql = (" WHERE " + " AND ".join(where_conditions)) if where_conditions else ""

        list_query = f'''
            SELECT
                b.id,
                b.url,
                b.title,
                b.severity,
                b.bug_type,
                b.description,
                b.status,
                b.verified,
                b.score,
                b.views,
                b.created,
                b.modified,
                b.is_hidden,
                b.rewarded,
                b.cve_id,
                b.cve_score,
                b.domain,
                d.name as domain_name,
                d.url as domain_url
            FROM bugs b
            LEFT JOIN domains d ON b.domain = d.id
            {where_sql}
            ORDER BY b.created DESC
            LIMIT ? OFFSET ?
        '''

        result = await db.prepare(list_query).bind(
            *where_params, per_page, (page - 1) * per_page
        ).all()

        data = convert_d1_results(result.results if hasattr(result, 'results') else [])

        return Response.json({
            "success": True,
            "data": data,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "count": len(data),
                "total": total,
                "total_pages": (total + per_page - 1) // per_page if total > 0 else 0
            }
        })
    except Exception as e:
        logger.error(f"Error fetching bugs: {str(e)}")
        return error_response(f"Failed to fetch bugs: {str(e)}", status=500)


async def update_bug(db: Any, request: Any, env: Any, bug_id_str: str, logger: Any) -> Any:
    """Update a bug. Requires JWT Bearer token. Owner can edit report content; staff can edit privileged fields (verified, score, status, cve_id, cve_score, closed_by, closed_date, is_hidden). API key auth not yet supported for PATCH."""
    try:
        if not bug_id_str.isdigit():
            return error_response("Invalid bug ID", status=400)
        bug_id = int(bug_id_str)
        
        auth_header = _get_header(request, "Authorization")
        if not auth_header or not auth_header[:7].lower() == "bearer ":
            return error_response("Authentication required", status=401)
        token = auth_header[7:].strip()
        if not token:
            return error_response("Authentication required", status=401)

        payload = decode_jwt(token, env.JWT_SECRET)
        if not payload or not payload.get("user_id"):
            return error_response("Invalid or expired token", status=401)

        try:
            user_id = int(payload["user_id"])
        except (ValueError, TypeError):
            return error_response("Invalid or expired token", status=401)

        bug = await Bug.objects(db).get(id=bug_id)
        if not bug:
            return error_response("Bug not found", status=404)

        body = await parse_json_body(request)
        if not body:
            return error_response("Request body is required", status=400)
        if not isinstance(body, dict):
            return error_response("Request body must be a JSON object", status=400)

        current_user = (
            await User.objects(db)
            .filter(id=user_id)
            .values("is_active", "is_staff", "is_superuser")
            .first()
        )
        is_staff = bool(
            current_user
            and current_user.get("is_active", 1)
            and (current_user.get("is_staff") or current_user.get("is_superuser"))
        )
        is_owner = bug.get("user") is not None and bug["user"] == user_id

        if not is_owner and not is_staff:
            return error_response("You can only update your own bugs", status=403)
        if not is_staff and any(field in _PRIVILEGED_FIELDS for field in body):
            return error_response("Only staff can update privileged fields", status=403)

        updates = {}
        for field in body:
            if field not in _UPDATABLE_FIELDS:
                continue

            value = body[field]

            if field == "status":
                if not isinstance(value, str) or value not in _VALID_STATUSES:
                    return error_response(
                        f"Invalid status. Must be one of: {', '.join(sorted(_VALID_STATUSES))}",
                        status=400,
                    )
                updates["status"] = value

            elif field in ("verified", "is_hidden"):
                if not isinstance(value, bool):
                    return error_response(f"{field} must be a boolean", status=400)
                updates[field] = 1 if value else 0

            elif field in ("score", "closed_by", "label"):
                if isinstance(value, bool) or not isinstance(value, int):
                    return error_response(f"{field} must be an integer", status=400)
                updates[field] = value

            elif field in ("markdown_description", "description", "github_url", "cve_id", "cve_score", "closed_date", "title", "severity", "bug_type", "steps_to_reproduce"):
                if value is not None and not isinstance(value, str):
                    return error_response(f"{field} must be a string or null", status=400)
                updates[field] = value

        if not updates:
            return error_response("No valid fields to update", status=400)

        await Bug.objects(db).filter(id=bug_id).update(**updates)

        updated_bug = _without_private_fields(await Bug.objects(db).get(id=bug_id))

        return Response.json({
            "success": True,
            "message": "Bug updated successfully",
            "data": updated_bug,
        })
    except Exception as e:
        logger.error(f"Error updating bug: {str(e)}")
        return error_response("Internal server error", status=500)


async def delete_bug(db: Any, request: Any, env: Any, bug_id_str: str, logger: Any) -> Any:
    """Soft delete a bug. Requires JWT authentication. Only the bug owner can delete."""
    try:
        if not bug_id_str.isdigit():
            return error_response("Invalid bug ID", status=400)
        bug_id = int(bug_id_str)

        auth_header = _get_header(request, "Authorization")
        if not auth_header or not auth_header[:7].lower() == "bearer ":
            return error_response("Authentication required", status=401)
        token = auth_header[7:].strip()
        if not token:
            return error_response("Authentication required", status=401)

        payload = decode_jwt(token, env.JWT_SECRET)
        if not payload or not payload.get("user_id"):
            return error_response("Invalid or expired token", status=401)

        try:
            user_id = int(payload["user_id"])
        except (ValueError, TypeError):
            return error_response("Invalid or expired token", status=401)

        bug = await Bug.objects(db).get(id=bug_id)
        if not bug:
            return error_response("Bug not found", status=404)

        if bug.get("user") is None or bug["user"] != user_id:
            return error_response("You can only delete your own bugs", status=403)

        await Bug.objects(db).filter(id=bug_id).update(is_hidden=1)

        return Response.json({
            "success": True,
            "message": "Bug deleted successfully",
        })
    except Exception as e:
        logger.error(f"Error deleting bug: {str(e)}")
        return error_response("Internal server error", status=500)


async def set_bug_reaction(
    db: Any, request: Any, env: Any, bug_id_str: str, reaction: str, add: bool, logger: Any
) -> Any:
    """Add (POST) or remove (DELETE) the signed-in user's upvote or flag on a bug.

    Requires a JWT Bearer token for an active user, plus the write:bugs scope when a scoped
    API key is used. Hidden bugs return 404 like unknown ones. Each user has at most one
    upvote and one flag per bug, so repeating either call changes nothing. Returns the user's
    new state and the bug's count, with 201 when POST adds a new one and 200 otherwise.
    A user who makes too many changes in a minute gets 429.
    """
    model, state_key, count_key = _REACTIONS[reaction]
    err = require_scope(request, SCOPE_WRITE_BUGS)
    if err:
        return err
    try:
        if not (bug_id_str.isascii() and bug_id_str.isdigit()):
            return error_response("Invalid bug ID", status=400)
        # Check the length first: int() refuses strings of thousands of digits.
        digits = bug_id_str.lstrip("0")
        if len(digits) > len(str(_MAX_BUG_ID)) or not 1 <= int(digits or 0) <= _MAX_BUG_ID:
            return error_response("Invalid bug ID", status=400)
        bug_id = int(digits)

        user_id = get_authenticated_user_id(request, env)
        if user_id is None:
            return error_response("Authentication required", status=401)

        if is_rate_limited(
            str(user_id), REACTION_RATE_LIMIT, _RATE_LIMIT_WINDOW_SECONDS, _REACTION_MAX_REQUESTS
        ):
            return error_response("Too many requests. Please try again later.", status=429)

        user = await User.objects(db).filter(id=user_id).values("is_active").first()
        if not user or not user.get("is_active"):
            return error_response("Authentication required", status=401)

        if not await Bug.objects(db).filter(id=bug_id, is_hidden=0).exists():
            return error_response("Bug not found", status=404)

        status = 200
        if add:
            # UNIQUE(user_id, bug_id) keeps it to one per user, even for concurrent requests.
            # RETURNING gives a row only when this call added one, so only that call gets 201.
            inserted = await db.prepare(
                f"INSERT OR IGNORE INTO {model.table_name} (user_id, bug_id) VALUES (?, ?) RETURNING id"
            ).bind(user_id, bug_id).first()
            if inserted:
                status = 201
        else:
            await model.objects(db).filter(user_id=user_id, bug_id=bug_id).delete()

        count = await model.objects(db).filter(bug_id=bug_id).count()

        return json_response({
            "success": True,
            "data": {"bug_id": bug_id, state_key: add, count_key: count},
        }, status=status)
    except Exception as e:
        logger.error(f"Error updating bug {reaction}: {e}")
        return database_error_response(e) or error_response("Internal server error", status=500)
