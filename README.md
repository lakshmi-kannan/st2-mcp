# ST2 MCP Server

A Model Context Protocol (MCP) server implementation for ST2 integration, built with fastmcp2.

## Features

- Built with fastmcp2 for easy MCP server development
- Example tools and resources to demonstrate MCP functionality
- Ready for integration with Claude desktop application

## Installation

1. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install the package and dependencies:
```bash
pip install -e .
```

## Configuration

### StackStorm Configuration

Create a configuration file for your StackStorm connection at `~/.st2-mcp/config.json`:

1. Create the directory:
```bash
mkdir -p ~/.st2-mcp
```

2. Create the config file:
```bash
cat > ~/.st2-mcp/config.json << 'EOF'
{
  "api_url": "http://localhost:9101/api/v1",
  "api_key": "your-st2-api-key-here",
  "auth_token": null
}
EOF
```

Configuration options:
- `api_url`: StackStorm API endpoint (default: `http://localhost:9101/api/v1`)
- `api_key`: Your StackStorm API key (recommended for authentication)
- `auth_token`: Alternative authentication token (use either api_key or auth_token)

**Note:** Keep your config file secure with appropriate permissions.

You can also use a custom config file location by setting the `ST2_CONFIG_FILE` environment variable.

## Usage

### Running the Server for Claude Desktop (stdio mode)

By default, the server runs in stdio mode which is required for Claude Desktop:

```bash
python src/server.py
```

Or with a custom config file:
```bash
ST2_CONFIG_FILE=/path/to/config.json python src/server.py
```

### Running the Server for HTTP Testing

For testing with HTTP clients, run in HTTP mode:

```bash
python src/server.py --http
```

This starts an HTTP server on `http://localhost:8000` that you can test with the provided client:

```bash
python st2-mcp-client.py
```

### Integrating with Claude Desktop

To make this MCP server discoverable by Claude desktop, add the following configuration to your Claude configuration file:

**Linux:** `~/.config/Claude/claude_desktop_config.json`
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "st2-mcp": {
      "command": "python",
      "args": ["/absolute/path/to/st2-mcp/src/server.py"]
    }
  }
}
```

Or if you want to use a virtual environment:

```json
{
  "mcpServers": {
    "st2-mcp": {
      "command": "/absolute/path/to/st2-mcp/venv/bin/python",
      "args": ["/absolute/path/to/st2-mcp/src/server.py"]
    }
  }
}
```

The server will automatically look for the config file at `~/.st2-mcp/config.json`. If you want to use a different location, specify it with the `ST2_CONFIG_FILE` environment variable:

```json
{
  "mcpServers": {
    "st2-mcp": {
      "command": "/absolute/path/to/st2-mcp/venv/bin/python",
      "args": ["/absolute/path/to/st2-mcp/src/server.py"],
      "env": {
        "ST2_CONFIG_FILE": "/custom/path/to/config.json"
      }
    }
  }
}
```

After updating the configuration, restart Claude desktop for the changes to take effect.

## Development

### Installing Development Dependencies

```bash
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black src/
ruff check src/
```

## Project Structure

```
st2-mcp/
├── src/
│   ├── __init__.py
│   └── server.py          # Main MCP server implementation
├── pyproject.toml         # Project configuration and dependencies
├── README.md              # This file
└── .gitignore
```

## Available Tools

- `hello`: A simple greeting tool that demonstrates basic MCP tool functionality
- `list_actions`: List StackStorm actions, optionally filtered by pack name
  - Parameters:
    - `pack` (optional): Pack name to filter actions (e.g., "core", "linux")
  - Returns: JSON containing action details including name, description, parameters, etc.

## Available Resources

- `example://info`: Provides information about this MCP server

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
