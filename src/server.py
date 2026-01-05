"""ST2 MCP Server implementation using fastmcp2."""

import os
import json
from typing import Optional, Dict, Any
import httpx
from mcp.server.fastmcp import FastMCP


def load_config() -> Dict[str, Any]:
    """Load ST2 configuration from config file specified by ST2_CONFIG_FILE env var."""
    config_file = os.getenv("ST2_CONFIG_FILE")

    # Default to ~/.st2-mcp/config.json if not specified
    if not config_file:
        config_file = os.path.expanduser("~/.st2-mcp/config.json")
    else:
        config_file = os.path.expanduser(config_file)

    # If config file doesn't exist, return defaults
    if not os.path.exists(config_file):
        print(f"Config file not found at {config_file}")
        return {
            "api_url": "http://localhost:9101/v1",
            "api_key": None,
            "auth_token": None,
        }

    try:
        with open(config_file, "r") as f:
            config = json.load(f)
            return {
                "api_url": config.get("api_url", "http://localhost:9101/v1"),
                "api_key": config.get("api_key"),
                "auth_token": config.get("auth_token"),
            }
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid JSON in config file {config_file}: {e}")


# Load configuration
ST2_CONFIG = load_config()

# Initialize the MCP server
mcp = FastMCP("st2-mcp")


@mcp.tool()
def hello(name: str = "World") -> str:
    """
    A simple hello world tool to demonstrate MCP functionality.

    Args:
        name: The name to greet (defaults to "World")

    Returns:
        A greeting message
    """
    return f"Hello, {name}! This is ST2 MCP server."


@mcp.tool()
async def list_actions(pack: Optional[str] = None) -> str:
    """
    List StackStorm actions, optionally filtered by pack name.

    Args:
        pack: Optional pack name to filter actions (e.g., "core", "linux")
              If not specified, returns all actions.

    Returns:
        JSON string containing list of actions with their details
    """
    try:
        # Prepare request headers
        headers = {}
        if ST2_CONFIG.get("api_key"):
            headers["St2-Api-Key"] = ST2_CONFIG["api_key"]
        elif ST2_CONFIG.get("auth_token"):
            headers["X-Auth-Token"] = ST2_CONFIG["auth_token"]

        # Build API URL
        api_url = f"{ST2_CONFIG['api_url']}/actions"
        params = {}
        if pack:
            params["pack"] = pack

        # Make async HTTP request
        async with httpx.AsyncClient() as client:
            response = await client.get(api_url, headers=headers, params=params, timeout=10.0)
            response.raise_for_status()

            actions = response.json()

            # Format the response
            if not actions:
                return json.dumps(
                    {"error": False, "message": f"No actions found{f' in pack {pack}' if pack else ''}", "actions": []}
                )

            # Extract relevant information from each action
            action_list = []
            for action in actions:
                action_list.append(
                    {
                        "name": action.get("name"),
                        "pack": action.get("pack"),
                        "description": action.get("description", ""),
                        "enabled": action.get("enabled", True),
                        "entry_point": action.get("entry_point", ""),
                        "parameters": action.get("parameters", {}),
                    }
                )

            return json.dumps(
                {
                    "error": False,
                    "count": len(action_list),
                    "pack_filter": pack,
                    "actions": action_list,
                },
                indent=2,
            )

    except httpx.HTTPStatusError as e:
        return json.dumps(
            {
                "error": True,
                "message": f"HTTP error: {e.response.status_code}",
                "detail": str(e),
            }
        )
    except httpx.RequestError as e:
        return json.dumps(
            {
                "error": True,
                "message": "Failed to connect to ST2 API",
                "detail": str(e),
                "api_url": ST2_CONFIG["api_url"],
            }
        )
    except Exception as e:
        return json.dumps({"error": True, "message": "Unexpected error", "detail": str(e)})


