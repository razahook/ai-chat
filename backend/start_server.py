#!/usr/bin/env python3
"""
Start the backend server
"""

import uvicorn
import sys
import os

# Add current directory to path
sys.path.insert(0, '.')

if __name__ == "__main__":
    print("Starting AI Multi-Model Backend Server...")
    print("Server will be available at: http://localhost:8000")
    print("WebSocket endpoint: ws://localhost:8000/ws/streaming/{session_id}")
    print("Press Ctrl+C to stop")
    
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\nServer stopped.")
    except Exception as e:
        print(f"Server error: {e}")