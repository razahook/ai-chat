"""
Startup Script with Daytona Sandbox Pre-Spin
Starts the backend server with pre-spun Daytona sandbox for optimal AI agent performance
"""

import asyncio
import logging
import os
import sys
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logger = logging.getLogger(__name__)

async def startup_with_pre_spin():
    """Start server with pre-spun Daytona sandbox"""
    
    print("🚀 AI Agent Backend with Pre-Spun Daytona Sandbox")
    print("=" * 60)
    print(f"📅 Starting at: {datetime.now().isoformat()}")
    print()
    
    # 1. Pre-spin Daytona sandbox
    print("🏗️  STEP 1: Pre-spinning Daytona sandbox...")
    try:
        from daytona_pre_spin import pre_spin_sandbox
        
        sandbox_result = await pre_spin_sandbox(workspace_setup=True)
        
        if sandbox_result["success"]:
            print("✅ Sandbox pre-spin SUCCESS!")
            print(f"   📋 Sandbox ID: {sandbox_result['sandbox_info']['sandbox_id']}")
            print(f"   ⏱️  Init time: {sandbox_result['sandbox_info']['initialization_time']:.2f}s")
        else:
            print(f"❌ Sandbox pre-spin FAILED: {sandbox_result['error']}")
            print("⚠️  Server will start but agents may have degraded performance")
    
    except Exception as e:
        print(f"❌ Sandbox pre-spin ERROR: {e}")
        print("⚠️  Server will start but agents may have degraded performance")
    
    print()
    
    # 2. Start the main server
    print("🖥️  STEP 2: Starting FastAPI server...")
    
    try:
        import uvicorn
        from main import app
        
        print("✅ Server modules loaded")
        print("🌐 Starting server on http://0.0.0.0:8000")
        print()
        print("🤖 AI Agents ready with tool access!")
        print("📚 Available endpoints:")
        print("   • POST /agents/tools/execute - Execute tasks with tool-enabled agents")
        print("   • POST /sandbox/pre-spin - Pre-spin Daytona sandbox")
        print("   • GET /sandbox/status - Check sandbox status")
        print("   • GET /health - Server health check")
        print()
        print("=" * 60)
        
        # Start server
        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            reload=False  # Disable reload to maintain sandbox state
        )
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        print("\n🛑 Server shutdown requested")
    except Exception as e:
        print(f"\n❌ Server startup failed: {e}")
        raise

def main():
    """Main entry point"""
    try:
        asyncio.run(startup_with_pre_spin())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"\n💥 Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()