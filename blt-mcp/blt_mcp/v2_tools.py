"""
Modular Registration of V2 Tools for the OWASP BLT MCP Server.

This module maps the write-operations (POST, PATCH, DELETE) of the OWASP BLT v2 REST API into registered MCP tools,
enabling LLMs to modify data in the BLT system.

Tools Registered:
- `auth_signup`: Creates a new user profile/account.
- `auth_signin`: Logs in a user.
- `create_bug`: Submits a new vulnerability report.
- `update_bug`: Modifies fields (title, description, status) of an existing bug.
- `create_user`: Admin helper tool to create user accounts.
- `create_job` & `update_job` & `record_job_view`: Manages the job board postings.
- `create_hackathon` & `update_hackathon` & `register_hackathon_participant`: Manages hackathons.

Safety / Confirmation Flow:
- Under the MCP specification, all write-operations require an explicit boolean argument `confirmed = True`.
- If a write-tool is called with `confirmed` set to `False` or omitted, it raises a `ValueError` with a clear explanation,
  blocking the operation until the user confirms the action in the client UI.
"""

import logging

from blt_mcp import server_base
from blt_mcp.server_base import mcp, path_segment
from blt_mcp.tools import generate_ai_metadata

logger = logging.getLogger("blt-mcp.v2_tools")


def _client():
    """Return the HTTP client the server creates at startup; it does not exist yet at import time."""
    if server_base.http_client is None:
        raise RuntimeError("HTTP client is not initialized; the server lifespan has not started.")
    return server_base.http_client


