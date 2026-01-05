#!/usr/bin/env python3
"""
Test script for FastMCP server using httpx.
This script properly handles the MCP handshake including:
1. Initialize and get session ID
2. Send initialized notification
3. Make MCP requests
"""

import httpx
import json

BASE_URL = "http://localhost:8000"


def create_headers(session_id=None):
    """Create headers for MCP requests."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    }
    if session_id:
        headers["mcp-session-id"] = session_id
    return headers


def parse_sse_response(text):
    """Parse SSE (Server-Sent Events) response and extract JSON data."""
    lines = text.strip().split('\n')
    for line in lines:
        if line.startswith('data: '):
            return json.loads(line[6:])  # Remove 'data: ' prefix
    return None


def test_mcp_server():
    """Test the MCP server with proper handshake."""

    with httpx.Client() as client:
        # Step 1: Initialize and get session
        print("=== STEP 1: INITIALIZE ===")
        init_resp = client.post(
            f"{BASE_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test-client", "version": "1.0"}
                }
            },
            headers=create_headers()
        )

        session_id = init_resp.headers.get('mcp-session-id')
        print(f"Session ID: {session_id}")
        print(f"Status: {init_resp.status_code}")

        init_data = parse_sse_response(init_resp.text)
        if init_data:
            print(f"Server: {init_data['result']['serverInfo']['name']} "
                  f"v{init_data['result']['serverInfo']['version']}")
        print()

        # Step 2: Send initialized notification
        print("=== STEP 2: SEND INITIALIZED NOTIFICATION ===")
        notif_resp = client.post(
            f"{BASE_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "method": "notifications/initialized"
            },
            headers=create_headers(session_id)
        )
        print(f"Status: {notif_resp.status_code}")
        print(f"Handshake complete!\n")

        # Step 3: List available tools
        print("=== STEP 3: LIST TOOLS ===")
        tools_resp = client.post(
            f"{BASE_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list"
            },
            headers=create_headers(session_id)
        )

        print(f"Status: {tools_resp.status_code}")
        tools_data = parse_sse_response(tools_resp.text)

        if tools_data and 'result' in tools_data:
            tools = tools_data['result']['tools']
            print(f"Found {len(tools)} tools:")
            for tool in tools:
                print(f"  - {tool['name']}: {tool['description'].strip().split(chr(10))[0]}")
        print()

        # Step 4: Call a simple tool (hello)
        print("=== STEP 4: CALL HELLO TOOL ===")
        hello_resp = client.post(
            f"{BASE_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "hello",
                    "arguments": {"name": "FastMCP Tester"}
                }
            },
            headers=create_headers(session_id)
        )

        print(f"Status: {hello_resp.status_code}")
        hello_data = parse_sse_response(hello_resp.text)
        if hello_data:
            print(f"Response: {json.dumps(hello_data, indent=2)}")
        print()

        # Step 5: Test list_actions tool
        print("=== STEP 5: CALL LIST_ACTIONS TOOL ===")
        list_actions_resp = client.post(
            f"{BASE_URL}/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "list_actions",
                    "arguments": {"pack": "core"}
                }
            },
            headers=create_headers(session_id)
        )

        print(f"Status: {list_actions_resp.status_code}")
        list_actions_data = parse_sse_response(list_actions_resp.text)
        if list_actions_data:
            print(f"Response: {json.dumps(list_actions_data, indent=2)}")


if __name__ == "__main__":
    try:
        test_mcp_server()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
