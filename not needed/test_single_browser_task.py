#!/usr/bin/env python3
"""
Single browser task test to check if Unicode fixes resolved the automation issue
"""

import asyncio
import websockets
import json
import time

async def test_single_browser_task():
    """Test a single browser task to verify it works"""
    
    session_id = f"test_single_{int(time.time())}"
    ws_url = f"ws://localhost:8000/ws/streaming/{session_id}"
    
    print(f"Connecting to WebSocket: {ws_url}")
    
    try:
        websocket = await websockets.connect(ws_url)
        print("WebSocket connected successfully")
        
        # Send a simple browser command
        test_message = "go to google.com"
        print(f"Sending message: {test_message}")
        
        request = {
            "type": "chat_message",
            "content": test_message,
            "provider": "openrouter",
            "model": "openrouter/horizon-beta",
            "use_agents": True
        }
        
        await websocket.send(json.dumps(request))
        
        # Collect all responses
        start_time = time.time()
        all_responses = []
        
        while time.time() - start_time < 120:  # Wait up to 2 minutes
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                data = json.loads(response)
                all_responses.append(data)
                
                print(f"Response: {data.get('type', 'unknown')} - {data.get('message', '')[:100]}")
                
                # Check for completion or error
                if data.get('type') in ['browser_automation_completed', 'browser_automation_failed', 'browser_automation_error']:
                    print(f"Task completed with type: {data.get('type')}")
                    
                    if data.get('type') == 'browser_automation_completed':
                        print("SUCCESS: Browser automation completed!")
                        print(f"Result data: {data.get('data', {})}")
                        return True
                    else:
                        print(f"Browser automation failed: {data.get('message', 'Unknown error')}")
                        if 'error' in data:
                            print(f"Error details: {data['error']}")
                        return False
                    
            except asyncio.TimeoutError:
                print("Timeout waiting for more responses, ending test")
                return False
            except Exception as e:
                print(f"Response error: {e}")
                return False
        
        print("Test timeout reached")
        return False
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False
    finally:
        if websocket:
            await websocket.close()

if __name__ == "__main__":
    success = asyncio.run(test_single_browser_task())
    print(f"Test result: {'SUCCESS' if success else 'FAILED'}")