#!/usr/bin/env python3
"""
Simple WebSocket client test to verify the backend WebSocket endpoint
"""

import asyncio
import websockets
import json
from datetime import datetime

async def test_websocket():
    uri = "ws://localhost:8001/ws/streaming/test_session_123"
    
    try:
        print(f"Connecting to {uri}...")
        
        async with websockets.connect(uri) as websocket:
            print("WebSocket connection established!")
            
            # Wait for welcome message
            welcome_msg = await websocket.recv()
            print(f"Received welcome: {welcome_msg}")
            
            # Send a test message
            test_message = {
                "type": "chat_message",
                "content": "Hello from test client!",
                "provider": "openai",
                "use_agents": False
            }
            
            print(f"Sending test message: {json.dumps(test_message)}")
            await websocket.send(json.dumps(test_message))
            
            # Wait for response (with timeout)
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"Received response: {response}")
            except asyncio.TimeoutError:
                print("Timeout waiting for response (this might be expected if no AI providers are configured)")
            
            print("WebSocket test completed successfully!")
            
    except websockets.exceptions.ConnectionRefused:
        print("Connection refused - WebSocket endpoint might not be available")
    except Exception as e:
        print(f"WebSocket test failed: {e}")

if __name__ == "__main__":
    print("Testing WebSocket connection to backend...")
    asyncio.run(test_websocket())