@mcp.tool()
async def run_action(action: str, parameters: Optional[Dict[str, Any]] = None) -> str:
    """
    Execute a StackStorm action.

    Args:
        action: The action reference in format "pack.action_name" (e.g., "core.local", "linux.check_loadavg")
        parameters: Optional dictionary of parameters to pass to the action

    Returns:
        JSON string containing the execution details including execution ID and status
    """
    try:
        # Validate action format
        if "." not in action:
            return json.dumps(
                {
                    "error": True,
                    "message": "Invalid action format. Expected 'pack.action_name' (e.g., 'core.local')",
                }
            )

        # Prepare request headers
        headers = {"Content-Type": "application/json"}
        if ST2_CONFIG.get("api_key"):
            headers["St2-Api-Key"] = ST2_CONFIG["api_key"]
        elif ST2_CONFIG.get("auth_token"):
            headers["X-Auth-Token"] = ST2_CONFIG["auth_token"]

        # Build API URL
        api_url = f"{ST2_CONFIG['api_url']}/executions"

        # Prepare request body
        payload = {
            "action": action,
            "parameters": parameters or {},
        }

        # Make async HTTP request
        async with httpx.AsyncClient() as client:
            response = await client.post(
                api_url,
                headers=headers,
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()

            execution = response.json()

            # Format the response with key execution details
            result = {
                "error": False,
                "execution_id": execution.get("id"),
                "action": execution.get("action", {}).get("ref"),
                "status": execution.get("status"),
                "start_timestamp": execution.get("start_timestamp"),
                "parameters": execution.get("parameters", {}),
                "web_url": execution.get("web_url"),
            }

            # Include result if execution completed immediately
            if execution.get("result"):
                result["result"] = execution.get("result")

            return json.dumps(result, indent=2)

    except httpx.HTTPStatusError as e:
        error_detail = e.response.text
        try:
            error_json = e.response.json()
            error_detail = error_json.get("faultstring", error_detail)
        except:
            pass

        return json.dumps(
            {
                "error": True,
                "message": f"HTTP error: {e.response.status_code}",
                "detail": error_detail,
            }
        )
    except httpx.RequestError as e:
        return json.dumps(
            {
                "error": True,
                "message": "Failed to connect to ST2 API",
                "detail": str(e),
                "api_url": ST2_CONFIG["api_url"],
            }
        )
    except Exception as e:
        return json.dumps({"error": True, "message": "Unexpected error", "detail": str(e)})


@mcp.tool()
async def get_execution_status(execution_id: str) -> str:
    """
    Get the status and details of a StackStorm action execution.

    Args:
        execution_id: The execution ID returned from run_action

    Returns:
        JSON string containing the execution status, result, and other details
    """
    try:
        # Prepare request headers
        headers = {}
        if ST2_CONFIG.get("api_key"):
            headers["St2-Api-Key"] = ST2_CONFIG["api_key"]
        elif ST2_CONFIG.get("auth_token"):
            headers["X-Auth-Token"] = ST2_CONFIG["auth_token"]

        # Build API URL
        api_url = f"{ST2_CONFIG['api_url']}/executions/{execution_id}"

        # Make async HTTP request
        async with httpx.AsyncClient() as client:
            response = await client.get(api_url, headers=headers, timeout=10.0)
            response.raise_for_status()

            execution = response.json()

            # Format the response with key execution details
            result = {
                "error": False,
                "execution_id": execution.get("id"),
                "action": execution.get("action", {}).get("ref"),
                "status": execution.get("status"),
                "start_timestamp": execution.get("start_timestamp"),
                "end_timestamp": execution.get("end_timestamp"),
                "elapsed_seconds": execution.get("elapsed_seconds"),
                "parameters": execution.get("parameters", {}),
                "web_url": execution.get("web_url"),
            }

            # Include result if available
            if execution.get("result"):
                result["result"] = execution.get("result")

            # Include error information if execution failed
            if execution.get("status") in ["failed", "timeout"]:
                result["error_message"] = execution.get("result", {}).get("stderr") or execution.get("result", {}).get("error")

            return json.dumps(result, indent=2)

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            return json.dumps(
                {
                    "error": True,
                    "message": f"Execution not found: {execution_id}",
                    "detail": "The execution ID may be invalid or the execution may have been deleted.",
                }
            )

        error_detail = e.response.text
        try:
            error_json = e.response.json()
            error_detail = error_json.get("faultstring", error_detail)
        except:
            pass

        return json.dumps(
            {
                "error": True,
                "message": f"HTTP error: {e.response.status_code}",
                "detail": error_detail,
            }
        )
    except httpx.RequestError as e:
        return json.dumps(
            {
                "error": True,
                "message": "Failed to connect to ST2 API",
                "detail": str(e),
                "api_url": ST2_CONFIG["api_url"],
            }
        )
    except Exception as e:
        return json.dumps({"error": True, "message": "Unexpected error", "detail": str(e)})


@mcp.tool()
async def list_executions(
    action: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 10
) -> str:
    """
    List recent StackStorm action executions.

    Args:
        action: Optional action reference to filter by (e.g., "core.local", "linux.check_loadavg")
        status: Optional status to filter by (e.g., "succeeded", "failed", "running", "timeout")
        limit: Maximum number of executions to return (default: 10, max: 100)

    Returns:
        JSON string containing list of recent executions with their details
    """
    try:
        # Validate and cap limit
        if limit < 1:
            limit = 10
        if limit > 100:
            limit = 100

        # Prepare request headers
        headers = {}
        if ST2_CONFIG.get("api_key"):
            headers["St2-Api-Key"] = ST2_CONFIG["api_key"]
        elif ST2_CONFIG.get("auth_token"):
            headers["X-Auth-Token"] = ST2_CONFIG["auth_token"]

        # Build API URL with query parameters
        api_url = f"{ST2_CONFIG['api_url']}/executions"
        params = {
            "limit": limit,
            "sort": "-start_timestamp"  # Sort by most recent first
        }

        if action:
            params["action"] = action
        if status:
            params["status"] = status

        # Make async HTTP request
        async with httpx.AsyncClient() as client:
            response = await client.get(api_url, headers=headers, params=params, timeout=10.0)
            response.raise_for_status()

            executions = response.json()

            # Format the response
            if not executions:
                filters = []
                if action:
                    filters.append(f"action={action}")
                if status:
                    filters.append(f"status={status}")
                filter_str = f" with filters: {', '.join(filters)}" if filters else ""

                return json.dumps(
                    {
                        "error": False,
                        "message": f"No executions found{filter_str}",
                        "executions": []
                    }
                )

            # Extract relevant information from each execution
            execution_list = []
            for execution in executions:
                exec_data = {
                    "execution_id": execution.get("id"),
                    "action": execution.get("action", {}).get("ref"),
                    "status": execution.get("status"),
                    "start_timestamp": execution.get("start_timestamp"),
                    "end_timestamp": execution.get("end_timestamp"),
                    "elapsed_seconds": execution.get("elapsed_seconds"),
                }

                # Include web_url if available
                if execution.get("web_url"):
                    exec_data["web_url"] = execution.get("web_url")

                execution_list.append(exec_data)

            return json.dumps(
                {
                    "error": False,
                    "count": len(execution_list),
                    "filters": {
                        "action": action,
                        "status": status,
                        "limit": limit
                    },
                    "executions": execution_list,
                },
                indent=2,
            )

    except httpx.HTTPStatusError as e:
        error_detail = e.response.text
        try:
            error_json = e.response.json()
            error_detail = error_json.get("faultstring", error_detail)
        except:
            pass

        return json.dumps(
            {
                "error": True,
                "message": f"HTTP error: {e.response.status_code}",
                "detail": error_detail,
            }
        )
    except httpx.RequestError as e:
        return json.dumps(
            {
                "error": True,
                "message": "Failed to connect to ST2 API",
                "detail": str(e),
                "api_url": ST2_CONFIG["api_url"],
            }
        )
    except Exception as e:
        return json.dumps({"error": True, "message": "Unexpected error", "detail": str(e)})


@mcp.resource("example://info")
def get_server_info() -> str:
    """
    Provides information about this MCP server.

    Returns:
        Server information as a string
    """
    return """ST2 MCP Server
Version: 0.1.0
Description: A Model Context Protocol server for ST2 integration
"""


if __name__ == "__main__":
    import sys

    # Check if we should run in HTTP mode (for testing)
    # Otherwise default to stdio (for Claude Desktop)
    if "--http" in sys.argv:
        print("Starting ST2 MCP server in HTTP mode on http://localhost:8000")
        mcp.run(transport="sse")
    else:
        # Default: stdio transport for Claude Desktop
        mcp.run(transport="stdio")
