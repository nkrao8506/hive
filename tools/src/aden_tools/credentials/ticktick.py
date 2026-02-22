"""TickTick credential specification for task management integration.

TickTick is a task management platform that enables agents to create, track,
and complete tasks programmatically. This credential provides OAuth access
to the TickTick API.

API Documentation: https://developer.ticktick.com/docs
OAuth Guide: https://developer.ticktick.com/docs#/oauth2
"""

from __future__ import annotations

from .base import CredentialSpec

TICKTICK_CREDENTIALS = {
    "ticktick": CredentialSpec(
        # Environment variable where users set their access token
        env_var="TICKTICK_ACCESS_TOKEN",
        # Tools that require this credential
        tools=[
            "ticktick_create_task",
            "ticktick_list_tasks",
            "ticktick_update_task",
            "ticktick_complete_task",
            "ticktick_delete_task",
            "ticktick_list_projects",
            "ticktick_create_project",
            "ticktick_list_tags",
        ],
        # Required for agent execution
        required=True,
        # Help URL for users to get their credentials
        help_url="https://ticktick.com/oauth/app",
        # Human-readable description
        description="OAuth access token for TickTick task management API",
        # Auth method support
        aden_supported=False,
        direct_api_key_supported=True,
        # API key instructions
        api_key_instructions=(
            "1. Sign in to your TickTick account at https://ticktick.com\n"
            "2. Go to Settings → Integration → Developer (or https://ticktick.com/oauth/app)\n"
            "3. Create a new OAuth application\n"
            "4. Complete the OAuth flow to get your access token\n"
            "5. Set the TICKTICK_ACCESS_TOKEN environment variable"
        ),
        # Health check configuration
        health_check_endpoint="https://api.ticktick.com/api/v2/user/profile",
        health_check_method="GET",
        # Credential store mapping
        credential_id="ticktick",
        credential_key="access_token",
    ),
}

__all__ = ["TICKTICK_CREDENTIALS"]
