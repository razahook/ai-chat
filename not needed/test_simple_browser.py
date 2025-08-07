#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple browser automation test to debug WebSocket communication
"""
import asyncio
import websockets
import json
import time
import sys

# Fix Unicode output issues on Windows
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())

async def test_browser_automation():
    """Simple test of browser automation via WebSocket"""
    print("🔧 Testing Browser Automation WebSocket Connection")
    print("=" * 60)
    
    ws_url = "ws://localhost:8000/ws/streaming/browser_test_session"
    
    try:
        # Connect to WebSocket
        websocket = await websockets.connect(ws_url)
        print("✅ WebSocket connection established")
        
        # Send a simple browser command
        command = "go to google.com"
        message = {
            "type": "chat_message",
            "message": command,
            "use_agents": True,
            "provider": "openrouter",
            "session_id": "browser_test_session"
        }
        
        print(f"🚀 Sending command: '{command}'")
        await websocket.send(json.dumps(message))
        print("📤 Command sent")
        
        # Collect responses for 30 seconds
        responses = []
        start_time = time.time()
        
        while time.time() - start_time < 30:
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                data = json.loads(response)
                responses.append(data)
                
                print(f"📨 Received: {data}")
                
                # Check for completion indicators
                if data.get('type') in ['completion', 'task_completed']:
                    print("🏁 Task completed!")
                    break
                elif data.get('type') == 'error':
                    print(f"❌ Error received: {data}")
                    break
                    
            except asyncio.TimeoutError:
                print("⏱️ Timeout waiting for response")
                break
            except Exception as e:
                print(f"⚠️ Error receiving data: {e}")
                break
        
        print(f"\n📊 Total responses received: {len(responses)}")
        print(f"⏱️ Test duration: {time.time() - start_time:.2f} seconds")
        
        # Close connection
        await websocket.close()
        print("🔌 WebSocket connection closed")
        
        return len(responses) > 0
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(test_browser_automation())
        print(f"\n{'✅ Test passed' if success else '❌ Test failed'}")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        sys.exit(1)