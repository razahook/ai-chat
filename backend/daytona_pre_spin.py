"""
Daytona Sandbox Pre-Spin Utility
Pre-initialize and warm up Daytona sandbox for optimal AI agent performance
"""

import asyncio
import logging
import os
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

from daytona_sandbox_executor import get_daytona_manager, DaytonaSandboxManager
from sandbox_types import ExecutionRequest

logger = logging.getLogger(__name__)

class DaytonaSandboxPreSpin:
    """Utility to pre-initialize and warm up Daytona sandbox for AI agents"""
    
    def __init__(self):
        self.manager: Optional[DaytonaSandboxManager] = None
        self.sandbox_ready = False
        self.sandbox_info = {}
    
    async def initialize_sandbox(self, workspace_setup: bool = True) -> Dict[str, Any]:
        """
        Pre-initialize Daytona sandbox and set up workspace for AI agents
        
        Args:
            workspace_setup: Whether to set up a development workspace structure
            
        Returns:
            Dictionary with sandbox status and information
        """
        print("🚀 Pre-spinning Daytona sandbox for AI agents...")
        
        start_time = time.time()
        
        try:
            # Get Daytona manager
            print("  📡 Connecting to Daytona...")
            self.manager = await get_daytona_manager()
            
            if not self.manager:
                return {
                    "success": False,
                    "error": "Failed to initialize Daytona manager",
                    "sandbox_ready": False
                }
            
            print("  ✅ Connected to Daytona successfully")
            
            # Test sandbox connectivity
            print("  🔍 Testing sandbox connectivity...")
            test_result = await self._test_sandbox_connectivity()
            
            if not test_result["success"]:
                return {
                    "success": False,
                    "error": f"Sandbox connectivity test failed: {test_result['error']}",
                    "sandbox_ready": False
                }
            
            print("  ✅ Sandbox connectivity verified")
            
            # Set up workspace if requested
            if workspace_setup:
                print("  🏗️  Setting up development workspace...")
                workspace_result = await self._setup_development_workspace()
                
                if not workspace_result["success"]:
                    print(f"  ⚠️  Workspace setup warning: {workspace_result['error']}")
                    # Continue anyway - workspace setup is optional
                else:
                    print("  ✅ Development workspace ready")
            
            # Warm up common operations
            print("  🔥 Warming up sandbox operations...")
            warmup_result = await self._warmup_operations()
            
            # Mark sandbox as ready
            self.sandbox_ready = True
            
            # Collect sandbox information
            self.sandbox_info = {
                "sandbox_id": getattr(self.manager.current_sandbox, 'id', 'unknown') if self.manager.current_sandbox else 'not_created',
                "initialization_time": time.time() - start_time,
                "workspace_setup": workspace_setup,
                "connectivity_test": test_result,
                "warmup_result": warmup_result,
                "ready_timestamp": datetime.now().isoformat()
            }
            
            total_time = time.time() - start_time
            print(f"  🎉 Sandbox pre-spin completed in {total_time:.2f}s")
            print(f"  📋 Sandbox ID: {self.sandbox_info['sandbox_id']}")
            
            return {
                "success": True,
                "sandbox_ready": True,
                "sandbox_info": self.sandbox_info,
                "message": "Daytona sandbox pre-spun and ready for AI agents"
            }
            
        except Exception as e:
            logger.error(f"Sandbox pre-spin failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "sandbox_ready": False,
                "initialization_time": time.time() - start_time
            }
    
    async def _test_sandbox_connectivity(self) -> Dict[str, Any]:
        """Test basic sandbox operations"""
        try:
            # Test basic code execution
            test_code = '''
import sys
import os
print(f"Python {sys.version_info.major}.{sys.version_info.minor}")
print(f"Current directory: {os.getcwd()}")
print("Sandbox connectivity test passed!")
            '''
            
            request = ExecutionRequest(code=test_code.strip(), language="python", timeout=10)
            result = await self.manager.execute_code(request)
            
            if result.success:
                return {
                    "success": True,
                    "output": result.output,
                    "execution_time": result.execution_time
                }
            else:
                return {
                    "success": False,
                    "error": result.error
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Connectivity test failed: {str(e)}"
            }
    
    async def _setup_development_workspace(self) -> Dict[str, Any]:
        """Set up a development workspace structure"""
        try:
            workspace_structure = [
                "frontend/src/components",
                "frontend/src/styles", 
                "frontend/src/__tests__",
                "backend/api_endpoints",
                "backend/models",
                "backend/tests",
                "docs",
                "scripts",
                "tmp"
            ]
            
            created_folders = []
            errors = []
            
            for folder in workspace_structure:
                try:
                    result = await self.manager.create_folder(folder, "755")
                    if result.success:
                        created_folders.append(folder)
                    else:
                        errors.append(f"{folder}: {result.error}")
                except Exception as e:
                    errors.append(f"{folder}: {str(e)}")
            
            # Create a README file
            readme_content = f"""# AI Agent Workspace

This workspace was automatically set up for AI agents at {datetime.now().isoformat()}

## Structure
- `frontend/` - Frontend development files (React components, styles, tests)
- `backend/` - Backend development files (APIs, models, tests)
- `docs/` - Documentation
- `scripts/` - Utility scripts
- `tmp/` - Temporary files

## AI Agent Tools Available
- File operations (create, read, update, delete)
- Code generation and validation
- Test execution
- Package management
- Git operations

Ready for AI agent tasks!
"""
            
            try:
                await self.manager.create_file("README.md", readme_content)
                created_folders.append("README.md")
            except Exception as e:
                errors.append(f"README.md: {str(e)}")
            
            return {
                "success": len(errors) == 0,
                "created_folders": created_folders,
                "errors": errors,
                "workspace_ready": len(created_folders) > 0
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Workspace setup failed: {str(e)}"
            }
    
    async def _warmup_operations(self) -> Dict[str, Any]:
        """Warm up common operations to reduce latency"""
        try:
            warmup_results = {}
            
            # Test file operations
            test_file = "tmp/warmup_test.txt"
            test_content = "Sandbox warmup test"
            
            # Test create file
            start_time = time.time()
            create_result = await self.manager.create_file(test_file, test_content)
            warmup_results["create_file"] = {
                "success": create_result.success,
                "time": time.time() - start_time
            }
            
            if create_result.success:
                # Test read file
                start_time = time.time()
                read_result = await self.manager.read_file(test_file)
                warmup_results["read_file"] = {
                    "success": read_result.success,
                    "time": time.time() - start_time
                }
                
                # Test delete file
                start_time = time.time()
                delete_result = await self.manager.delete_file(test_file)
                warmup_results["delete_file"] = {
                    "success": delete_result.success,
                    "time": time.time() - start_time
                }
            
            # Test list directory
            start_time = time.time()
            list_result = await self.manager.list_directory(".")
            warmup_results["list_directory"] = {
                "success": list_result.success,
                "time": time.time() - start_time
            }
            
            # Test Python execution
            start_time = time.time()
            python_code = "import json; print(json.dumps({'status': 'ready', 'warmup': True}))"
            exec_request = ExecutionRequest(code=python_code, language="python", timeout=5)
            exec_result = await self.manager.execute_code(exec_request)
            warmup_results["execute_python"] = {
                "success": exec_result.success,
                "time": time.time() - start_time
            }
            
            successful_operations = sum(1 for r in warmup_results.values() if r["success"])
            total_operations = len(warmup_results)
            
            return {
                "success": successful_operations > 0,
                "operations": warmup_results,
                "success_rate": f"{successful_operations}/{total_operations}",
                "average_time": sum(r["time"] for r in warmup_results.values()) / total_operations
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Warmup operations failed: {str(e)}"
            }
    
    async def get_sandbox_status(self) -> Dict[str, Any]:
        """Get current sandbox status"""
        if not self.manager:
            return {
                "ready": False,
                "error": "Sandbox not initialized"
            }
        
        try:
            # Test if sandbox is still responsive
            test_code = "print('status_check')"
            request = ExecutionRequest(code=test_code, language="python", timeout=5)
            result = await self.manager.execute_code(request)
            
            return {
                "ready": self.sandbox_ready and result.success,
                "sandbox_info": self.sandbox_info,
                "last_check": datetime.now().isoformat(),
                "responsive": result.success
            }
            
        except Exception as e:
            return {
                "ready": False,
                "error": f"Status check failed: {str(e)}",
                "last_check": datetime.now().isoformat()
            }
    
    async def ensure_sandbox_ready(self) -> bool:
        """Ensure sandbox is ready, initialize if needed"""
        if self.sandbox_ready:
            # Quick status check
            status = await self.get_sandbox_status()
            if status.get("ready"):
                return True
        
        # Initialize sandbox
        result = await self.initialize_sandbox()
        return result.get("success", False)

