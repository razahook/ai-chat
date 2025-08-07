#!/usr/bin/env python3
"""
Test Daytona Volume Management
Demonstrates creating, mounting, and deleting volumes as per documentation
"""

import os
import sys
import asyncio
from daytona_sandbox_executor import DaytonaSandboxManager

async def test_volume_operations():
    """Test complete volume lifecycle"""
    print("🧪 Testing Daytona Volume Operations...")
    
    # Initialize manager
    manager = DaytonaSandboxManager()
    
    try:
        # 1. Create a volume
        print("\n📦 Creating volume 'test-volume'...")
        volume_result = await manager.create_volume("test-volume")
        print(f"Volume creation result: {volume_result}")
        
        if not volume_result["success"]:
            print("❌ Failed to create volume")
            return
            
        volume_id = volume_result["volume_id"]
        print(f"✅ Volume created with ID: {volume_id}")
        
        # 2. List volumes
        print("\n📋 Listing all volumes...")
        volumes_result = await manager.list_volumes()
        print(f"Volumes list: {volumes_result}")
        
        # 3. Create sandbox with volume mounted
        print("\n🏗️ Creating sandbox with volume mounted...")
        sandbox_result = await manager.create_sandbox_with_volume(
            volume_id=volume_id,
            mount_path="/home/daytona/volume"
        )
        print(f"Sandbox creation result: {sandbox_result}")
        
        if not sandbox_result["success"]:
            print("❌ Failed to create sandbox with volume")
            return
            
        sandbox_id = sandbox_result["sandbox_id"]
        print(f"✅ Sandbox created with ID: {sandbox_id}")
        
        # 4. Test writing to volume
        print("\n📝 Writing test file to volume...")
        write_result = await manager.create_file(
            "/home/daytona/volume/test_file.txt",
            "Hello from persistent volume!\nThis file should persist beyond sandbox lifecycle."
        )
        print(f"File write result: {write_result}")
        
        # Check write result
        if hasattr(write_result, 'success'):
            write_success = write_result.success
        elif isinstance(write_result, dict):
            write_success = write_result.get("success", False)
        else:
            write_success = False
            
        if not write_success:
            print("❌ Failed to write file to volume")
            return
        
        # 5. Read from volume
        print("\n📖 Reading test file from volume...")
        read_result = await manager.read_file("/home/daytona/volume/test_file.txt")
        print(f"File read result: {read_result}")
        
        # 6. List volume contents
        print("\n📂 Listing volume contents...")
        list_result = await manager.list_directory("/home/daytona/volume")
        print(f"Volume contents: {list_result}")
        
        # 7. Clean up sandbox (volume should persist)
        print("\n🧹 Cleaning up sandbox (volume persists)...")
        await manager.cleanup()
        print("✅ Sandbox cleaned up")
        
        # 8. Create new sandbox with same volume to verify persistence
        print("\n🔄 Creating new sandbox with same volume...")
        new_sandbox_result = await manager.create_sandbox_with_volume(
            volume_id=volume_id,
            mount_path="/home/daytona/volume"
        )
        print(f"New sandbox result: {new_sandbox_result}")
        
        if new_sandbox_result["success"]:
            # 9. Verify file still exists
            print("\n🔍 Verifying file persistence...")
            persist_check = await manager.read_file("/home/daytona/volume/test_file.txt")
            print(f"Persistence check: {persist_check}")
            
            if hasattr(persist_check, 'success') and persist_check.success:
                print("✅ Volume persistence verified!")
            elif isinstance(persist_check, dict) and persist_check.get("success"):
                print("✅ Volume persistence verified!")
            else:
                print("❌ Volume persistence failed")
        
        # 10. Final cleanup
        print("\n🧹 Final cleanup...")
        await manager.cleanup()
        
        # 11. Delete volume
        print("\n🗑️ Deleting volume...")
        delete_result = await manager.delete_volume(volume_name="test-volume")
        print(f"Volume deletion result: {delete_result}")
        
        print("\n🎉 Volume operations test completed!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Ensure cleanup
        try:
            await manager.cleanup()
        except:
            pass

if __name__ == "__main__":
    # Check environment
    if not os.getenv("DAYTONA_API_KEY"):
        print("❌ DAYTONA_API_KEY environment variable not set")
        sys.exit(1)
        
    if not os.getenv("DAYTONA_API_URL"):
        print("❌ DAYTONA_API_URL environment variable not set")
        sys.exit(1)
    
    print(f"🔑 Using API URL: {os.getenv('DAYTONA_API_URL')}")
    print(f"🎯 Using target: {os.getenv('DAYTONA_TARGET', 'us')}")
    
    # Run the test
    asyncio.run(test_volume_operations())