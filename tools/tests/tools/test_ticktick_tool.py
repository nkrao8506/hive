"""Tests for TickTick tool with FastMCP."""

from unittest.mock import MagicMock, patch

import pytest
from fastmcp import FastMCP

from aden_tools.tools.ticktick_tool import register_tools


@pytest.fixture
def mcp():
    """Create a FastMCP instance for testing."""
    return FastMCP("test-server")


@pytest.fixture
def get_tool_fn(mcp: FastMCP):
    """Factory fixture to get any tool function by name."""
    register_tools(mcp)

    def _get(name: str):
        return mcp._tool_manager._tools[name].fn

    return _get


class TestTickTickCredentials:
    """Tests for TickTick credential handling."""

    def test_no_credentials_returns_error(self, get_tool_fn, monkeypatch):
        """Operations without credentials return helpful error."""
        monkeypatch.delenv("TICKTICK_ACCESS_TOKEN", raising=False)

        result = get_tool_fn("ticktick_create_task")(title="Test task")

        assert "error" in result
        assert "TickTick credentials not configured" in result["error"]
        assert "help" in result

    def test_no_credentials_list_projects_returns_error(self, get_tool_fn, monkeypatch):
        """List projects without credentials returns error."""
        monkeypatch.delenv("TICKTICK_ACCESS_TOKEN", raising=False)

        result = get_tool_fn("ticktick_list_projects")()

        assert "error" in result
        assert "TickTick credentials not configured" in result["error"]


class TestTickTickCreateTask:
    """Tests for ticktick_create_task tool."""

    def test_create_task_success(self, get_tool_fn, monkeypatch):
        """Successful task creation returns task details."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": "task123",
                "title": "Test task",
                "status": 0,
                "priority": 2,
                "dueDate": "2025-01-20T10:00:00+0000",
                "tags": ["work"],
                "projectId": "proj123",
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_task")(
                title="Test task",
                due_date="2025-01-20T10:00:00+0000",
                priority=2,
                tags="work",
            )

        assert result["success"] is True
        assert result["task"]["id"] == "task123"
        assert result["task"]["title"] == "Test task"

    def test_create_task_empty_title_returns_error(self, get_tool_fn, monkeypatch):
        """Empty title returns validation error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_create_task")(title="")

        assert "error" in result
        assert "Title must be 1-500 characters" in result["error"]

    def test_create_task_title_too_long_returns_error(self, get_tool_fn, monkeypatch):
        """Title over 500 chars returns validation error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_create_task")(title="x" * 501)

        assert "error" in result
        assert "Title must be 1-500 characters" in result["error"]

    def test_create_task_with_project(self, get_tool_fn, monkeypatch):
        """Create task with project ID."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": "task123",
                "title": "Project task",
                "projectId": "proj456",
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_task")(
                title="Project task",
                project_id="proj456",
            )

        assert result["success"] is True
        call_kwargs = mock_post.call_args[1]
        assert call_kwargs["json"]["projectId"] == "proj456"

    def test_create_task_with_tags(self, get_tool_fn, monkeypatch):
        """Create task with comma-separated tags."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": "task123",
                "title": "Tagged task",
                "tags": ["work", "urgent"],
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_task")(
                title="Tagged task",
                tags="work, urgent",
            )

        assert result["success"] is True
        call_kwargs = mock_post.call_args[1]
        assert call_kwargs["json"]["tags"] == ["work", "urgent"]

    def test_create_task_invalid_auth(self, get_tool_fn, monkeypatch):
        """Invalid auth returns appropriate error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "invalid-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_task")(title="Test")

        assert "error" in result
        assert "Invalid or expired" in result["error"]

    def test_create_task_rate_limited(self, get_tool_fn, monkeypatch):
        """Rate limit returns appropriate error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_task")(title="Test")

        assert "error" in result
        assert "rate limit" in result["error"].lower()


class TestTickTickListTasks:
    """Tests for ticktick_list_tasks tool."""

    def test_list_tasks_success(self, get_tool_fn, monkeypatch):
        """List tasks returns task list."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.get") as mock_get:
            # Mock list_projects
            mock_projects_response = MagicMock()
            mock_projects_response.status_code = 200
            mock_projects_response.json.return_value = [
                {"id": "proj1", "name": "Work"}
            ]

            # Mock get_project_with_tasks
            mock_tasks_response = MagicMock()
            mock_tasks_response.status_code = 200
            mock_tasks_response.json.return_value = {
                "project": {"name": "Work"},
                "tasks": [
                    {
                        "id": "task1",
                        "title": "Task 1",
                        "status": 0,
                        "priority": 1,
                    },
                    {
                        "id": "task2",
                        "title": "Task 2",
                        "status": 0,
                        "priority": 2,
                    },
                ],
            }

            mock_get.side_effect = [mock_projects_response, mock_tasks_response]

            result = get_tool_fn("ticktick_list_tasks")()

        assert result["success"] is True
        assert result["count"] == 2
        assert result["tasks"][0]["title"] == "Task 1"

    def test_list_tasks_with_status_filter(self, get_tool_fn, monkeypatch):
        """List tasks with status filter."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.get") as mock_get:
            mock_projects_response = MagicMock()
            mock_projects_response.status_code = 200
            mock_projects_response.json.return_value = [
                {"id": "proj1", "name": "Work"}
            ]

            mock_tasks_response = MagicMock()
            mock_tasks_response.status_code = 200
            mock_tasks_response.json.return_value = {
                "project": {"name": "Work"},
                "tasks": [
                    {"id": "task1", "title": "Active", "status": 0},
                    {"id": "task2", "title": "Done", "status": 2},
                ],
            }

            mock_get.side_effect = [mock_projects_response, mock_tasks_response]

            result = get_tool_fn("ticktick_list_tasks")(status="active")

        assert result["success"] is True
        assert result["count"] == 1
        assert result["tasks"][0]["status"] == "active"


class TestTickTickUpdateTask:
    """Tests for ticktick_update_task tool."""

    def test_update_task_success(self, get_tool_fn, monkeypatch):
        """Update task returns success."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "id": "task123",
                "title": "Updated title",
                "status": 0,
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_update_task")(
                task_id="task123",
                title="Updated title",
            )

        assert result["success"] is True
        assert "task" in result

    def test_update_task_missing_id_returns_error(self, get_tool_fn, monkeypatch):
        """Missing task_id returns error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_update_task")()

        assert "error" in result
        assert "task_id is required" in result["error"]

    def test_update_task_with_priority(self, get_tool_fn, monkeypatch):
        """Update task with new priority."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "id": "task123",
                "priority": 3,
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_update_task")(
                task_id="task123",
                priority=3,
            )

        assert result["success"] is True