# Global pre-spin instance
_pre_spin_instance: Optional[DaytonaSandboxPreSpin] = None

async def get_pre_spun_sandbox() -> Optional[DaytonaSandboxManager]:
    """Get the pre-spun sandbox manager"""
    global _pre_spin_instance
    
    if _pre_spin_instance is None:
        _pre_spin_instance = DaytonaSandboxPreSpin()
    
    await _pre_spin_instance.ensure_sandbox_ready()
    return _pre_spin_instance.manager

async def pre_spin_sandbox(workspace_setup: bool = True) -> Dict[str, Any]:
    """Pre-spin Daytona sandbox for optimal AI agent performance"""
    global _pre_spin_instance
    
    _pre_spin_instance = DaytonaSandboxPreSpin()
    return await _pre_spin_instance.initialize_sandbox(workspace_setup)

async def get_sandbox_status() -> Dict[str, Any]:
    """Get status of pre-spun sandbox"""
    global _pre_spin_instance
    
    if _pre_spin_instance is None:
        return {"ready": False, "error": "Sandbox not initialized"}
    
    return await _pre_spin_instance.get_sandbox_status()

# CLI function for manual pre-spinning
async def main():
    """CLI function to pre-spin sandbox"""
    print("🚀 Daytona Sandbox Pre-Spin Utility")
    print("=" * 40)
    
    result = await pre_spin_sandbox(workspace_setup=True)
    
    if result["success"]:
        print("\n✅ SUCCESS: Sandbox is ready for AI agents!")
        print(f"📋 Sandbox ID: {result['sandbox_info']['sandbox_id']}")
        print(f"⏱️  Initialization time: {result['sandbox_info']['initialization_time']:.2f}s")
    else:
        print(f"\n❌ FAILED: {result['error']}")
    
    return result

if __name__ == "__main__":
    asyncio.run(main())