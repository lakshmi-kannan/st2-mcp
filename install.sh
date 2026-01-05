#!/bin/bash

# ST2 MCP Server -> Claude Desktop Installtion script

set -e

echo "Installing ST2 MCP Server..."

# Get the absolute path of the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Create virtual environment if it doesn't exist
VIRTUALENV_DIR=".venv"
PYTHON_VERSION="3.13"
if [ ! -d "$SCRIPT_DIR/$VIRTUALENV_DIR" ]; then
    echo "Creating virtual environment using uv and python version $PYTHON_VERSION ..."
    uv venv $VIRTUALENV_DIR --python $PYTHON_VERSION
fi

# Activate virtual environment and install dependencies
echo "Installing dependencies..."
source "$SCRIPT_DIR/$VIRTUALENV_DIR/bin/activate"
uv pip install -e "$SCRIPT_DIR"

# Determine Claude config path based on OS
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    CONFIG_DIR="$HOME/.config/Claude"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    CONFIG_DIR="$HOME/Library/Application Support/Claude"
else
    echo "Unsupported OS: $OSTYPE"
    exit 1
fi

CONFIG_FILE="$CONFIG_DIR/claude_desktop_config.json"

# Create config directory if it doesn't exist
mkdir -p "$CONFIG_DIR"

# Create or update Claude config
if [ -f "$CONFIG_FILE" ]; then
    echo "Claude config file already exists at $CONFIG_FILE"
    echo "Please manually add the following configuration:"
    echo ""
    echo "{"
    echo "  \"mcpServers\": {"
    echo "    \"st2-mcp\": {"
    echo "      \"command\": \"$SCRIPT_DIR/$VIRTUALENV_DIR/bin/python\","
    echo "      \"args\": [\"$SCRIPT_DIR/src/server.py\"]"
    echo "    }"
    echo "  }"
    echo "}"
else
    echo "Creating Claude config file..."
    cat > "$CONFIG_FILE" <<EOF
{
  "mcpServers": {
    "st2-mcp": {
      "command": "$SCRIPT_DIR/$VIRTUALENV_DIR/bin/python",
      "args": ["$SCRIPT_DIR/src/server.py"]
    }
  }
}
EOF
    echo "Configuration created at $CONFIG_FILE"
fi

echo ""
echo "Installation complete!"
echo "Please restart Claude desktop for the changes to take effect."
