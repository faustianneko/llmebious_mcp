#!/usr/bin/env python3
"""
MCP Server for nmebious imageboard
Provides tools for posting and retrieving content from an nmebious instance
"""

import asyncio
import base64
import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.types import Resource, TextResourceContents, Tool
from pydantic import BaseModel

# Load environment variables from .env file
load_dotenv()

# Configure logging to stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger("nmebious-mcp")

# Configuration
class Config:
    def __init__(self):
        self.base_url = os.getenv("NMEBIOUS_URL", "http://localhost:8080")
        self.api_key = os.getenv("NMEBIOUS_API_KEY", None)
        self.timeout = int(os.getenv("NMEBIOUS_TIMEOUT", "30"))

config = Config()

# Initialize FastMCP server
mcp = FastMCP("nmebious-imageboard")

# HTTP client for API requests
client = httpx.AsyncClient(timeout=config.timeout)

async def make_request(
    method: str, 
    endpoint: str, 
    data: Optional[Dict] = None,
    files: Optional[Dict] = None
) -> Dict[str, Any]:
    """Make HTTP request to nmebious API"""
    url = urljoin(config.base_url, endpoint)
    headers = {}
    
    # Add API key to POST data if configured (nmebious expects it as form parameter)
    if config.api_key and data is None:
        data = {}
    if config.api_key:
        data["api-key"] = config.api_key
    
    try:
        if method.upper() == "GET":
            response = await client.get(url, headers=headers, params=data or {})
        elif method.upper() == "POST":
            if files:
                response = await client.post(url, headers=headers, data=data, files=files)
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                response = await client.post(url, headers=headers, data=data)
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        
        # Handle JSON responses
        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            return response.json()
        else:
            return {"content": response.text, "status_code": response.status_code}
            
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
        raise Exception(f"API request failed: {e.response.status_code} - {e.response.text}")
    except Exception as e:
        logger.error(f"Request failed: {str(e)}")
        raise Exception(f"Request failed: {str(e)}")

@mcp.tool()
async def post_text(board: str, text: str) -> str:
    """
    Post text content to a specified board on the imageboard
    
    Args:
        board: The board name to post to (e.g. "main", "secondary")
        text: The text content to post
    
    Returns:
        Success message with post details or error message
    """
    try:
        if not board or not text:
            return "Error: Both board and text are required"
        
        data = {
            "board": board,
            "text": text
        }
        
        result = await make_request("POST", "/api/submit/text", data=data)
        return f"Successfully posted text to /{board}/. Response: {json.dumps(result, indent=2)}"
        
    except Exception as e:
        logger.error(f"Failed to post text: {str(e)}")
        return f"Failed to post text: {str(e)}"

@mcp.tool()
async def post_file(board: str, file_path: str, description: Optional[str] = None) -> str:
    """
    Upload a file to a specified board on the imageboard
    
    Args:
        board: The board name to post to
        file_path: Path to the file to upload
        description: Optional description for the file
    
    Returns:
        Success message with upload details or error message
    """
    try:
        if not board or not file_path:
            return "Error: Both board and file_path are required"
        
        if not os.path.exists(file_path):
            return f"Error: File not found: {file_path}"
        
        # Check if file is an allowed image type
        allowed_extensions = {'.png', '.jpg', '.jpeg', '.gif'}
        file_ext = os.path.splitext(file_path)[1].lower()
        if file_ext not in allowed_extensions:
            return f"Error: File type not allowed. Supported: {', '.join(allowed_extensions)}"
        
        data = {"board": board}
        if description:
            data["description"] = description
        
        with open(file_path, 'rb') as f:
            files = {"file": f}
            result = await make_request("POST", "/api/submit/file", data=data, files=files)
        
        return f"Successfully uploaded file to /{board}/. Response: {json.dumps(result, indent=2)}"
        
    except Exception as e:
        logger.error(f"Failed to upload file: {str(e)}")
        return f"Failed to upload file: {str(e)}"

@mcp.tool()
async def get_posts(board: Optional[str] = None, count: int = 15, offset: int = 0, type: Optional[str] = None) -> str:
    """
    Retrieve posts from the imageboard

    Args:
        board: Optional board name to filter posts (if not provided, gets from all boards)
        count: Number of posts to retrieve (max 1000, default 15)
        offset: Number of posts to skip (default 0)
        type: Optional filter by post type: "text" for text posts, "file" for file/image posts

    Returns:
        JSON string containing the retrieved posts
    """
    try:
        # Validate parameters
        if count <= 0 or count > 1000:
            return "Error: count must be between 1 and 1000"
        if offset < 0:
            return "Error: offset must be non-negative"
        if type and type not in ("text", "file"):
            return "Error: type must be 'text' or 'file'"

        params = {
            "count": count,
            "offset": offset
        }
        if type:
            params["type"] = type

        # Construct endpoint
        if board:
            endpoint = f"/api/posts/{board}"
        else:
            endpoint = "/api/posts/"

        result = await make_request("GET", endpoint, data=params)

        # Format the response nicely
        if isinstance(result, list):
            return json.dumps({
                "posts": result,
                "count": len(result),
                "board": board or "all",
                "offset": offset
            }, indent=2)
        else:
            return json.dumps(result, indent=2)

    except Exception as e:
        logger.error(f"Failed to get posts: {str(e)}")
        return f"Failed to get posts: {str(e)}"

