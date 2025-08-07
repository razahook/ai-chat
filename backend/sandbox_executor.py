"""Secure Sandboxed Code Execution Module
Supports cloud sandbox services for safe code execution
"""

import asyncio
import tempfile
import os
import json
import uuid
import subprocess
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

# Set up module-level logger
logger = logging.getLogger("sandbox_executor")
if not logger.hasHandlers():
    logging.basicConfig(level=logging.INFO)
    logger.propagate = False

# Docker support removed


# Use DaytonaSandboxManager for all sandboxing
from sandbox_types import ExecutionRequest, ExecutionResult
from daytona_sandbox_executor import DaytonaSandboxManager




class SandboxManager:
    # Track last use for auto-cleanup
    def _update_last_used(self):
        self._last_used = datetime.utcnow()

    def _start_cleanup_timer(self):
        if hasattr(self, '_cleanup_task') and self._cleanup_task:
            self._cleanup_task.cancel()
        loop = asyncio.get_event_loop()
        self._cleanup_task = loop.create_task(self._auto_cleanup())

    async def _auto_cleanup(self):
        try:
            while True:
                await asyncio.sleep(60)  # check every minute
                if hasattr(self, '_last_used'):
                    idle = (datetime.utcnow() - self._last_used).total_seconds()
                    if idle > 300:  # 5 minutes
                        await self.daytona_manager.cleanup()
                        break
        except asyncio.CancelledError:
            pass

    async def cleanup(self):
        await self.daytona_manager.cleanup()
        if hasattr(self, '_cleanup_task') and self._cleanup_task:
            self._cleanup_task.cancel()
            self._cleanup_task = None
    """Manages multiple sandbox implementations with fallback strategy"""
    
    def __init__(self):
        self.daytona_manager = DaytonaSandboxManager()
        # Execution history for monitoring
        self.execution_history: List[ExecutionResult] = []
        self.max_history = 1000

    # Daytona Volume support
    async def create_volume(self, name: str, size_gb: int = 1) -> dict:
        """Create a Daytona Volume (persistent storage)"""
        return await self.daytona_manager.create_volume(name, size_gb)

    async def list_volumes(self) -> list:
        """List Daytona Volumes"""
        return await self.daytona_manager.list_volumes()

    async def delete_volume(self, volume_id: str = None, volume_name: str = None) -> dict:
        """Delete a Daytona Volume by ID or name"""
        return await self.daytona_manager.delete_volume(volume_id, volume_name)

    async def attach_volume_to_sandbox(self, volume_id: str, sandbox_id: str, mount_path: str = "/mnt/volume") -> dict:
        """Attach a Daytona Volume to a sandbox at a mount path"""
        return await self.daytona_manager.attach_volume_to_sandbox(volume_id, sandbox_id, mount_path)

    async def get_vnc_url(self, sandbox_id: str) -> Optional[str]:
        """Get a VNC URL for the sandbox if supported by Daytona SDK (placeholder)"""
        return await self.daytona_manager.get_vnc_url(sandbox_id)

    async def create_snapshot(self, name: str, image_name: str = None, dockerfile_path: str = None, 
                            packages: list = None, resources: dict = None) -> dict:
        """Create a custom Daytona Snapshot"""
        return await self.daytona_manager.create_snapshot(
            name=name,
            image_name=image_name,
            dockerfile_path=dockerfile_path,
            packages=packages,
            resources=resources
        )

    async def list_snapshots(self) -> dict:
        """List available Daytona Snapshots"""
        return await self.daytona_manager.list_snapshots()

    async def delete_snapshot(self, name: str) -> dict:
        """Delete a Daytona Snapshot"""
        return await self.daytona_manager.delete_snapshot(name)

    async def create_sandbox_from_dynamic_image(self, packages: list = None, commands: list = None, 
                                              base_image: str = "debian:3.12", resources: dict = None) -> dict:
        """Create a sandbox using dynamic image building"""
        return await self.daytona_manager.create_sandbox_from_dynamic_image(
            packages=packages,
            commands=commands,
            base_image=base_image,
            resources=resources
        )
    
    # Git Operations
    async def git_clone(self, url, path, branch=None, username=None, password=None):
        """Clone a Git repository"""
        return await self.daytona_manager.git_clone(
            url=url,
            path=path,
            branch=branch,
            username=username,
            password=password
        )
    
    async def git_status(self, path):
        """Get Git repository status"""
        return await self.daytona_manager.git_status(path)
    
    async def git_branches(self, path):
        """List Git branches"""
        return await self.daytona_manager.git_branches(path)
    
    async def git_create_branch(self, path, branch_name):
        """Create a new Git branch"""
        return await self.daytona_manager.git_create_branch(path, branch_name)
    
    async def git_checkout_branch(self, path, branch_name):
        """Checkout a Git branch"""
        return await self.daytona_manager.git_checkout_branch(path, branch_name)
    
    async def git_delete_branch(self, path, branch_name):
        """Delete a Git branch"""
        return await self.daytona_manager.git_delete_branch(path, branch_name)
    
    async def git_add(self, path, files):
        """Stage files for Git commit"""
        return await self.daytona_manager.git_add(path, files)
    
    async def git_commit(self, path, message, author_name, author_email):
        """Commit staged changes"""
        return await self.daytona_manager.git_commit(path, message, author_name, author_email)
    
    async def git_push(self, path, username=None, password=None):
        """Push changes to remote repository"""
        return await self.daytona_manager.git_push(path, username, password)
    
    async def git_pull(self, path, username=None, password=None):
        """Pull changes from remote repository"""
        return await self.daytona_manager.git_pull(path, username, password)
    
    # File System Operations
    async def fs_list_files(self, path):
        """List files and directories"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_list_files(sandbox_id, path)
    
    async def fs_create_folder(self, path, permissions="755"):
        """Create a new folder"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_create_folder(sandbox_id, path, permissions)
    
    async def fs_upload_file(self, content, destination):
        """Upload a single file"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_upload_file(sandbox_id, content, destination)
    
    async def fs_upload_files(self, files_to_upload):
        """Upload multiple files"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_upload_files(sandbox_id, files_to_upload)
    
    async def fs_download_file(self, file_path):
        """Download a file"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_download_file(sandbox_id, file_path)
    
    async def fs_read_file(self, file_path):
        """Read file content"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_read_file(sandbox_id, file_path)
    
    async def fs_write_file(self, file_path, content):
        """Write content to a file"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_write_file(sandbox_id, file_path, content)
    
    async def fs_delete_file(self, file_path):
        """Delete a file"""
        if not self.daytona_manager.current_sandbox:
            raise Exception("No active sandbox")
        sandbox_id = self.daytona_manager.current_sandbox.id
        return await self.daytona_manager.fs_delete_file(sandbox_id, file_path)
    
    # Declarative Builder Operations
    async def create_dynamic_image(self, base_image="debian:3.12", packages=None, commands=None, 
                                 workdir=None, env_vars=None, local_files=None, dockerfile_commands=None):
        """Create a dynamic image using Daytona's declarative builder"""
        return await self.daytona_manager.create_dynamic_image(
            base_image=base_image,
            packages=packages,
            commands=commands,
            workdir=workdir,
            env_vars=env_vars,
            local_files=local_files,
            dockerfile_commands=dockerfile_commands
        )
    
    async def create_sandbox_from_dynamic_image_advanced(self, image_config, resources=None, timeout=0):
        """Create a sandbox from a dynamic image with advanced configuration"""
        return await self.daytona_manager.create_sandbox_from_dynamic_image_advanced(
            image_config=image_config,
            resources=resources,
            timeout=timeout
        )
    
    async def create_prebuilt_snapshot_advanced(self, name, image_config, resources=None):
        """Create a pre-built snapshot with advanced configuration"""
        return await self.daytona_manager.create_prebuilt_snapshot_advanced(
            name=name,
            image_config=image_config,
            resources=resources
        )
    
    # Docker support removed - dockerfile image creation no longer needed
    
    # LSP (Language Server Protocol) Operations
    async def create_lsp_server(self, language_id, path_to_project="workspace/project"):
        """Create an LSP server for a specific language"""
        return await self.daytona_manager.create_lsp_server(
            language_id=language_id,
            path_to_project=path_to_project
        )
    
    async def get_code_completions(self, lsp_server, file_path, line, character):
        """Get code completions for a specific position in a file"""
        return await self.daytona_manager.get_code_completions(
            lsp_server=lsp_server,
            file_path=file_path,
            line=line,
            character=character
        )
    
    async def execute_code(
        self,
        request: ExecutionRequest,
        preferred_sandbox: str = "auto"
    ) -> ExecutionResult:
        """Execute code using Daytona for all sandboxing"""
        self._update_last_used()
        self._start_cleanup_timer()
        result = await self.daytona_manager.execute_code(request)
        self._add_to_history(result)
        return result
    
    def _add_to_history(self, result: ExecutionResult):
        """Add execution result to history"""
        self.execution_history.append(result)
        
        # Trim history if too long
        if len(self.execution_history) > self.max_history:
            self.execution_history = self.execution_history[-self.max_history:]
    
    def get_sandbox_status(self) -> Dict[str, Any]:
        """Get status of Daytona sandbox implementation only"""
        return {
            "daytona": {
                "available": True,
                "type": "cloud-sdk"
            },
            "execution_count": len(self.execution_history),
            "recommended": "daytona"
        }
    
    def _get_recommended_sandbox(self) -> str:
        return "daytona"
