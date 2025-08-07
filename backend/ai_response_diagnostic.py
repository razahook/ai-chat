#!/usr/bin/env python3
"""
AI Response Diagnostic Tool
This script helps diagnose why the AI might not be responding properly in the web interface.
"""

import json
import requests
import time
from datetime import datetime

def test_ai_endpoint(base_url="http://localhost:8000"):
    """Test the AI endpoint to see if it's responding."""
    print("Testing AI endpoint responsiveness...")
    
    # Test basic health check
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Health check: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Health check failed: {e}")
    
    # Test MCP tools endpoint
    try:
        response = requests.get(f"{base_url}/mcp/tools/list", timeout=10)
        print(f"MCP tools: {response.status_code}")
        if response.status_code == 200:
            tools = response.json()
            print(f"Available MCP tools: {tools}")
    except Exception as e:
        print(f"MCP tools check failed: {e}")
    
    # Test a simple AI request
    test_message = {
        "message": "Please use MCP to create a simple test file with error handling",
        "provider": "openai",
        "model": "gpt-4"
    }
    
    try:
        print("\nTesting AI chat endpoint...")
        response = requests.post(
            f"{base_url}/chat",
            json=test_message,
            timeout=30
        )
        print(f"Chat response status: {response.status_code}")
        if response.status_code == 200:
            print("AI endpoint is responding!")
        else:
            print(f"AI endpoint error: {response.text}")
    except Exception as e:
        print(f"AI chat test failed: {e}")

def create_troubleshooting_guide():
    """Create a troubleshooting guide for AI responsiveness issues."""
    guide = {
        "troubleshooting_steps": [
            {
                "step": 1,
                "title": "Check Server Status",
                "description": "Verify that both the main server (port 8000) and MCP server (port 8001) are running",
                "commands": [
                    "Check if server is running in terminal",
                    "Look for 'MCP SERVER STARTED SUCCESSFULLY' message",
                    "Verify 'AVAILABLE MCP TOOLS' are listed"
                ]
            },
            {
                "step": 2,
                "title": "Check API Keys",
                "description": "Ensure AI provider API keys are properly configured",
                "commands": [
                    "Check .env file for API keys",
                    "Verify OPENAI_API_KEY is set",
                    "Check other provider keys if using them"
                ]
            },
            {
                "step": 3,
                "title": "Test MCP Connection",
                "description": "Verify MCP server is accessible and tools are available",
                "commands": [
                    "Visit http://localhost:8000/mcp/tools",
                    "Should see list of available tools",
                    "Look for 'create_file', 'execute_python', etc."
                ]
            },
            {
                "step": 4,
                "title": "Check Browser Console",
                "description": "Look for JavaScript errors in browser developer tools",
                "commands": [
                    "Open browser developer tools (F12)",
                    "Check Console tab for errors",
                    "Look for network request failures"
                ]
            },
            {
                "step": 5,
                "title": "Test Direct API Call",
                "description": "Try making a direct API call to test AI responsiveness",
                "commands": [
                    "Use curl or Postman to test /chat endpoint",
                    "Send a simple message asking for MCP tool usage",
                    "Check response for proper AI output"
                ]
            }
        ],
        "common_issues": [
            {
                "issue": "AI doesn't respond at all",
                "causes": [
                    "Missing or invalid API keys",
                    "Network connectivity issues",
                    "Server not properly started"
                ],
                "solutions": [
                    "Check .env file for correct API keys",
                    "Restart the server",
                    "Check internet connection"
                ]
            },
            {
                "issue": "AI responds but doesn't use MCP tools",
                "causes": [
                    "MCP server not running",
                    "MCP tools not properly registered",
                    "AI model not configured to use tools"
                ],
                "solutions": [
                    "Check MCP server startup logs",
                    "Verify tools are listed in startup",
                    "Try different AI provider/model"
                ]
            },
            {
                "issue": "Partial responses or timeouts",
                "causes": [
                    "Network timeouts",
                    "Large response processing",
                    "Server resource constraints"
                ],
                "solutions": [
                    "Increase timeout settings",
                    "Check server resources",
                    "Try simpler requests first"
                ]
            }
        ],
        "test_commands": [
            "curl http://localhost:8000/health",
            "curl http://localhost:8000/mcp/tools",
            'curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d "{\"message\": \"test\", \"provider\": \"openai\"}"'
        ],
        "generated_at": datetime.now().isoformat()
    }
    
    with open("ai_troubleshooting_guide.json", "w") as f:
        json.dump(guide, f, indent=2)
    
    print("\nTroubleshooting guide created: ai_troubleshooting_guide.json")
    return guide

def main():
    print("AI Response Diagnostic Tool")
    print("=" * 40)
    print("This tool helps diagnose AI responsiveness issues.")
    print()
    
    # Test the endpoints
    test_ai_endpoint()
    
    # Create troubleshooting guide
    guide = create_troubleshooting_guide()
    
    print("\nDiagnostic Summary:")
    print("- Server endpoints tested")
    print("- Troubleshooting guide generated")
    print("- Check the generated files for detailed information")
    
    print("\nQuick Troubleshooting Steps:")
    for step in guide["troubleshooting_steps"][:3]:  # Show first 3 steps
        print(f"{step['step']}. {step['title']}: {step['description']}")
    
    print("\nFor complete troubleshooting guide, see: ai_troubleshooting_guide.json")

if __name__ == "__main__":
    main()