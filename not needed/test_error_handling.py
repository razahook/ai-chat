#!/usr/bin/env python3
"""
Test error handling in the browser automation system
"""

import asyncio
import websockets
import json
import time

async def test_error_handling():
    """Test error handling with invalid commands"""
    
    session_id = f"error_test_session_{int(time.time())}"
    uri = f"ws://localhost:8000/ws/streaming/{session_id}"
    
    print(f"[ERROR_TEST] Connecting to WebSocket: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("[ERROR_TEST] WebSocket connected successfully")
            
            # Wait for welcome message
            welcome_msg = await websocket.recv() 
            welcome_data = json.loads(welcome_msg)
            print(f"[ERROR_TEST] Welcome message received")
            
            # Test invalid browser command
            print("\n[ERROR_TEST] Testing invalid browser command...")
            invalid_message = {
                "type": "chat_message",
                "content": "go to invalid-website-that-does-not-exist.fake",
                "provider": "openrouter", 
                "model": "openrouter/horizon-beta",
                "use_agents": True
            }
            
            await websocket.send(json.dumps(invalid_message))
            
            # Collect error responses
            error_responses = []
            timeout_count = 0
            max_timeouts = 6
            
            while timeout_count < max_timeouts:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    error_responses.append(data)
                    
                    print(f"[ERROR_TEST] Response: {data['type']}")
                    
                    if data['type'] == 'browser_automation_error':
                        print("[ERROR_TEST] Browser automation error detected!")
                        print(f"[ERROR_TEST] Error message: {data.get('message', 'No message')}")
                        break
                    elif data['type'] == 'browser_automation_failed':
                        print("[ERROR_TEST] Browser automation failed detected!")
                        break
                    elif data['type'] == 'message_complete':
                        print("[ERROR_TEST] Message completed")
                        break
                        
                except asyncio.TimeoutError:
                    timeout_count += 1
                    print(f"[ERROR_TEST] Timeout {timeout_count}/{max_timeouts}")
                    if timeout_count >= max_timeouts:
                        break
            
            # Test malformed browser command
            print("\n[ERROR_TEST] Testing malformed browser command...")
            malformed_message = {
                "type": "chat_message",
                "content": "browser command with no actual instructions just random text",
                "provider": "openrouter",
                "model": "openrouter/horizon-beta", 
                "use_agents": True
            }
            
            await websocket.send(json.dumps(malformed_message))
            
            # Collect malformed responses 
            malformed_responses = []
            timeout_count = 0
            
            while timeout_count < max_timeouts:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(response)
                    malformed_responses.append(data)
                    
                    print(f"[ERROR_TEST] Malformed response: {data['type']}")
                    
                    if data['type'] in ['browser_automation_error', 'browser_automation_failed', 'message_complete']:
                        break
                        
                except asyncio.TimeoutError:
                    timeout_count += 1
                    print(f"[ERROR_TEST] Malformed timeout {timeout_count}/{max_timeouts}")
                    if timeout_count >= max_timeouts:
                        break
            
            print(f"\n[ERROR_TEST] Total invalid responses: {len(error_responses)}")
            print(f"[ERROR_TEST] Total malformed responses: {len(malformed_responses)}")
            
            # Analyze error handling
            error_count = len([r for r in error_responses if 'error' in r['type']])
            failed_count = len([r for r in error_responses if 'failed' in r['type']])
            
            return {
                "error_handling_test": True,
                "invalid_command_responses": len(error_responses),
                "malformed_command_responses": len(malformed_responses),
                "error_messages_detected": error_count,
                "failed_messages_detected": failed_count,
                "proper_error_handling": error_count > 0 or failed_count > 0
            }
            
    except Exception as e:
        print(f"[ERROR_TEST] Test failed: {e}")
        return {
            "error_handling_test": False,
            "error": str(e)
        }

if __name__ == "__main__":
    result = asyncio.run(test_error_handling())
    print(f"\n[ERROR_TEST] Final Result: {json.dumps(result, indent=2)}")