#!/usr/bin/env python3
"""
Unified Daytona Sandbox Manager
All-in-one solution for Daytona sandbox management including:
- Sandbox creation and initialization
- Pre-spinning and warming up
- Automatic cleanup and monitoring
- Directory listing and testing
- Status monitoring and health checks
"""

import asyncio
import logging
import os
import signal
import sys
import time
import atexit
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
env_path = os.path.join(backend_dir, '.env')
load_dotenv(env_path)

# Add backend directory to path
sys.path.append(backend_dir)

try:
    from daytona_sandbox_executor import get_daytona_manager, DaytonaSandboxManager
    from sandbox_types import ExecutionRequest
except ImportError as e:
    print(f"❌ Error importing Daytona modules: {e}")
    print("Make sure you're running this from the correct directory with backend modules available.")
    sys.exit(1)

logger = logging.getLogger(__name__)

class UnifiedDaytonaSandboxManager:
    """
    Unified Daytona Sandbox Manager
    Handles all aspects of Daytona sandbox lifecycle management
    """
    
    def __init__(self, auto_cleanup: bool = True, max_idle_time: int = 1800):
        self.sandbox_manager: Optional[DaytonaSandboxManager] = None
        self.sandbox_ready = False
        self.sandbox_info = {}
        self.auto_cleanup = auto_cleanup
        self.max_idle_time = max_idle_time  # 30 minutes default
        self.last_activity = datetime.now()
        self.monitoring_task: Optional[asyncio.Task] = None
        self.cleanup_registered = False
    
    async def initialize_sandbox(self, workspace_setup: bool = True) -> Dict[str, Any]:
        """
        Complete sandbox initialization with pre-spinning and workspace setup
        
        Args:
            workspace_setup: Whether to set up a development workspace structure
            
        Returns:
            Dictionary with sandbox status and information
        """
        print("🚀 Initializing Daytona sandbox (unified manager)...")
        start_time = time.time()
        
        try:
            # Get Daytona manager
            print("  📡 Connecting to Daytona...")
            self.sandbox_manager = await get_daytona_manager()
            
            if not self.sandbox_manager:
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
            
            # Register cleanup handlers if auto cleanup is enabled
            if self.auto_cleanup:
                self._register_cleanup_handlers()
                await self._start_monitoring()
            
            # Mark sandbox as ready
            self.sandbox_ready = True
            self.last_activity = datetime.now()
            
            # Collect sandbox information
            self.sandbox_info = {
                "sandbox_id": getattr(self.sandbox_manager.current_sandbox, 'id', 'unknown') if self.sandbox_manager.current_sandbox else 'not_created',
                "initialization_time": time.time() - start_time,
                "workspace_setup": workspace_setup,
                "connectivity_test": test_result,
                "warmup_result": warmup_result,
                "ready_timestamp": datetime.now().isoformat(),
                "auto_cleanup_enabled": self.auto_cleanup,
                "max_idle_time": self.max_idle_time
            }
            
            total_time = time.time() - start_time
            print(f"  🎉 Sandbox initialization completed in {total_time:.2f}s")
            print(f"  📋 Sandbox ID: {self.sandbox_info['sandbox_id']}")
            
            return {
                "success": True,
                "sandbox_ready": True,
                "sandbox_info": self.sandbox_info,
                "message": "Daytona sandbox initialized and ready"
            }
            
        except Exception as e:
            logger.error(f"Sandbox initialization failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "sandbox_ready": False,
                "initialization_time": time.time() - start_time
            }
    
    async def _test_sandbox_connectivity(self) -> Dict[str, Any]:
        """Test basic sandbox operations"""
        try:
            test_code = '''
import sys
import os
print(f"Python {sys.version_info.major}.{sys.version_info.minor}")
print(f"Current directory: {os.getcwd()}")
print("Sandbox connectivity test passed!")
            '''
            
            request = ExecutionRequest(code=test_code.strip(), language="python", timeout=10)
            result = await self.sandbox_manager.execute_code(request)
            
            if result.success:
                return {
                    "success": True,
                    "output": result.output,
                    "execution_time": getattr(result, 'execution_time', 0)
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
            # Create basic workspace directories
            workspace_dirs = [
                "workspace",
                "workspace/projects",
                "workspace/temp",
                "workspace/scripts"
            ]
            
            for directory in workspace_dirs:
                create_code = f'''
import os
os.makedirs("{directory}", exist_ok=True)
print(f"Created directory: {directory}")
                '''
                
                request = ExecutionRequest(code=create_code.strip(), language="python", timeout=5)
                result = await self.sandbox_manager.execute_code(request)
                
                if not result.success:
                    return {
                        "success": False,
                        "error": f"Failed to create directory {directory}: {result.error}"
                    }
            
            # Create a welcome file
            welcome_code = '''
with open("workspace/README.md", "w") as f:
    f.write("# Daytona Workspace\\n\\n")
    f.write("This workspace was automatically set up by the Unified Daytona Manager.\\n\\n")
    f.write("## Directory Structure\\n")
    f.write("- `projects/` - Your development projects\\n")
    f.write("- `temp/` - Temporary files and experiments\\n")
    f.write("- `scripts/` - Utility scripts\\n")
print("Created workspace README.md")
            '''
            
            request = ExecutionRequest(code=welcome_code.strip(), language="python", timeout=5)
            result = await self.sandbox_manager.execute_code(request)
            
            if result.success:
                return {
                    "success": True,
                    "message": "Development workspace set up successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to create welcome file: {result.error}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Workspace setup failed: {str(e)}"
            }
    
    async def _warmup_operations(self) -> Dict[str, Any]:
        """Warm up common sandbox operations"""
        try:
            warmup_tasks = [
                ("File operations", "import os; print(f'Files in current dir: {len(os.listdir(\".\"))}')"),
                ("System info", "import platform; print(f'Platform: {platform.system()} {platform.release()}')"),
                ("Python packages", "import sys; print(f'Python executable: {sys.executable}')"),
            ]
            
            results = []
            for task_name, code in warmup_tasks:
                request = ExecutionRequest(code=code, language="python", timeout=5)
                result = await self.sandbox_manager.execute_code(request)
                results.append({
                    "task": task_name,
                    "success": result.success,
                    "output": result.output if result.success else result.error
                })
            
            return {
                "success": True,
                "warmup_tasks": results
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Warmup failed: {str(e)}"
            }
    
    def _register_cleanup_handlers(self):
        """Register cleanup handlers for graceful shutdown"""
        if not self.cleanup_registered:
            atexit.register(self._sync_cleanup)
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
            self.cleanup_registered = True
            logger.info("🔧 Cleanup handlers registered")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"📡 Received signal {signum}, initiating cleanup...")
        asyncio.create_task(self.cleanup())
    
    def _sync_cleanup(self):
        """Synchronous cleanup for atexit"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.cleanup())
            loop.close()
        except Exception as e:
            logger.error(f"⚠️ Error during sync cleanup: {e}")
    
    async def _start_monitoring(self):
        """Start monitoring task for idle cleanup"""
        if self.monitoring_task is None:
            self.monitoring_task = asyncio.create_task(self._monitor_sandbox())
            logger.info(f"👁️ Started sandbox monitoring (max idle: {self.max_idle_time}s)")
    
    async def _monitor_sandbox(self):
        """Monitor sandbox for idle cleanup"""
        try:
            while True:
                await asyncio.sleep(60)  # Check every minute
                
                if self.sandbox_manager:
                    idle_time = (datetime.now() - self.last_activity).total_seconds()
                    
                    if idle_time > self.max_idle_time:
                        logger.info(f"⏰ Sandbox idle for {idle_time:.0f}s, initiating cleanup...")
                        await self.cleanup()
                        break
                        
        except asyncio.CancelledError:
            logger.info("🛑 Monitoring task cancelled")
        except Exception as e:
            logger.error(f"⚠️ Error in monitoring task: {e}")
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    async def get_status(self) -> Dict[str, Any]:
        """Get current sandbox status"""
        try:
            if not self.sandbox_manager:
                return {
                    "active": False,
                    "error": "Sandbox not initialized"
                }
            
            idle_time = (datetime.now() - self.last_activity).total_seconds()
            
            return {
                "active": True,
                "sandbox_ready": self.sandbox_ready,
                "sandbox_info": self.sandbox_info,
                "last_activity": self.last_activity.isoformat(),
                "idle_time_seconds": idle_time,
                "auto_cleanup_enabled": self.auto_cleanup,
                "max_idle_time": self.max_idle_time,
                "monitoring_active": self.monitoring_task is not None and not self.monitoring_task.done()
            }
            
        except Exception as e:
            return {
                "active": False,
                "error": str(e)
            }
    
    async def list_directory(self, path: str = ".") -> Dict[str, Any]:
        """List directory contents in the sandbox"""
        try:
            if not self.sandbox_manager:
                return {
                    "success": False,
                    "error": "Sandbox not initialized"
                }
            
            self.update_activity()
            result = await self.sandbox_manager.list_directory(path)
            
            return {
                "success": result.success,
                "path": path,
                "output": result.output if result.success else None,
                "error": result.error if not result.success else None
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def execute_code(self, code: str, language: str = "python", timeout: int = 30) -> Dict[str, Any]:
        """Execute code in the sandbox"""
        try:
            if not self.sandbox_manager:
                return {
                    "success": False,
                    "error": "Sandbox not initialized"
                }
            
            self.update_activity()
            request = ExecutionRequest(code=code, language=language, timeout=timeout)
            result = await self.sandbox_manager.execute_code(request)
            
            return {
                "success": result.success,
                "output": result.output if result.success else None,
                "error": result.error if not result.success else None,
                "execution_time": getattr(result, 'execution_time', 0)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def cleanup(self):
        """Clean up sandbox resources"""
        try:
            logger.info("🧹 Starting sandbox cleanup...")
            
            # Cancel monitoring task
            if self.monitoring_task and not self.monitoring_task.done():
                self.monitoring_task.cancel()
                try:
                    await self.monitoring_task
                except asyncio.CancelledError:
                    pass
            
            # Clean up sandbox manager
            if self.sandbox_manager:
                # Note: Actual sandbox cleanup depends on DaytonaSandboxManager implementation
                logger.info("🗑️ Cleaning up sandbox manager...")
                self.sandbox_manager = None
            
            self.sandbox_ready = False
            self.sandbox_info = {}
            
            logger.info("✅ Sandbox cleanup completed")
            
        except Exception as e:
            logger.error(f"⚠️ Error during cleanup: {e}")
    
    async def ensure_ready(self) -> bool:
        """Ensure sandbox is ready, initialize if needed"""
        if not self.sandbox_ready or not self.sandbox_manager:
            result = await self.initialize_sandbox()
            return result.get("success", False)
        return True

# Global manager instance
_unified_manager: Optional[UnifiedDaytonaSandboxManager] = None

async def get_unified_manager() -> UnifiedDaytonaSandboxManager:
    """Get or create the global unified manager instance"""
    global _unified_manager
    if _unified_manager is None:
        _unified_manager = UnifiedDaytonaSandboxManager()
    return _unified_manager

# Convenience functions for common operations
async def initialize_daytona_sandbox(workspace_setup: bool = True, auto_cleanup: bool = True, max_idle_time: int = 1800) -> Dict[str, Any]:
    """Initialize Daytona sandbox with unified manager"""
    manager = await get_unified_manager()
    manager.auto_cleanup = auto_cleanup
    manager.max_idle_time = max_idle_time
    return await manager.initialize_sandbox(workspace_setup)

async def get_daytona_status() -> Dict[str, Any]:
    """Get Daytona sandbox status"""
    manager = await get_unified_manager()
    return await manager.get_status()

async def list_daytona_directory(path: str = ".") -> Dict[str, Any]:
    """List directory in Daytona sandbox"""
    manager = await get_unified_manager()
    await manager.ensure_ready()
    return await manager.list_directory(path)

async def execute_daytona_code(code: str, language: str = "python", timeout: int = 30) -> Dict[str, Any]:
    """Execute code in Daytona sandbox"""
    manager = await get_unified_manager()
    await manager.ensure_ready()
    return await manager.execute_code(code, language, timeout)

async def cleanup_daytona_sandbox():
    """Clean up Daytona sandbox"""
    manager = await get_unified_manager()
    await manager.cleanup()

# CLI interface
async def main():
    """Main CLI interface for testing and management"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Unified Daytona Sandbox Manager")
    parser.add_argument("command", choices=[
        "init", "status", "list", "test", "cleanup", "monitor"
    ], help="Command to execute")
    parser.add_argument("--path", default=".", help="Path for list command")
    parser.add_argument("--no-workspace", action="store_true", help="Skip workspace setup")
    parser.add_argument("--no-cleanup", action="store_true", help="Disable auto cleanup")
    parser.add_argument("--idle-time", type=int, default=1800, help="Max idle time in seconds")
    
    args = parser.parse_args()
    
    try:
        if args.command == "init":
            print("🚀 Initializing Daytona sandbox...")
            result = await initialize_daytona_sandbox(
                workspace_setup=not args.no_workspace,
                auto_cleanup=not args.no_cleanup,
                max_idle_time=args.idle_time
            )
            print(json.dumps(result, indent=2))
            
        elif args.command == "status":
            print("📊 Getting sandbox status...")
            result = await get_daytona_status()
            print(json.dumps(result, indent=2))
            
        elif args.command == "list":
            print(f"📁 Listing directory: {args.path}")
            result = await list_daytona_directory(args.path)
            if result["success"]:
                print("\n✅ Directory Contents:")
                print("=" * 50)
                print(result["output"])
            else:
                print(f"❌ Error: {result['error']}")
                
        elif args.command == "test":
            print("🧪 Testing sandbox with simple code...")
            test_code = '''
import os
import sys
print(f"Hello from Daytona sandbox!")
print(f"Python version: {sys.version}")
print(f"Current directory: {os.getcwd()}")
print(f"Files in current directory: {os.listdir('.')}")
            '''
            result = await execute_daytona_code(test_code.strip())
            if result["success"]:
                print("\n✅ Test Results:")
                print("=" * 50)
                print(result["output"])
                print(f"\nExecution time: {result['execution_time']:.2f}s")
            else:
                print(f"❌ Test failed: {result['error']}")
                
        elif args.command == "cleanup":
            print("🧹 Cleaning up sandbox...")
            await cleanup_daytona_sandbox()
            print("✅ Cleanup completed")
            
        elif args.command == "monitor":
            print("👁️ Starting sandbox monitoring (Ctrl+C to stop)...")
            manager = await get_unified_manager()
            await manager.initialize_sandbox(
                workspace_setup=not args.no_workspace
            )
            
            try:
                while True:
                    status = await manager.get_status()
                    print(f"\r⏰ Idle time: {status.get('idle_time_seconds', 0):.0f}s | Active: {status.get('active', False)}", end="")
                    await asyncio.sleep(5)
            except KeyboardInterrupt:
                print("\n🛑 Monitoring stopped")
                await manager.cleanup()
                
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Unified Daytona Sandbox Manager")
    print("=" * 50)
    asyncio.run(main())
    print("\n✨ Done!")