@mcp.tool()
async def auth_signup(
    email: str, password: str, username: str, confirmed: bool = False
) -> str:
    """
    Create a new user account.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Signing up user: {username}")
    ai_metadata = generate_ai_metadata("auth_signup")
    payload = {
        "email": email,
        "password": password,
        "username": username,
        "metadata": ai_metadata,
    }
    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post(
            "/v2/auth/signup", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully created account for: {username}"
    except Exception as e:
        logger.error(f"Failed to sign up: {e}")
        raise RuntimeError(f"Failed to sign up: {e}") from e


@mcp.tool()
async def auth_signin(email: str, password: str) -> str:
    """
    Sign in to retrieve a session or authentication token.
    """
    logger.info("Signing in user")
    payload = {"email": email, "password": password}
    try:
        response = await _client().post("/v2/auth/signin", json=payload)
        response.raise_for_status()
        return f"Successfully signed in: {response.text}"
    except Exception as e:
        logger.error(f"Failed to sign in: {e}")
        raise RuntimeError(f"Failed to sign in: {e}") from e


@mcp.tool()
async def create_bug(
    url: str,
    title: str,
    description: str,
    repo_id: str | None = None,
    labels: list[str] | None = None,
    assignee: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Create a new bug report in v2 API.

    Args:
        url: The vulnerable URL being reported.
        title: Title of the bug/vulnerability.
        description: A detailed description of the bug or vulnerability.
        repo_id: Optional ID of the repository.
        labels: Optional list of labels.
        assignee: Optional username of the assignee.
        confirmed: Set to true to confirm execution of this write operation.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Creating v2 bug: {title}")
    ai_metadata = generate_ai_metadata("create_bug")
    payload = {
        "url": url,
        "title": title,
        "description": description,
        "metadata": ai_metadata,
    }
    if repo_id is not None:
        payload["repo_id"] = repo_id
    if labels is not None:
        payload["labels"] = labels
    if assignee is not None:
        payload["assignee"] = assignee

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post("/v2/bugs", json=payload, headers=headers)
        response.raise_for_status()
        return f"Successfully created bug: {title}"
    except Exception as e:
        logger.error(f"Failed to create bug: {e}")
        raise RuntimeError(f"Failed to create bug: {e}") from e


@mcp.tool()
async def update_bug(
    id: str,
    title: str | None = None,
    description: str | None = None,
    status: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Update an existing bug by ID.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Updating v2 bug: {id}")
    ai_metadata = generate_ai_metadata("update_bug")
    payload = {"metadata": ai_metadata}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    if status is not None:
        payload["status"] = status

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().patch(
            f"/v2/bugs/{path_segment(id)}", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully updated bug: {id}"
    except Exception as e:
        logger.error(f"Failed to update bug: {e}")
        raise RuntimeError(f"Failed to update bug: {e}") from e


@mcp.tool()
async def create_user(
    username: str,
    email: str,
    password: str,
    profile_info: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Create a new user.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Creating v2 user: {username}")
    ai_metadata = generate_ai_metadata("create_user")
    payload = {
        "username": username,
        "email": email,
        "password": password,
        "metadata": ai_metadata,
    }
    if profile_info is not None:
        payload["profile_info"] = profile_info

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post("/v2/users", json=payload, headers=headers)
        response.raise_for_status()
        return f"Successfully created user: {username}"
    except Exception as e:
        logger.error(f"Failed to create user: {e}")
        raise RuntimeError(f"Failed to create user: {e}") from e


@mcp.tool()
async def create_job(
    title: str,
    description: str,
    company: str,
    location: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Create a new job posting.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Creating v2 job: {title} at {company}")
    ai_metadata = generate_ai_metadata("create_job")
    payload = {
        "title": title,
        "description": description,
        "company": company,
        "metadata": ai_metadata,
    }
    if location is not None:
        payload["location"] = location

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post("/v2/jobs", json=payload, headers=headers)
        response.raise_for_status()
        return f"Successfully created job: {title}"
    except Exception as e:
        logger.error(f"Failed to create job: {e}")
        raise RuntimeError(f"Failed to create job: {e}") from e


@mcp.tool()
async def update_job(
    id: str,
    title: str | None = None,
    description: str | None = None,
    company: str | None = None,
    location: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Update an existing job posting.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Updating v2 job: {id}")
    ai_metadata = generate_ai_metadata("update_job")
    payload = {"metadata": ai_metadata}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    if company is not None:
        payload["company"] = company
    if location is not None:
        payload["location"] = location

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().patch(
            f"/v2/jobs/{path_segment(id)}", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully updated job: {id}"
    except Exception as e:
        logger.error(f"Failed to update job: {e}")
        raise RuntimeError(f"Failed to update job: {e}") from e


@mcp.tool()
async def record_job_view(id: str, confirmed: bool = False) -> str:
    """
    Record a view for a job.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Recording view for job: {id}")
    ai_metadata = generate_ai_metadata("record_job_view")
    payload = {"metadata": ai_metadata}
    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post(
            f"/v2/jobs/{path_segment(id)}/view", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully recorded view for job: {id}"
    except Exception as e:
        logger.error(f"Failed to record job view: {e}")
        raise RuntimeError(f"Failed to record job view: {e}") from e


@mcp.tool()
async def create_hackathon(
    name: str,
    description: str,
    start_date: str | None = None,
    end_date: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Create a new hackathon.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Creating v2 hackathon: {name}")
    ai_metadata = generate_ai_metadata("create_hackathon")
    payload = {"name": name, "description": description, "metadata": ai_metadata}
    if start_date is not None:
        payload["start_date"] = start_date
    if end_date is not None:
        payload["end_date"] = end_date

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post(
            "/v2/hackathons", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully created hackathon: {name}"
    except Exception as e:
        logger.error(f"Failed to create hackathon: {e}")
        raise RuntimeError(f"Failed to create hackathon: {e}") from e


@mcp.tool()
async def update_hackathon(
    id: str,
    name: str | None = None,
    description: str | None = None,
    confirmed: bool = False,
) -> str:
    """
    Update an existing hackathon.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Updating v2 hackathon: {id}")
    ai_metadata = generate_ai_metadata("update_hackathon")
    payload = {"metadata": ai_metadata}
    if name is not None:
        payload["name"] = name
    if description is not None:
        payload["description"] = description

    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().patch(
            f"/v2/hackathons/{path_segment(id)}", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully updated hackathon: {id}"
    except Exception as e:
        logger.error(f"Failed to update hackathon: {e}")
        raise RuntimeError(f"Failed to update hackathon: {e}") from e


@mcp.tool()
async def register_hackathon_participant(
    id: str, user_id: str, confirmed: bool = False
) -> str:
    """
    Register a participant for a hackathon.
    """
    if not confirmed:
        raise ValueError(
            "Write operation requires confirmation. Please set 'confirmed': true to proceed."
        )

    logger.info(f"Registering user {user_id} for hackathon {id}")
    ai_metadata = generate_ai_metadata("register_hackathon_participant")
    payload = {"user_id": user_id, "metadata": ai_metadata}
    headers = {
        "X-AI-Generated": "true",
        "X-AI-Source": "BLT-MCP",
        "X-AI-Timestamp": ai_metadata["timestamp"],
    }
    try:
        response = await _client().post(
            f"/v2/hackathons/{path_segment(id)}/register", json=payload, headers=headers
        )
        response.raise_for_status()
        return f"Successfully registered participant {user_id} for hackathon: {id}"
    except Exception as e:
        logger.error(f"Failed to register hackathon participant: {e}")
        raise RuntimeError(f"Failed to register hackathon participant: {e}") from e
