"""TickTick Tool - Task management integration for TickTick.

Supports:
- OAuth access tokens (TICKTICK_ACCESS_TOKEN)
- Task CRUD operations (create, list, update, complete, delete)
- Project management (list, create)
- Tag management (list)

API Reference: https://developer.ticktick.com/docs
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

import httpx
from fastmcp import FastMCP

if TYPE_CHECKING:
    from aden_tools.credentials import CredentialStoreAdapter

TICKTICK_API_BASE = "https://api.ticktick.com/api/v2"


class _TickTickClient:
    """Internal client wrapping TickTick API calls."""

    def __init__(self, access_token: str):
        self._token = access_token

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        """Handle TickTick API response."""
        if response.status_code == 401:
            return {"error": "Invalid or expired TickTick access token"}
        elif response.status_code == 403:
            return {"error": "Access forbidden. Check your TickTick API permissions."}
        elif response.status_code == 429:
            return {"error": "TickTick rate limit exceeded. Try again later."}
        elif response.status_code not in (200, 201):
            return {"error": f"TickTick API error: HTTP {response.status_code}"}

        # TickTick returns empty body for some operations
        if not response.content:
            return {"success": True}

        try:
            return response.json()
        except Exception:
            return {"success": True, "raw_response": response.text}

    def get_user_profile(self) -> dict[str, Any]:
        """Get current user profile."""
        response = httpx.get(
            f"{TICKTICK_API_BASE}/user/profile",
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)

    def list_projects(self) -> dict[str, Any]:
        """List all projects."""
        response = httpx.get(
            f"{TICKTICK_API_BASE}/project",
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)

    def get_project_with_tasks(self, project_id: str) -> dict[str, Any]:
        """Get project with all its tasks."""
        response = httpx.get(
            f"{TICKTICK_API_BASE}/project/{project_id}/data",
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)

    def create_project(
        self,
        name: str,
        color: str | None = None,
        is_private: bool = True,
    ) -> dict[str, Any]:
        """Create a new project."""
        body: dict[str, Any] = {
            "name": name,
            "isPrivate": is_private,
        }
        if color:
            body["color"] = color

        response = httpx.post(
            f"{TICKTICK_API_BASE}/project",
            headers=self._headers,
            json=body,
            timeout=30.0,
        )
        return self._handle_response(response)

    def create_task(
        self,
        title: str,
        project_id: str | None = None,
        due_date: str | None = None,
        priority: int = 0,
        tags: list[str] | None = None,
        content: str | None = None,
    ) -> dict[str, Any]:
        """Create a new task."""
        body: dict[str, Any] = {"title": title}

        if project_id:
            body["projectId"] = project_id
        if due_date:
            body["dueDate"] = due_date
        if priority in (0, 1, 2, 3):
            body["priority"] = priority
        if tags:
            body["tags"] = tags
        if content:
            body["content"] = content

        response = httpx.post(
            f"{TICKTICK_API_BASE}/task",
            headers=self._headers,
            json=body,
            timeout=30.0,
        )
        return self._handle_response(response)

    def update_task(
        self,
        task_id: str,
        project_id: str | None = None,
        title: str | None = None,
        due_date: str | None = None,
        priority: int | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Update an existing task."""
        body: dict[str, Any] = {}

        if title is not None:
            body["title"] = title
        if due_date is not None:
            body["dueDate"] = due_date
        if priority is not None and priority in (0, 1, 2, 3):
            body["priority"] = priority
        if content is not None:
            body["content"] = content
        if tags is not None:
            body["tags"] = tags

        # For update, we need the project ID
        endpoint = f"{TICKTICK_API_BASE}/task/{task_id}"
        if project_id:
            endpoint = f"{TICKTICK_API_BASE}/project/{project_id}/task/{task_id}"

        response = httpx.post(
            endpoint,
            headers=self._headers,
            json=body,
            timeout=30.0,
        )
        return self._handle_response(response)

    def complete_task(self, task_id: str, project_id: str | None = None) -> dict[str, Any]:
        """Mark a task as completed."""
        endpoint = f"{TICKTICK_API_BASE}/task/{task_id}/complete"
        if project_id:
            endpoint = f"{TICKTICK_API_BASE}/project/{project_id}/task/{task_id}/complete"

        response = httpx.post(
            endpoint,
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)

    def delete_task(self, task_id: str, project_id: str | None = None) -> dict[str, Any]:
        """Delete a task."""
        endpoint = f"{TICKTICK_API_BASE}/task/{task_id}"
        if project_id:
            endpoint = f"{TICKTICK_API_BASE}/project/{project_id}/task/{task_id}"

        response = httpx.delete(
            endpoint,
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)

    def list_tags(self) -> dict[str, Any]:
        """List all tags."""
        response = httpx.get(
            f"{TICKTICK_API_BASE}/tag",
            headers=self._headers,
            timeout=30.0,
        )
        return self._handle_response(response)