class TestTickTickCompleteTask:
    """Tests for ticktick_complete_task tool."""

    def test_complete_task_success(self, get_tool_fn, monkeypatch):
        """Complete task returns success."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {}
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_complete_task")(task_id="task123")

        assert result["success"] is True
        assert result["task_id"] == "task123"

    def test_complete_task_missing_id_returns_error(self, get_tool_fn, monkeypatch):
        """Missing task_id returns error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_complete_task")()

        assert "error" in result
        assert "task_id is required" in result["error"]


class TestTickTickDeleteTask:
    """Tests for ticktick_delete_task tool."""

    def test_delete_task_success(self, get_tool_fn, monkeypatch):
        """Delete task returns success."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.delete") as mock_delete:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {}
            mock_delete.return_value = mock_response

            result = get_tool_fn("ticktick_delete_task")(task_id="task123")

        assert result["success"] is True
        assert result["task_id"] == "task123"

    def test_delete_task_missing_id_returns_error(self, get_tool_fn, monkeypatch):
        """Missing task_id returns error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_delete_task")()

        assert "error" in result
        assert "task_id is required" in result["error"]


class TestTickTickListProjects:
    """Tests for ticktick_list_projects tool."""

    def test_list_projects_success(self, get_tool_fn, monkeypatch):
        """List projects returns project list."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {"id": "proj1", "name": "Work", "color": "#FF5722", "isPrivate": False},
                {"id": "proj2", "name": "Personal", "color": "#4CAF50", "isPrivate": True},
            ]
            mock_get.return_value = mock_response

            result = get_tool_fn("ticktick_list_projects")()

        assert result["success"] is True
        assert result["count"] == 2
        assert result["projects"][0]["name"] == "Work"


class TestTickTickCreateProject:
    """Tests for ticktick_create_project tool."""

    def test_create_project_success(self, get_tool_fn, monkeypatch):
        """Create project returns project details."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": "proj123",
                "name": "New Project",
                "color": "#FF5722",
                "isPrivate": True,
            }
            mock_post.return_value = mock_response

            result = get_tool_fn("ticktick_create_project")(
                name="New Project",
                color="#FF5722",
            )

        assert result["success"] is True
        assert result["project"]["id"] == "proj123"
        assert result["project"]["name"] == "New Project"

    def test_create_project_empty_name_returns_error(self, get_tool_fn, monkeypatch):
        """Empty name returns validation error."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        result = get_tool_fn("ticktick_create_project")(name="")

        assert "error" in result
        assert "Name must be 1-100 characters" in result["error"]


class TestTickTickListTags:
    """Tests for ticktick_list_tags tool."""

    def test_list_tags_success(self, get_tool_fn, monkeypatch):
        """List tags returns tag list."""
        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {"id": "tag1", "name": "work", "label": "Work"},
                {"id": "tag2", "name": "urgent", "label": "Urgent"},
            ]
            mock_get.return_value = mock_response

            result = get_tool_fn("ticktick_list_tags")()

        assert result["success"] is True
        assert result["count"] == 2
        assert result["tags"][0]["name"] == "work"


class TestTickTickNetworkErrors:
    """Tests for network error handling."""

    def test_timeout_returns_error(self, get_tool_fn, monkeypatch):
        """Timeout returns appropriate error."""
        import httpx

        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_post.side_effect = httpx.TimeoutException("Request timed out")

            result = get_tool_fn("ticktick_create_task")(title="Test")

        assert "error" in result
        assert "timed out" in result["error"].lower()

    def test_network_error_returns_error(self, get_tool_fn, monkeypatch):
        """Network error returns appropriate error."""
        import httpx

        monkeypatch.setenv("TICKTICK_ACCESS_TOKEN", "test-token")

        with patch("httpx.post") as mock_post:
            mock_post.side_effect = httpx.RequestError("Connection failed")

            result = get_tool_fn("ticktick_create_task")(title="Test")

        assert "error" in result
        assert "Network error" in result["error"]
