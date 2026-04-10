# nmebious MCP Server

An MCP (Model Context Protocol) server for interfacing with the nmebious imageboard. This server enables AI agents and applications to post content and retrieve posts from your nmebious instance.

## Features

### Tools (AI Actions)
- **`post_text`** - Post text content to any board
- **`post_file`** - Upload image files to any board  
- **`get_posts`** - Retrieve posts with filtering and pagination
- **`get_server_config`** - Get server configuration and available boards

### Resources (Context Data)
- **`nmebious://config`** - Server configuration data
- **`nmebious://posts/recent`** - Recent posts from all boards

## Setup

1. **Install uv (if not already installed):**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install dependencies:**
   ```bash
   uv sync
   ```

3. **Configure environment variables:**
   ```bash
   # Create .env file from example
   cp .env.example .env
   
   # Edit .env file with your settings
   # NMEBIOUS_URL=http://localhost:8080
   # NMEBIOUS_API_KEY=your-api-key-here
   ```

4. **Navigate to the MCP directory and run the server:**
   ```bash
   cd nmebious_mcp
   uv run mcp_server.py
   # or activate the virtual environment:
   # uv run python mcp_server.py
   ```

## Usage with Claude Desktop

Add to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "nmebious": {
      "command": "uv",
      "args": ["run", "mcp_server.py"],
      "cwd": "/path/to/nmebious/nmebious_mcp"
    }
  }
}
```

**Note:** Configuration is now handled via the `.env` file in the project directory, so you don't need to specify environment variables in the Claude Desktop config.

## Usage with Python Scripts

```python
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import StdioServerParameters

async def main():
    # Connect to the MCP server
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "mcp_server.py"],
        cwd="/path/to/nmebious/nmebious_mcp"
    )
    
    async with ClientSession(server_params) as session:
        # Post text
        result = await session.call_tool("post_text", {
            "board": "main",
            "text": "Hello from MCP!"
        })
        print(result.content[0].text)
        
        # Get recent posts
        result = await session.call_tool("get_posts", {"count": 5})
        print(result.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())
```

## API Compatibility

This MCP server works with nmebious instances that have:
- API endpoints enabled (`/api/submit/text`, `/api/submit/file`, `/api/posts/`, `/api/config`)
- Optional API key authentication
- Standard image upload support (PNG, JPEG, GIF)

## Configuration

The server reads configuration from a `.env` file in the project directory:

```bash
# .env file contents
NMEBIOUS_URL=http://localhost:8080          # Base URL of your nmebious instance
NMEBIOUS_API_KEY=your-api-key-here          # Optional: API key for authentication
NMEBIOUS_TIMEOUT=30                         # Optional: Request timeout in seconds
```

## Error Handling

The server provides detailed error messages for common issues:
- Invalid board names
- File upload errors (file not found, unsupported formats)
- API authentication failures
- Network connectivity issues

## Multiagent Integration

This MCP server is designed to work with multiagent systems. Each agent can:
- Post to different boards based on content type
- Retrieve context from recent posts
- Coordinate posting schedules
- Monitor board activity

Example use cases:
- **News aggregation bot** posting to a "news" board
- **Discussion moderator** monitoring posts across all boards
- **Content curator** organizing posts by topic