# TickTick Tool

Task management integration for TickTick, enabling agents to create, track, and complete tasks programmatically.

## Overview

This tool provides comprehensive access to TickTick's task management capabilities, allowing agents to:

- Create, update, and delete tasks
- List and filter tasks by project and status
- Manage projects/folders
- Work with tags for task categorization

## Use Cases

### 1. Email-to-Task Pipeline

Convert emails and messages into trackable action items:

```python
# Agent receives email → extracts action items → creates tasks
ticktick_create_task(
    title="Follow up with John about the proposal",
    due_date="2025-01-20T17:00:00+0000",
    priority=2,  # Medium priority
    tags="sales,urgent"
)
```

### 2. CRM Lead Nurturing

Create follow-up tasks when leads enter the pipeline:

```python
# Hot lead detected → create immediate follow-up task
ticktick_create_task(
    title="Call lead: Acme Corp - $50k opportunity",
    project_id="sales_project_id",
    priority=3,  # High priority
    content="Lead source: Website inquiry\nProduct interest: Enterprise plan"
)
```

### 3. Support Ticket Triage

Convert support requests into trackable tasks:

```python
# Bug reported → create task for dev team
ticktick_create_task(
    title="Fix login page timeout issue",
    project_id="engineering_project_id",
    priority=3,
    tags="bug,critical"
)
```

### 4. Meeting Action Items

Extract commitments from meeting notes:

```python
# Meeting ended → create tasks for each action item
ticktick_create_task(
    title="Prepare quarterly report",
    due_date="2025-01-25",
    project_id="finance_project_id",
    content="Present at board meeting on Jan 30"
)
```

## Tools

### Task Management

| Tool | Description |
|------|-------------|
| `ticktick_create_task` | Create a new task with title, due date, priority, and tags |
| `ticktick_list_tasks` | List tasks with optional filters (project, status) |
| `ticktick_update_task` | Modify task properties (title, due date, priority) |
| `ticktick_complete_task` | Mark a task as completed |
| `ticktick_delete_task` | Permanently remove a task |

### Project Management

| Tool | Description |
|------|-------------|
| `ticktick_list_projects` | List all projects/folders |
| `ticktick_create_project` | Create a new project for organizing tasks |

### Tag Management

| Tool | Description |
|------|-------------|
| `ticktick_list_tags` | List all available tags |

## Authentication

TickTick uses OAuth 2.0 for authentication. You'll need an access token.

### Setup Instructions

1. **Sign in** to your TickTick account at https://ticktick.com

2. **Go to Developer Settings**
   - Navigate to Settings → Integration → Developer
   - Or visit: https://ticktick.com/oauth/app

3. **Create an OAuth application**
   - Click "Create App"
   - Set App Name (e.g., "Hive Agent Integration")
   - Set Redirect URI (for local dev: `http://localhost:3000/oauth/callback`)

4. **Complete the OAuth flow**
   ```
   GET https://ticktick.com/oauth/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&response_type=code
   ```

5. **Exchange code for access token**
   ```bash
   curl -X POST https://ticktick.com/oauth/token \
     -d "client_id={CLIENT_ID}" \
     -d "client_secret={CLIENT_SECRET}" \
     -d "code={AUTHORIZATION_CODE}" \
     -d "redirect_uri={REDIRECT_URI}" \
     -d "grant_type=authorization_code"
   ```

6. **Set the environment variable**
   ```bash
   export TICKTICK_ACCESS_TOKEN="your_access_token_here"
   ```

## Arguments

### ticktick_create_task

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| title | string | Yes | Task title (1-500 characters) |
| project_id | string | No | Target project ID |
| due_date | string | No | Due date in ISO format |
| priority | int | No | 0=none, 1=low, 2=medium, 3=high |
| tags | string | No | Comma-separated tag names |
| content | string | No | Markdown description |

### ticktick_list_tasks

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| project_id | string | No | Filter by project |
| status | string | No | "active", "completed", or "all" |
| limit | int | No | Max tasks to return (1-200) |

### ticktick_update_task

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| task_id | string | Yes | ID of task to update |
| project_id | string | No | Project ID (helps locate task) |
| title | string | No | New title |
| due_date | string | No | New due date |
| priority | int | No | New priority |
| content | string | No | New description |
| tags | string | No | New comma-separated tags |

### ticktick_complete_task / ticktick_delete_task

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| task_id | string | Yes | ID of the task |
| project_id | string | No | Project ID (helps locate task) |

### ticktick_create_project

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| name | string | Yes | Project name (1-100 characters) |
| color | string | No | Hex color code (e.g., "#FF5722") |
| is_private | bool | No | Private project (default: true) |

## Error Handling

All tools return a dict with an `error` key on failure:

```python
# Example error response
{
    "error": "TickTick credentials not configured",
    "help": "Set TICKTICK_ACCESS_TOKEN environment variable"
}
```

Common errors:

| Error | Cause | Solution |
|-------|-------|----------|
| "TickTick credentials not configured" | No access token set | Set `TICKTICK_ACCESS_TOKEN` env var |
| "Invalid or expired access token" | Token revoked or expired | Re-authenticate with TickTick |
| "Rate limit exceeded" | Too many requests | Wait and retry |
| "Title must be 1-500 characters" | Invalid title length | Adjust title length |

## Rate Limits

- **100 requests per minute** per user
- **Burst**: Up to 10 requests per second
- Rate limit headers in responses: `X-RateLimit-Remaining`

## API Documentation

- Official API Reference: https://developer.ticktick.com/docs
- OAuth Guide: https://developer.ticktick.com/docs#/oauth2

## Free Tier

- TickTick Free: Full API access, up to 9 lists/projects
- TickTick Pro ($35.99/year): Unlimited projects, calendar sync, habit tracking
