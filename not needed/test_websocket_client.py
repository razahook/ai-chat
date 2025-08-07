#!/usr/bin/env python3
"""
Simple WebSocket client to test browser automation functionality
"""

import asyncio
import websockets
import json
import time

async def test_websocket_connection():
    """Test WebSocket connection and basic functionality"""
    
    session_id = f"test_session_{int(time.time())}"
    uri = f"ws://localhost:8000/ws/streaming/{session_id}"
    
    print(f"[TEST] Connecting to WebSocket: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("[TEST] WebSocket connected successfully")
            
            # Wait for welcome message
            welcome_msg = await websocket.recv()
            welcome_data = json.loads(welcome_msg)
            print(f"[TEST] Welcome message: {welcome_data['message']}")
            print(f"[TEST] Available providers: {welcome_data['available_providers']}")
            
            # Test basic chat message (non-automation)
            print("\n[TEST] Testing basic chat message...")
            chat_message = {
                "type": "chat_message",
                "content": "Hello, can you tell me what you can do?",
                "provider": "openrouter",
                "model": "openrouter/horizon-beta", 
                "use_agents": False
            }
            
            await websocket.send(json.dumps(chat_message))
            
            # Collect responses for basic chat
            chat_responses = []
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    chat_responses.append(data)
                    
                    print(f"[TEST] Received: {data['type']}")
                    
                    if data['type'] == 'message_complete':
                        print("[TEST] Basic chat test completed")
                        break
                        
                except asyncio.TimeoutError:
                    print("[TEST] Timeout waiting for chat response")
                    break
            
            # Test browser automation command
            print("\n[TEST] Testing browser automation...")
            browser_message = {
                "type": "chat_message", 
                "content": "go to google.com",
                "provider": "openrouter",
                "model": "openrouter/horizon-beta",
                "use_agents": True
            }
            
            await websocket.send(json.dumps(browser_message))
            
            # Collect responses for browser automation
            browser_responses = []
            timeout_count = 0
            max_timeouts = 6  # Allow up to 60 seconds total
            
            while timeout_count < max_timeouts:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    browser_responses.append(data)
                    
                    print(f"[TEST] Browser response: {data['type']}")
                    if data['type'] == 'browser_screenshot':
                        print("[TEST] Screenshot received!")
                    elif data['type'] == 'browser_automation_completed':
                        print("[TEST] Browser automation completed")
                        break
                    elif data['type'] == 'message_complete':
                        print("[TEST] Message completed")
                        break
                        
                except asyncio.TimeoutError:
                    timeout_count += 1
                    print(f"[TEST] Timeout {timeout_count}/{max_timeouts} waiting for browser response")
                    if timeout_count >= max_timeouts:
                        print("[TEST] Max timeouts reached, ending browser test")
                        break
            
            print(f"\n[TEST] Total chat responses: {len(chat_responses)}")
            print(f"[TEST] Total browser responses: {len(browser_responses)}")
            
            # Analyze responses
            print("\n[TEST] Response Analysis:")
            screenshot_count = len([r for r in browser_responses if r['type'] == 'browser_screenshot'])
            automation_start_count = len([r for r in browser_responses if r['type'] == 'browser_automation_start'])
            automation_complete_count = len([r for r in browser_responses if r['type'] == 'browser_automation_completed'])
            
            print(f"[TEST] Screenshots received: {screenshot_count}")
            print(f"[TEST] Automation starts: {automation_start_count}")
            print(f"[TEST] Automation completions: {automation_complete_count}")
            
            return {
                "websocket_connection": True,
                "chat_responses": len(chat_responses),
                "browser_responses": len(browser_responses),
                "screenshots": screenshot_count,
                "automation_completed": automation_complete_count > 0
            }
            
    except Exception as e:
        print(f"[TEST] WebSocket test failed: {e}")
        return {
            "websocket_connection": False,
            "error": str(e)
        }

if __name__ == "__main__":
    result = asyncio.run(test_websocket_connection())
    print(f"\n[TEST] Final Result: {json.dumps(result, indent=2)}")