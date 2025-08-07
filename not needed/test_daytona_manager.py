#!/usr/bin/env python3
"""
Test script for DaytonaSandboxManager functionality
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from daytona_sandbox_executor import DaytonaSandboxManager
from sandbox_types import ExecutionRequest

async def test_daytona_manager():
    """Test the DaytonaSandboxManager with various operations"""
    try:
        print("🚀 Initializing DaytonaSandboxManager...")
        manager = DaytonaSandboxManager()
        
        print("📝 Testing Python code execution...")
        request = ExecutionRequest(
            code='print("Hello from Daytona Manager!"); result = 2 + 3; print(f"2 + 3 = {result}")',
            language='python',
            timeout=30
        )
        
        result = await manager.execute_code(request)
        print(f"✅ Execution successful: {result.success}")
        print(f"📤 Output: {result.output}")
        if result.error:
            print(f"❌ Error: {result.error}")
        
        print("\n📁 Testing file operations...")
        
        # Test file creation
        file_result = await manager.create_file(
            "test_file.py", 
            'print("This is a test file")\nprint("File created successfully!")'
        )
        print(f"📝 File creation: {file_result.success}")
        
        # Test file reading
        read_result = await manager.read_file("test_file.py")
        print(f"📖 File reading: {read_result.success}")
        if read_result.success:
            print(f"📄 File content preview: {read_result.output[:100]}...")
        
        # Test directory listing
        list_result = await manager.list_directory(".")
        print(f"📂 Directory listing: {list_result.success}")
        
        print("\n🧹 Cleaning up...")
        await manager.cleanup()
        print("✅ Test completed successfully!")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = asyncio.run(test_daytona_manager())
    sys.exit(0 if success else 1)