def register_tools(
    mcp: FastMCP,
    credentials: CredentialStoreAdapter | None = None,
) -> None:
    """Register TickTick tools with the MCP server."""

    def _get_token() -> str | None:
        """Get TickTick access token from credential manager or environment."""
        if credentials is not None:
            token = credentials.get("ticktick")
            if token is not None and not isinstance(token, str):
                raise TypeError(
                    f"Expected string from credentials.get('ticktick'), got {type(token).__name__}"
                )
            return token
        return os.getenv("TICKTICK_ACCESS_TOKEN")

    def _get_client() -> _TickTickClient | dict[str, str]:
        """Get a TickTick client, or return an error dict if no credentials."""
        token = _get_token()
        if not token:
            return {
                "error": "TickTick credentials not configured",
                "help": (
                    "Set TICKTICK_ACCESS_TOKEN environment variable or configure via credential store. "
                    "Get your access token from https://ticktick.com/oauth/app"
                ),
            }
        return _TickTickClient(token)

    def _format_task(task: dict[str, Any]) -> dict[str, Any]:
        """Format a task for consistent output."""
        return {
            "id": task.get("id"),
            "title": task.get("title", ""),
            "status": "completed" if task.get("status") == 2 else "active",
            "priority": task.get("priority", 0),
            "due_date": task.get("dueDate"),
            "tags": task.get("tags", []),
            "project_id": task.get("projectId"),
            "content": task.get("content", ""),
            "created_time": task.get("createdTime"),
            "modified_time": task.get("modifiedTime"),
        }

    # ============================================================
    # Task Management Tools
    # ============================================================

    @mcp.tool()
    def ticktick_create_task(
        title: str,
        project_id: str | None = None,
        due_date: str | None = None,
        priority: Literal[0, 1, 2, 3] = 0,
        tags: str | None = None,
        content: str | None = None,
    ) -> dict:
        """
        Create a new task in TickTick.

        Use this tool when you need to track an action item, follow-up task,
        or todo item that needs to be completed.

        Args:
            title: Task title (1-500 characters)
            project_id: Optional project/folder ID to add the task to
            due_date: Optional due date in ISO format (e.g., "2025-01-15T10:00:00+0000")
            priority: Task priority (0=none, 1=low, 2=medium, 3=high)
            tags: Optional comma-separated list of tags (e.g., "work,urgent")
            content: Optional markdown description of the task

        Returns:
            Dict with created task ID and details, or error
        """
        if not title or len(title) > 500:
            return {"error": "Title must be 1-500 characters"}

        client = _get_client()
        if isinstance(client, dict):
            return client

        # Parse tags from comma-separated string
        tag_list = None
        if tags:
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]

        try:
            result = client.create_task(
                title=title,
                project_id=project_id,
                due_date=due_date,
                priority=priority,
                tags=tag_list,
                content=content,
            )
            if "error" in result:
                return result

            return {
                "success": True,
                "task": _format_task(result),
                "message": f"Created task: {title}",
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    @mcp.tool()
    def ticktick_list_tasks(
        project_id: str | None = None,
        status: Literal["active", "completed", "all"] = "active",
        limit: int = 50,
    ) -> dict:
        """
        List tasks from TickTick.

        Use this tool when you need to see existing tasks, check task status,
        or find tasks that need attention.

        Args:
            project_id: Optional project ID to filter tasks by
            status: Filter by task status ("active", "completed", "all")
            limit: Maximum number of tasks to return (1-200)

        Returns:
            Dict with list of tasks and total count, or error
        """
        if limit < 1 or limit > 200:
            limit = max(1, min(200, limit))

        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            # If project_id is provided, get tasks from that project
            if project_id:
                result = client.get_project_with_tasks(project_id)
                if "error" in result:
                    return result

                tasks = result.get("tasks", [])
                projects = result.get("project", {})
                project_name = projects.get("name", "Unknown") if isinstance(projects, dict) else "Unknown"
            else:
                # Get all projects and aggregate tasks
                projects_result = client.list_projects()
                if "error" in projects_result:
                    return projects_result

                tasks = []
                projects = projects_result
                project_name = "All Projects"

                # Fetch tasks from each project (limit to first 5 projects for performance)
                for project in projects[:5]:
                    project_data = client.get_project_with_tasks(project.get("id"))
                    if "tasks" in project_data:
                        for task in project_data["tasks"]:
                            task["projectName"] = project.get("name", "")
                        tasks.extend(project_data["tasks"])

            # Filter by status
            if status == "active":
                tasks = [t for t in tasks if t.get("status") != 2]
            elif status == "completed":
                tasks = [t for t in tasks if t.get("status") == 2]

            # Sort by due date (tasks without due date go last)
            tasks.sort(key=lambda t: t.get("dueDate") or "9999-99-99")

            # Apply limit
            tasks = tasks[:limit]

            return {
                "success": True,
                "tasks": [_format_task(t) for t in tasks],
                "count": len(tasks),
                "project_name": project_name,
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    @mcp.tool()
    def ticktick_update_task(
        task_id: str,
        project_id: str | None = None,
        title: str | None = None,
        due_date: str | None = None,
        priority: Literal[0, 1, 2, 3] | None = None,
        content: str | None = None,
        tags: str | None = None,
    ) -> dict:
        """
        Update an existing task in TickTick.

        Use this tool when you need to modify task details like title,
        due date, priority, or description.

        Args:
            task_id: The ID of the task to update (required)
            project_id: The project ID the task belongs to (helps locate the task)
            title: New task title (optional)
            due_date: New due date in ISO format (optional)
            priority: New priority (0=none, 1=low, 2=medium, 3=high)
            content: New markdown description (optional)
            tags: New comma-separated list of tags (optional)

        Returns:
            Dict with updated task details, or error
        """
        if not task_id:
            return {"error": "task_id is required"}

        client = _get_client()
        if isinstance(client, dict):
            return client

        # Parse tags from comma-separated string
        tag_list = None
        if tags is not None:
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]

        try:
            result = client.update_task(
                task_id=task_id,
                project_id=project_id,
                title=title,
                due_date=due_date,
                priority=priority,
                content=content,
                tags=tag_list,
            )
            if "error" in result:
                return result

            return {
                "success": True,
                "task": _format_task(result) if "id" in result else {"id": task_id},
                "message": "Task updated successfully",
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    @mcp.tool()
    def ticktick_complete_task(
        task_id: str,
        project_id: str | None = None,
    ) -> dict:
        """
        Mark a task as completed in TickTick.

        Use this tool when a task has been finished and should be marked done.

        Args:
            task_id: The ID of the task to complete (required)
            project_id: The project ID the task belongs to (optional, helps locate the task)

        Returns:
            Dict with success status, or error
        """
        if not task_id:
            return {"error": "task_id is required"}

        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            result = client.complete_task(task_id=task_id, project_id=project_id)
            if "error" in result:
                return result

            return {
                "success": True,
                "task_id": task_id,
                "message": "Task marked as completed",
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    @mcp.tool()
    def ticktick_delete_task(
        task_id: str,
        project_id: str | None = None,
    ) -> dict:
        """
        Delete a task from TickTick.

        Use this tool when a task should be permanently removed.

        Args:
            task_id: The ID of the task to delete (required)
            project_id: The project ID the task belongs to (optional, helps locate the task)

        Returns:
            Dict with success status, or error
        """
        if not task_id:
            return {"error": "task_id is required"}

        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            result = client.delete_task(task_id=task_id, project_id=project_id)
            if "error" in result:
                return result

            return {
                "success": True,
                "task_id": task_id,
                "message": "Task deleted successfully",
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    # ============================================================
    # Project Management Tools
    # ============================================================

    @mcp.tool()
    def ticktick_list_projects() -> dict:
        """
        List all projects/folders in TickTick.

        Use this tool to see available projects for organizing tasks.
        Projects are containers for related tasks.

        Returns:
            Dict with list of projects and count, or error
        """
        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            result = client.list_projects()
            if "error" in result:
                return result

            projects = []
            for project in result if isinstance(result, list) else []:
                projects.append({
                    "id": project.get("id"),
                    "name": project.get("name", ""),
                    "color": project.get("color"),
                    "is_private": project.get("isPrivate", True),
                    "task_count": project.get("taskCount", 0),
                    "closed": project.get("closed", False),
                })

            return {
                "success": True,
                "projects": projects,
                "count": len(projects),
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    @mcp.tool()
    def ticktick_create_project(
        name: str,
        color: str | None = None,
        is_private: bool = True,
    ) -> dict:
        """
        Create a new project/folder in TickTick.

        Use this tool when you need a new container for organizing related tasks.

        Args:
            name: Project name (1-100 characters)
            color: Optional color for the project (hex code like "#FF5722")
            is_private: Whether the project is private (default: true)

        Returns:
            Dict with created project details, or error
        """
        if not name or len(name) > 100:
            return {"error": "Name must be 1-100 characters"}

        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            result = client.create_project(
                name=name,
                color=color,
                is_private=is_private,
            )
            if "error" in result:
                return result

            return {
                "success": True,
                "project": {
                    "id": result.get("id"),
                    "name": result.get("name", name),
                    "color": result.get("color"),
                    "is_private": result.get("isPrivate", is_private),
                },
                "message": f"Created project: {name}",
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}

    # ============================================================
    # Tag Management Tools
    # ============================================================

    @mcp.tool()
    def ticktick_list_tags() -> dict:
        """
        List all tags in TickTick.

        Use this tool to see available tags for categorizing tasks.
        Tags help organize and filter tasks across projects.

        Returns:
            Dict with list of tags and count, or error
        """
        client = _get_client()
        if isinstance(client, dict):
            return client

        try:
            result = client.list_tags()
            if "error" in result:
                return result

            tags = []
            for tag in result if isinstance(result, list) else []:
                tags.append({
                    "id": tag.get("id"),
                    "name": tag.get("name", ""),
                    "label": tag.get("label", ""),
                    "color": tag.get("color"),
                })

            return {
                "success": True,
                "tags": tags,
                "count": len(tags),
            }
        except httpx.TimeoutException:
            return {"error": "Request timed out"}
        except httpx.RequestError as e:
            return {"error": f"Network error: {e}"}
