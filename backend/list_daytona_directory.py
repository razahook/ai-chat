#!/usr/bin/env python3
"""
List Daytona Directory using existing MCP and Daytona integration
"""

import asyncio
import sys
import os

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from daytona_sandbox_executor import get_daytona_manager

async def list_daytona_directory():
    """
    List the contents of the Daytona sandbox directory
    """
    try:
        print("🔍 Connecting to Daytona sandbox...")
        
        # Get Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        print("📁 Listing Daytona workspace directory...")
        
        # List the root workspace directory
        result = await daytona_manager.list_directory(".")
        
        if result.success:
            print("\n✅ Daytona Directory Contents:")
            print("=" * 50)
            print(result.output)
        else:
            print(f"❌ Failed to list directory: {result.error}")
            
        # Also try listing with 'workspace' path
        print("\n📁 Listing 'workspace' directory...")
        result2 = await daytona_manager.list_directory("workspace")
        
        if result2.success:
            print("\n✅ Workspace Directory Contents:")
            print("=" * 50)
            print(result2.output)
        else:
            print(f"❌ Failed to list workspace: {result2.error}")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Starting Daytona Directory Listing...")
    asyncio.run(list_daytona_directory())
    print("\n✨ Done!")