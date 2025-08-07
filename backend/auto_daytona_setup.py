#!/usr/bin/env python3
"""
Automatic Daytona Sandbox Setup and Management
Handles automatic pre-spin, monitoring, and cleanup of Daytona sandboxes
"""

import asyncio
import logging
import os
import signal
import sys
import time
import atexit
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

# Import Daytona components
from daytona_pre_spin import pre_spin_sandbox, get_sandbox_status, DaytonaSandboxPreSpin
from daytona_sandbox_executor import get_daytona_manager

logger = logging.getLogger(__name__)

class AutoDaytonaSandboxManager:
    """
    Automatic Daytona Sandbox Manager
    Handles lifecycle management, monitoring, and cleanup
    """
    
    def __init__(self, auto_cleanup: bool = True, max_idle_time: int = 1800):
        self.auto_cleanup = auto_cleanup
        self.max_idle_time = max_idle_time  # 30 minutes default
        self.sandbox_manager = None
        self.pre_spin_instance = None
        self.last_activity = datetime.now()
        self.monitoring_task = None
        self.cleanup_registered = False
        
    async def initialize(self, workspace_setup: bool = True) -> Dict[str, Any]:
        """
        Initialize and pre-spin Daytona sandbox automatically
        """
        try:
            logger.info("🚀 Starting automatic Daytona sandbox setup...")
            
            # Pre-spin the sandbox
            result = await pre_spin_sandbox(workspace_setup=workspace_setup)
            
            if result.get("success"):
                logger.info("✅ Daytona sandbox pre-spun successfully")
                
                # Get the sandbox manager
                self.sandbox_manager = await get_daytona_manager()
                
                # Register cleanup handlers
                self._register_cleanup_handlers()
                
                # Start monitoring if auto cleanup is enabled
                if self.auto_cleanup:
                    await self._start_monitoring()
                
                self.last_activity = datetime.now()
                
                return {
                    "success": True,
                    "message": "Automatic Daytona sandbox setup completed",
                    "sandbox_info": result.get("sandbox_info", {}),
                    "auto_cleanup_enabled": self.auto_cleanup,
                    "max_idle_time": self.max_idle_time
                }
            else:
                logger.error(f"❌ Failed to pre-spin sandbox: {result.get('error')}")
                return {
                    "success": False,
                    "error": result.get("error", "Unknown error during sandbox setup")
                }
                
        except Exception as e:
            logger.error(f"❌ Automatic sandbox setup failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _register_cleanup_handlers(self):
        """Register cleanup handlers for graceful shutdown"""
        if not self.cleanup_registered:
            # Register atexit handler
            atexit.register(self._sync_cleanup)
            
            # Register signal handlers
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
            # Run async cleanup in a new event loop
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
                    # Check if sandbox has been idle too long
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
            
            # Get sandbox status
            status = await get_sandbox_status()
            
            # Add monitoring info
            idle_time = (datetime.now() - self.last_activity).total_seconds()
            
            return {
                "active": True,
                "sandbox_status": status,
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
    
    async def cleanup(self):
        """Clean up sandbox and resources"""
        try:
            logger.info("🧹 Starting sandbox cleanup...")
            
            # Cancel monitoring task
            if self.monitoring_task and not self.monitoring_task.done():
                self.monitoring_task.cancel()
                try:
                    await self.monitoring_task
                except asyncio.CancelledError:
                    pass
                self.monitoring_task = None
            
            # Cleanup sandbox
            if self.sandbox_manager:
                await self.sandbox_manager.cleanup()
                self.sandbox_manager = None
                logger.info("✅ Sandbox cleaned up successfully")
            
            logger.info("🎯 Cleanup completed")
            
        except Exception as e:
            logger.error(f"⚠️ Error during cleanup: {e}")
    
    async def ensure_ready(self) -> bool:
        """Ensure sandbox is ready, reinitialize if needed"""
        try:
            if not self.sandbox_manager:
                logger.info("🔄 Sandbox not active, reinitializing...")
                result = await self.initialize()
                return result.get("success", False)
            
            # Check if sandbox is still responsive
            status = await self.get_status()
            if not status.get("active"):
                logger.info("🔄 Sandbox not responsive, reinitializing...")
                await self.cleanup()
                result = await self.initialize()
                return result.get("success", False)
            
            # Update activity
            self.update_activity()
            return True
            
        except Exception as e:
            logger.error(f"❌ Error ensuring sandbox ready: {e}")
            return False

# Global instance
_auto_manager: Optional[AutoDaytonaSandboxManager] = None

async def get_auto_manager() -> AutoDaytonaSandboxManager:
    """Get or create the global auto manager instance"""
    global _auto_manager
    
    if _auto_manager is None:
        _auto_manager = AutoDaytonaSandboxManager()
    
    return _auto_manager

async def auto_setup_sandbox(workspace_setup: bool = True, auto_cleanup: bool = True, max_idle_time: int = 1800) -> Dict[str, Any]:
    """Automatically setup Daytona sandbox with monitoring and cleanup"""
    manager = await get_auto_manager()
    manager.auto_cleanup = auto_cleanup
    manager.max_idle_time = max_idle_time
    
    return await manager.initialize(workspace_setup=workspace_setup)

async def get_auto_sandbox_status() -> Dict[str, Any]:
    """Get status of auto-managed sandbox"""
    manager = await get_auto_manager()
    return await manager.get_status()

async def cleanup_auto_sandbox():
    """Cleanup auto-managed sandbox"""
    global _auto_manager
    
    if _auto_manager:
        await _auto_manager.cleanup()
        _auto_manager = None

async def ensure_auto_sandbox_ready() -> bool:
    """Ensure auto-managed sandbox is ready"""
    manager = await get_auto_manager()
    return await manager.ensure_ready()

# CLI function for testing
async def main():
    """CLI function to test automatic setup"""
    print("🚀 Automatic Daytona Sandbox Setup")
    print("=" * 40)
    
    # Setup with auto cleanup after 5 minutes for testing
    result = await auto_setup_sandbox(
        workspace_setup=True,
        auto_cleanup=True,
        max_idle_time=300  # 5 minutes for testing
    )
    
    if result["success"]:
        print("\n✅ SUCCESS: Automatic sandbox setup completed!")
        print(f"📋 Auto cleanup: {result['auto_cleanup_enabled']}")
        print(f"⏰ Max idle time: {result['max_idle_time']}s")
        
        # Keep running to test monitoring
        print("\n👁️ Monitoring active. Press Ctrl+C to cleanup and exit.")
        try:
            while True:
                await asyncio.sleep(30)
                status = await get_auto_sandbox_status()
                if status.get("active"):
                    idle_time = status.get("idle_time_seconds", 0)
                    print(f"📊 Sandbox active, idle for {idle_time:.0f}s")
                else:
                    print("❌ Sandbox not active")
                    break
        except KeyboardInterrupt:
            print("\n🛑 Interrupt received, cleaning up...")
            await cleanup_auto_sandbox()
            print("✅ Cleanup completed")
    else:
        print(f"\n❌ FAILED: {result['error']}")
    
    return result

if __name__ == "__main__":
    asyncio.run(main())