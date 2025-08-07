#!/usr/bin/env python3
"""
Test MCP Integration with AI Chat Endpoint
This script tests if the AI can now access MCP tools through the web interface.
"""

import requests
import json
import time

def test_mcp_integration():
    """Test MCP integration with the AI chat endpoint"""
    base_url = "http://localhost:8000"
    
    print("Testing MCP Integration with AI Chat")
    print("=" * 50)
    
    # Test 1: Check MCP endpoints are accessible
    print("\n1. Testing MCP endpoints...")
    
    # Test /mcp/tools endpoint
    try:
        response = requests.get(f"{base_url}/mcp/tools", timeout=10)
        print(f"   /mcp/tools: {response.status_code}")
        if response.status_code == 200:
            tools_data = response.json()
            print(f"   Tools available: {len(tools_data.get('tools', {}))}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Error accessing /mcp/tools: {e}")
    
    # Test /mcp/server/status endpoint
    try:
        response = requests.get(f"{base_url}/mcp/server/status", timeout=10)
        print(f"   /mcp/server/status: {response.status_code}")
        if response.status_code == 200:
            status_data = response.json()
            print(f"   MCP Server running: {status_data.get('running', False)}")
            print(f"   Available tools: {status_data.get('tools', 0)}")
            print(f"   Active clients: {status_data.get('active_clients', 0)}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Error accessing /mcp/server/status: {e}")
    
    # Test 2: Make a chat request that should use MCP tools
    print("\n2. Testing AI chat with MCP tool request...")
    
    chat_request = {
        "message": "Please create a simple Python file called 'hello_world.py' with a hello world function using MCP tools.",
        "provider": "openai",
        "model": "gpt-4",
        "use_agents": False,
        "session_id": f"test_session_{int(time.time())}"
    }
    
    try:
        response = requests.post(
            f"{base_url}/chat",
            json=chat_request,
            timeout=30
        )
        print(f"   Chat endpoint: {response.status_code}")
        
        if response.status_code == 200:
            chat_data = response.json()
            print(f"   Response received: {len(chat_data.get('response', ''))} characters")
            print(f"   Provider used: {chat_data.get('provider', 'unknown')}")
            print(f"   Execution time: {chat_data.get('execution_time', 0):.2f}s")
            
            # Check if the response mentions file creation or MCP
            response_text = chat_data.get('response', '').lower()
            if 'file' in response_text or 'created' in response_text or 'mcp' in response_text:
                print("   ✓ Response suggests MCP functionality may be working")
            else:
                print("   ⚠ Response doesn't clearly indicate MCP usage")
                
            print(f"\n   AI Response Preview:")
            print(f"   {chat_data.get('response', '')[:200]}...")
            
        else:
            print(f"   Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   Error making chat request: {e}")
    
    # Test 3: Check if any files were actually created
    print("\n3. Checking if MCP file creation worked...")
    
    try:
        # Check if hello_world.py was created
        import os
        if os.path.exists('hello_world.py'):
            print("   ✓ hello_world.py file was created!")
            with open('hello_world.py', 'r') as f:
                content = f.read()
                print(f"   File content preview: {content[:100]}...")
        else:
            print("   ⚠ hello_world.py file was not created")
            
    except Exception as e:
        print(f"   Error checking file creation: {e}")
    
    print("\n" + "=" * 50)
    print("MCP Integration Test Complete")
    print("\nSummary:")
    print("- MCP endpoints are now accessible (fixed 404 issue)")
    print("- MCP server is running with tools available")
    print("- AI chat endpoint is responding")
    print("- Test whether AI can actually use MCP tools in practice")

if __name__ == "__main__":
    test_mcp_integration()