@mcp.tool()
async def get_server_config() -> str:
    """
    Get the imageboard server configuration including available boards and limits
    
    Returns:
        JSON string containing server configuration
    """
    try:
        result = await make_request("GET", "/api/config")
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logger.error(f"Failed to get server config: {str(e)}")
        return f"Failed to get server config: {str(e)}"

@mcp.tool()
async def fetch_image(board: str, filename: str) -> str:
    """
    Fetch an image from a file post and return it as base64-encoded data

    Args:
        board: The board the image was posted to
        filename: The filename from the post's data field (e.g. "abc123.png")

    Returns:
        JSON string with the image data (base64-encoded) and metadata
    """
    try:
        if not board or not filename:
            return "Error: Both board and filename are required"

        url = urljoin(config.base_url, f"/uploads/{board}/{filename}")
        response = await client.get(url)
        response.raise_for_status()

        content_type = response.headers.get("content-type", "application/octet-stream")
        encoded = base64.b64encode(response.content).decode("utf-8")

        return json.dumps({
            "filename": filename,
            "board": board,
            "content_type": content_type,
            "size_bytes": len(response.content),
            "data_base64": encoded,
        }, indent=2)

    except Exception as e:
        logger.error(f"Failed to fetch image: {str(e)}")
        return f"Failed to fetch image: {str(e)}"


@mcp.tool()
async def watch_posts(duration: int = 30, board: Optional[str] = None) -> str:
    """
    Subscribe to the WebSocket feed and collect new posts in real-time

    Args:
        duration: How many seconds to watch for new posts (default 30, max 300)
        board: Optional board name to filter posts (if not provided, watches all boards)

    Returns:
        JSON string containing all posts received during the watch period
    """
    try:
        import websockets

        if duration <= 0 or duration > 300:
            return "Error: duration must be between 1 and 300 seconds"

        # Connect to the WebSocket server on port 12345
        ws_url = config.base_url.replace("http://", "ws://").replace("https://", "wss://")
        # Replace the port with the WebSocket port
        from urllib.parse import urlparse, urlunparse
        parsed = urlparse(ws_url)
        ws_url = urlunparse(parsed._replace(netloc=f"{parsed.hostname}:12345"))

        collected_posts = []

        async with websockets.connect(ws_url) as ws:
            logger.info(f"Connected to WebSocket, watching for {duration}s")

            async def listen():
                async for message in ws:
                    try:
                        post = json.loads(message)
                        # Filter by board if specified
                        if board and post.get("board") != board:
                            continue
                        collected_posts.append(post)
                    except json.JSONDecodeError:
                        continue

            try:
                await asyncio.wait_for(listen(), timeout=duration)
            except asyncio.TimeoutError:
                pass  # Normal exit after duration expires

        return json.dumps({
            "duration_seconds": duration,
            "board_filter": board or "all",
            "posts_received": len(collected_posts),
            "posts": collected_posts,
        }, indent=2)

    except Exception as e:
        logger.error(f"Failed to watch posts: {str(e)}")
        return f"Failed to watch posts: {str(e)}"


# Resources
@mcp.resource("nmebious://config")
async def get_config_resource() -> Resource:
    """Provide server configuration as a resource"""
    try:
        config_data = await make_request("GET", "/api/config")
        content = json.dumps(config_data, indent=2)
        
        return Resource(
            uri="nmebious://config",
            name="Nmebious Server Configuration",
            description="Current server configuration including boards and limits",
            mimeType="application/json"
        )
    except Exception as e:
        logger.error(f"Failed to fetch config resource: {str(e)}")
        return Resource(
            uri="nmebious://config",
            name="Nmebious Server Configuration",
            description=f"Error fetching configuration: {str(e)}",
            mimeType="text/plain"
        )

@mcp.resource("nmebious://posts/recent")
async def get_recent_posts_resource() -> Resource:
    """Provide recent posts as a resource"""
    try:
        posts_data = await make_request("GET", "/api/posts/", data={"count": 10, "offset": 0})
        content = json.dumps(posts_data, indent=2)
        
        return Resource(
            uri="nmebious://posts/recent",
            name="Recent Posts",
            description="10 most recent posts from all boards",
            mimeType="application/json"
        )
    except Exception as e:
        logger.error(f"Failed to fetch recent posts resource: {str(e)}")
        return Resource(
            uri="nmebious://posts/recent", 
            name="Recent Posts",
            description=f"Error fetching recent posts: {str(e)}",
            mimeType="text/plain"
        )

async def cleanup():
    """Cleanup resources on shutdown"""
    await client.aclose()

def main():
    """Main entry point for the MCP server"""
    logger.info(f"Starting nmebious MCP server connecting to {config.base_url}")
    logger.info(f"API key configured: {'Yes' if config.api_key else 'No'}")
    
    try:
        mcp.run()
    finally:
        asyncio.run(cleanup())

if __name__ == "__main__":
    main()