#!/usr/bin/env python3
"""
Trigger Daytona Sandbox Creation
This script will create a Daytona sandbox like the MCP commands did before
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Load environment variables from backend .env file
backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
env_path = os.path.join(backend_dir, '.env')
load_dotenv(env_path)

# Add backend directory to path
sys.path.append(backend_dir)

from daytona_sandbox_executor import get_daytona_manager
from sandbox_types import ExecutionRequest

async def create_and_test_sandbox():
    """
    Create a Daytona sandbox and test it with a simple command
    """
    try:
        print("🚀 Creating Daytona sandbox...")
        
        # Get Daytona manager instance (this will create a sandbox)
        daytona_manager = await get_daytona_manager()
        
        print("✅ Daytona sandbox created successfully!")
        
        # Test with a simple command
        print("🧪 Testing sandbox with simple command...")
        test_request = ExecutionRequest(
            code="print('Hello from Daytona sandbox!')",
            language="python",
            timeout=30
        )
        
        result = await daytona_manager.execute_code(test_request)
        
        if result.success:
            print(f"✅ Test successful: {result.output}")
        else:
            print(f"❌ Test failed: {result.error}")
            
        # Test directory listing
        print("📁 Testing directory listing...")
        dir_result = await daytona_manager.list_directory(".")
        
        if dir_result.success:
            print(f"✅ Directory listing successful:\n{dir_result.output}")
        else:
            print(f"❌ Directory listing failed: {dir_result.error}")
            
        print("\n🎉 Daytona sandbox is now ready for MCP commands!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Starting Daytona Sandbox Creation...")
    asyncio.run(create_and_test_sandbox())
    print("\n✨ Done!")