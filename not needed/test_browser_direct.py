#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Direct browser automation test via WebSocket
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

async def test_direct_browser_automation():
    """Test browser automation without use_agents flag"""
    print("🔧 Testing Direct Browser Automation")
    print("=" * 60)
    
    ws_url = "ws://localhost:8000/ws/streaming/browser_direct_test"
    
    try:
        # Connect to WebSocket
        websocket = await websockets.connect(ws_url)
        print("✅ WebSocket connection established")
        
        # Send a browser command WITHOUT use_agents flag
        command = "go to google.com"
        message = {
            "type": "chat_message",
            "content": command,  # Changed from "message" to "content"
            "provider": "openrouter",
            "session_id": "browser_direct_test"
            # Note: NO use_agents flag - should still trigger browser automation
        }
        
        print(f"🚀 Sending browser command: '{command}'")
        await websocket.send(json.dumps(message))
        print("📤 Command sent")
        
        # Collect responses
        responses = []
        start_time = time.time()
        
        while time.time() - start_time < 45:  # Wait up to 45 seconds
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                data = json.loads(response)
                responses.append(data)
                
                # Print different message types
                msg_type = data.get('type', 'unknown')
                
                if msg_type == 'browser_automation_start':
                    print(f"🚀 Browser automation started: {data.get('message', '')}")
                    print(f"   Command type: {data.get('command_type', 'unknown')}")
                    print(f"   Model: {data.get('model', 'unknown')}")
                elif msg_type == 'browser_automation_completed':
                    print(f"✅ Browser automation completed!")
                    print(f"   Result: {data.get('data', {})}")
                    break
                elif msg_type == 'browser_automation_failed':
                    print(f"❌ Browser automation failed: {data.get('error', 'Unknown error')}")
                    break
                elif msg_type == 'browser_automation_error':
                    print(f"💥 Browser automation error: {data.get('error', 'Unknown error')}")
                    break
                elif msg_type == 'system':
                    print(f"🔧 System: {data.get('message', '')}")
                elif msg_type in ['message_start', 'message_chunk', 'message_complete']:
                    # This means it fell back to regular AI processing
                    if msg_type == 'message_start':
                        print("⚠️ Falling back to regular AI processing (browser automation not triggered)")
                    elif msg_type == 'message_complete':
                        print(f"🤖 AI Response: {data.get('data', {}).get('content', '')}")
                        break
                else:
                    print(f"📨 {msg_type}: {str(data)[:100]}...")
                    
            except asyncio.TimeoutError:
                print("⏱️ Timeout waiting for response")
                break
            except Exception as e:
                print(f"⚠️ Error receiving data: {e}")
                break
        
        print(f"\n📊 Total responses: {len(responses)}")
        print(f"⏱️ Test duration: {time.time() - start_time:.2f} seconds")
        
        # Determine if browser automation was triggered
        browser_automation_triggered = any(
            r.get('type', '').startswith('browser_automation') for r in responses
        )
        
        print(f"🎯 Browser automation triggered: {'✅ Yes' if browser_automation_triggered else '❌ No'}")
        
        # Close connection
        await websocket.close()
        print("🔌 WebSocket connection closed")
        
        return browser_automation_triggered
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(test_direct_browser_automation())
        print(f"\n{'✅ Test passed' if success else '❌ Test failed'}")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        sys.exit(1)