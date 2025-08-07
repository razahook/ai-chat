import os
import asyncio
from daytona import Daytona, DaytonaConfig, CreateSandboxBaseParams

async def test_daytona():
    try:
        # Initialize Daytona client using environment variables automatically
        daytona = Daytona()
        
        print("Creating basic sandbox...")
        # Create basic sandbox without parameters (as shown in documentation)
        sandbox = daytona.create()
        print(f"Sandbox created: {sandbox.id}")
        
        # Test code execution
        print("Testing code execution...")
        result = sandbox.process.code_run('print("Hello from Daytona sandbox!")')
        print(f"Execution result: {result.result if hasattr(result, 'result') else result}")
        print(f"Exit code: {result.exit_code if hasattr(result, 'exit_code') else 'N/A'}")
        
        # Clean up
        print("Deleting sandbox...")
        sandbox.delete()
        print("Sandbox deleted successfully")
        
        return True
        
    except Exception as e:
        print(f"Daytona test failed: {e}")
        return False

if __name__ == '__main__':
    asyncio.run(test_daytona())
