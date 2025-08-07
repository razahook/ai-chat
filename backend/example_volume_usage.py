#!/usr/bin/env python3
"""
Example: Daytona Volume Usage
Demonstrates how to use Daytona volumes for persistent storage
"""

import os
import asyncio
from daytona_sandbox_executor import DaytonaSandboxManager

async def example_volume_workflow():
    """Example workflow showing volume usage"""
    print("📦 Daytona Volume Example")
    print("=" * 50)
    
    # Initialize manager
    manager = DaytonaSandboxManager()
    
    try:
        # Step 1: Create a volume
        print("\n1️⃣ Creating volume 'my-data-volume'...")
        volume_result = await manager.create_volume("my-data-volume")
        
        if not volume_result["success"]:
            print(f"❌ Failed to create volume: {volume_result['error']}")
            return
            
        volume_id = volume_result["volume_id"]
        print(f"✅ Volume created: {volume_id}")
        
        # Step 2: Create sandbox with volume mounted
        print("\n2️⃣ Creating sandbox with volume mounted...")
        sandbox_result = await manager.create_sandbox_with_volume(
            volume_id=volume_id,
            mount_path="/home/daytona/data"
        )
        
        if not sandbox_result["success"]:
            print(f"❌ Failed to create sandbox: {sandbox_result['error']}")
            return
            
        print(f"✅ Sandbox created: {sandbox_result['sandbox_id']}")
        
        # Step 3: Store data in volume
        print("\n3️⃣ Storing data in volume...")
        data_content = """# My Project Data

This file is stored in a persistent Daytona volume.
It will survive sandbox restarts and can be shared between sandboxes.

## Features:
- Persistent storage
- Cross-sandbox sharing
- FUSE-based mounting

## Limitations:
- Not suitable for databases requiring block storage
- Slower than local filesystem
"""
        
        write_result = await manager.create_file(
            "/home/daytona/data/project_info.md",
            data_content
        )
        
        if write_result.success:
            print("✅ Data stored successfully")
        else:
            print(f"❌ Failed to store data: {write_result.error}")
        
        # Step 4: Create additional files
        print("\n4️⃣ Creating additional files...")
        config_content = """{
  "project": "my-awesome-project",
  "version": "1.0.0",
  "persistent": true,
  "storage": "daytona-volume"
}"""
        
        await manager.create_file(
            "/home/daytona/data/config.json",
            config_content
        )
        
        # Step 5: List volume contents
        print("\n5️⃣ Listing volume contents...")
        list_result = await manager.list_directory("/home/daytona/data")
        if list_result.success:
            print("📂 Volume contents:")
            print(list_result.output)
        
        # Step 6: Demonstrate persistence by cleaning up sandbox
        print("\n6️⃣ Cleaning up sandbox (data persists in volume)...")
        await manager.cleanup()
        print("✅ Sandbox cleaned up")
        
        # Step 7: Create new sandbox with same volume
        print("\n7️⃣ Creating new sandbox with same volume...")
        new_sandbox_result = await manager.create_sandbox_with_volume(
            volume_id=volume_id,
            mount_path="/home/daytona/data"
        )
        
        if new_sandbox_result["success"]:
            print(f"✅ New sandbox created: {new_sandbox_result['sandbox_id']}")
            
            # Step 8: Verify data persistence
            print("\n8️⃣ Verifying data persistence...")
            read_result = await manager.read_file("/home/daytona/data/project_info.md")
            
            if read_result.success:
                print("✅ Data persisted successfully!")
                print("📄 File content preview:")
                lines = read_result.output.split('\n')
                for i, line in enumerate(lines[:5]):
                    print(f"   {line}")
                if len(lines) > 5:
                    print("   ...")
            else:
                print(f"❌ Failed to read persisted data: {read_result.error}")
        
        print("\n🎉 Volume workflow completed successfully!")
        print("\n💡 Key takeaways:")
        print("   • Volumes provide persistent storage across sandbox lifecycles")
        print("   • Files in volumes survive sandbox deletion")
        print("   • Volumes can be mounted to multiple sandboxes")
        print("   • Use volumes for data that needs to persist")
        
    except Exception as e:
        print(f"❌ Error in workflow: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Final cleanup
        try:
            await manager.cleanup()
            print("\n🧹 Final cleanup completed")
        except:
            pass

if __name__ == "__main__":
    # Check environment
    required_vars = ["DAYTONA_API_KEY", "DAYTONA_API_URL"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("\nPlease set:")
        for var in missing_vars:
            print(f"   export {var}=<your_value>")
        exit(1)
    
    print(f"🔑 API URL: {os.getenv('DAYTONA_API_URL')}")
    print(f"🎯 Target: {os.getenv('DAYTONA_TARGET', 'us')}")
    
    # Run the example
    asyncio.run(example_volume_workflow())