# TEST: Daytona integration
if __name__ == "__main__":
    import asyncio
    print("[sandbox_executor] Testing Daytona SDK integration...")
    code = 'print("Sum of 3 and 4 is " + str(3 + 4))'
    req = ExecutionRequest(code=code, language="python", timeout=30)
    async def test():
        mgr = SandboxManager()
        result = await mgr.execute_code(req, preferred_sandbox="daytona")
        print("Daytona test result:", result.dict())
    asyncio.run(test())
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics"""
        if not self.execution_history:
            return {"total_executions": 0}
        
        successful = sum(1 for r in self.execution_history if r.success)
        failed = len(self.execution_history) - successful
        
        sandbox_usage = {}
        for result in self.execution_history:
            sandbox_type = result.sandbox_type
            if sandbox_type not in sandbox_usage:
                sandbox_usage[sandbox_type] = 0
            sandbox_usage[sandbox_type] += 1
        
        avg_execution_time = sum(r.execution_time for r in self.execution_history) / len(self.execution_history)
        
        return {
            "total_executions": len(self.execution_history),
            "successful": successful,
            "failed": failed,
            "success_rate": successful / len(self.execution_history) if self.execution_history else 0,
            "sandbox_usage": sandbox_usage,
            "average_execution_time": avg_execution_time,
            "last_24h": len([r for r in self.execution_history if datetime.utcnow() - datetime.fromisoformat(r.execution_id) < timedelta(days=1)])
        }


# Global sandbox manager instance
sandbox_manager = SandboxManager()

# Convenience functions
async def execute_python_code(code: str, timeout: int = 30) -> ExecutionResult:
    """Execute Python code in sandbox using 'py' launcher"""
    request = ExecutionRequest(
        code=code,
        language="python",
        timeout=timeout
    )
    return await sandbox_manager.execute_code(request)

async def execute_javascript_code(code: str, timeout: int = 30) -> ExecutionResult:
    """Execute JavaScript code in sandbox"""
    request = ExecutionRequest(
        code=code,
        language="javascript",
        timeout=timeout
    )
    return await sandbox_manager.execute_code(request)

async def execute_code_with_ai_generation(task_description: str, language: str = "python") -> Dict[str, Any]:
    """Generate and execute code based on task description"""
    from ai_model_manager import ai_model_manager
    code_prompt = f"""
Generate {language} code to accomplish this task: {task_description}

Requirements:
- Write clean, safe code
- Include error handling
- Add comments explaining the logic
- Make the code self-contained
- Print results clearly

Respond with only the code, no explanations:
"""
    try:
        generated_code = await ai_model_manager.get_simple_completion(code_prompt)
        request = ExecutionRequest(
            code=generated_code,
            language=language,
            timeout=30
        )
        execution_result = await sandbox_manager.execute_code(request)
        return {
            "success": True,
            "task_description": task_description,
            "generated_code": generated_code,
            "execution_result": execution_result.dict(),
            "overall_success": execution_result.success
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"AI code generation failed: {str(e)}",
            "task_description": task_description
        }