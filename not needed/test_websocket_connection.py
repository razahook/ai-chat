#!/usr/bin/env python3
"""
Simple WebSocket client test to verify the backend WebSocket endpoint
"""

import asyncio
import websockets
import json
from datetime import datetime

async def test_websocket():
    uri = "ws://localhost:8000/ws/streaming/test_session_123"
    
    try:
        print(f"Connecting to {uri}...")
        
        async with websockets.connect(uri) as websocket:
            print("WebSocket connection established!")
            
            # Wait for welcome message
            try:
                welcome_msg = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                print(f"Received welcome: {welcome_msg}")
            except asyncio.TimeoutError:
                print("No welcome message received (this might be normal)")
            
            # Send a test message to test Daytona functionality
            test_message = {
                "type": "chat_message",
                "content": "Please list the current directory using Daytona tools",
                "provider": "openrouter",
                "use_agents": True
            }
            
            print(f"Sending test message: {json.dumps(test_message)}")
            await websocket.send(json.dumps(test_message))
            
            # Wait for response (with timeout)
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                print(f"Received response: {response}")
                
                # Wait for additional responses
                for i in range(5):
                    try:
                        additional_response = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                        print(f"Additional response {i+1}: {additional_response}")
                    except asyncio.TimeoutError:
                        break
                        
            except asyncio.TimeoutError:
                print("Timeout waiting for response")
            
            print("WebSocket test completed!")
            
    except websockets.exceptions.ConnectionRefused:
        print("Connection refused - WebSocket endpoint might not be available")
    except Exception as e:
        print(f"WebSocket test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Testing WebSocket connection to backend...")
    asyncio.run(test_websocket())