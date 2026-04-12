#!/usr/bin/env python3
"""
Test script for the nmebious MCP server
"""

import asyncio
import json
import os
import random
import sys
import tempfile
from PIL import Image

# Add current directory to path to import the MCP server
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_server import make_request, config

async def test_server_connection():
    """Test basic connection to nmebious server"""
    print("🔍 Testing server connection...")
    try:
        result = await make_request("GET", "/api/config")
        print(f"✅ Connected to server successfully")
        print(f"📊 Available boards: {result.get('boards', 'N/A')}")
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

async def test_post_text():
    """Test posting text content"""
    print("\n📝 Testing text posting...")
    try:
        test_text = f"Hello from MCP test! [{random.randint(0, 999999):06d}]"
        result = await make_request("POST", "/api/submit/text", data={
            "board": "main",
            "text": test_text
        })
        print(f"✅ Text posted successfully: {result}")
        return True
    except Exception as e:
        print(f"❌ Text posting failed: {e}")
        return False

async def test_get_posts():
    """Test retrieving posts"""
    print("\n📖 Testing post retrieval...")
    try:
        result = await make_request("GET", "/api/posts/", data={"count": 5, "offset": 0})
        print(f"✅ Retrieved {len(result) if isinstance(result, list) else 'unknown'} posts")
        if isinstance(result, list) and result:
            latest_post = result[0]
            print(f"📄 Latest post: {latest_post.get('data', 'N/A')[:50]}...")
        return True
    except Exception as e:
        print(f"❌ Post retrieval failed: {e}")
        return False

async def test_post_file():
    """Test file upload"""
    print("\n🖼️ Testing file upload...")
    try:
        # Create a temporary test image
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            # Create a simple test image
            color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            img = Image.new('RGB', (100, 100), color=color)
            img.save(tmp_file.name, 'PNG')
            tmp_path = tmp_file.name
        
        # Upload the test image
        data = {"board": "main"}
        with open(tmp_path, 'rb') as f:
            files = {"file": f}
            result = await make_request("POST", "/api/submit/file", data=data, files=files)
        
        print(f"✅ File uploaded successfully: {result}")
        
        # Clean up
        os.unlink(tmp_path)
        return True
        
    except Exception as e:
        print(f"❌ File upload failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 Starting nmebious MCP server tests")
    print(f"🔗 Target server: {config.base_url}")
    print(f"🔑 API key configured: {'Yes' if config.api_key else 'No'}")
    print("=" * 50)
    
    tests = [
        ("Server Connection", test_server_connection),
        ("Text Posting", test_post_text),
        ("Post Retrieval", test_get_posts),
        ("File Upload", test_post_file),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = await test_func()
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
        
        await asyncio.sleep(1)  # Be nice to the server
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    passed = sum(results.values())
    total = len(results)
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Your MCP server should work correctly.")
    else:
        print("⚠️  Some tests failed. Check your nmebious configuration and server status.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")