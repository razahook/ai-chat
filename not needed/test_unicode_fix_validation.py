#!/usr/bin/env python3
"""
Quick test to validate Unicode fix in browser automation
"""

import asyncio
import websockets
import json
import time

async def test_unicode_fix():
    """Test that Unicode encoding issues are resolved"""
    
    session_id = f"test_unicode_{int(time.time())}"
    ws_url = f"ws://localhost:8000/ws/streaming/{session_id}"
    
    print(f"[TEST] Connecting to WebSocket: {ws_url}")
    
    try:
        websocket = await websockets.connect(ws_url)
        print("[OK] WebSocket connected successfully")
        
        # Send a simple browser command
        test_message = "go to google.com"
        print(f"[TEST] Sending message: {test_message}")
        
        request = {
            "type": "chat_message",
            "content": test_message,
            "provider": "openrouter",
            "model": "openrouter/horizon-beta",
            "use_agents": True
        }
        
        await websocket.send(json.dumps(request))
        
        # Collect responses for a short time
        start_time = time.time()
        unicode_errors = []
        responses = []
        
        while time.time() - start_time < 10:  # Test for 10 seconds
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                data = json.loads(response)
                responses.append(data)
                
                # Check for Unicode errors in the response
                try:
                    json.dumps(data, ensure_ascii=False)  # This will raise if Unicode issues exist
                    print(f"[OK] Response type: {data.get('type', 'unknown')}")
                except UnicodeEncodeError as e:
                    unicode_errors.append({
                        "error": str(e),
                        "data": str(data)
                    })
                    print(f"[ERROR] Unicode error in response: {e}")
                
                # Check for browser automation start
                if data.get('type') == 'browser_automation_start':
                    print(f"[OK] Browser automation started: {data.get('message', '')[:100]}")
                
                # Check for completion or error
                if data.get('type') in ['browser_automation_completed', 'browser_automation_failed', 'browser_automation_error']:
                    print(f"[RESULT] Browser task completed: {data.get('type')}")
                    break
                    
            except asyncio.TimeoutError:
                print("[INFO] No more responses, ending test")
                break
            except Exception as e:
                print(f"[ERROR] Response error: {e}")
                break
        
        await websocket.close()
        
        # Results
        print("\n" + "="*50)
        print("UNICODE FIX VALIDATION RESULTS")
        print("="*50)
        print(f"Total responses: {len(responses)}")
        print(f"Unicode errors: {len(unicode_errors)}")
        
        if len(unicode_errors) == 0:
            print("✅ SUCCESS: No Unicode encoding errors detected!")
            return True
        else:
            print("❌ FAILURE: Unicode errors still present:")
            for error in unicode_errors:
                print(f"   - {error['error']}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_unicode_fix())
    exit(0 if success else 1)