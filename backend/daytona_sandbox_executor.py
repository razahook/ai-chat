"""Daytona Cloud Sandbox Executor
Provides cloud-based Daytona sandboxes for code execution
"""

import os
import asyncio
import logging
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

# Daytona SDK imports
try:
    from daytona_sdk import Daytona, DaytonaConfig, CreateSandboxFromSnapshotParams, CreateSandboxBaseParams, VolumeMount
    DAYTONA_AVAILABLE = True
except ImportError:
    DAYTONA_AVAILABLE = False
    print("Warning: Daytona SDK not available. Install with: pip install daytona-sdk")

# Import existing types for compatibility
from sandbox_types import ExecutionRequest, ExecutionResult

logger = logging.getLogger(__name__)


class DaytonaSandboxManager:
    """
    Cloud-based sandbox execution using Daytona.io
    Provides secure, isolated Python code execution in managed cloud containers
    """
    
    def __init__(self, api_key: Optional[str] = None, org_id: Optional[str] = None):
        self.api_key = api_key or os.getenv("DAYTONA_API_KEY")
        self.api_url = os.getenv("DAYTONA_API_URL")
        self.target = os.getenv("DAYTONA_TARGET")
        self.org_id = org_id or os.getenv("DAYTONA_ORG_ID") or "2ec8ae48-c2ff-49ed-9c78-ab6f0e4e76f9"
        self.daytona = None
        self.current_sandbox = None
        self.workspace_volume = None  # Add missing attribute
        if not self.api_key:
            raise ValueError("Daytona API key required. Set DAYTONA_API_KEY environment variable")
        if not DAYTONA_AVAILABLE:
            raise ImportError("Daytona SDK not installed. Run: pip install daytona-sdk")
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Daytona client with API credentials and configuration"""
        try:
            # Initialize Daytona client with DaytonaConfig
            config = DaytonaConfig(
                api_key=self.api_key,
                api_url=self.api_url,
                target=self.target
            )
            self.daytona = Daytona(config)
            logger.info(f"✅ Daytona client initialized with API key")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Daytona client: {e}")
            raise
    
    def _normalize_sandbox_path(self, path: str) -> str:
        """Normalize path for Daytona sandbox operations"""
        if not path or path in ["", "."]:
            return "."
        
        # Clean up path separators and ensure forward slashes
        normalized = path.replace("\\", "/").strip("/")
        
        return normalized
    

    
    async def list_sandboxes(self) -> list:
        """List available Daytona sandboxes"""
        try:
            sandboxes = self.daytona.list()
            logger.info(f"✅ Found {len(sandboxes)} existing sandboxes")
            return sandboxes
        except Exception as e:
            logger.error(f"❌ Failed to list sandboxes: {e}")
            return []

    async def execute_code(self, request: ExecutionRequest) -> ExecutionResult:
        """
        Execute code in a Daytona cloud sandbox
        
        Args:
            request: ExecutionRequest with code, language, timeout
            
        Returns:
            ExecutionResult with output, error, and success status
        """
        start_time = time.time()
        
        try:
            # Create or reuse sandbox
            sandbox = await self._get_or_create_sandbox()
            
            if request.language.lower() == "python":
                result = self._execute_python_code(sandbox, request.code, request.timeout)
            else:
                return ExecutionResult(
                    success=False,
                    output="",
                    error=f"Unsupported language: {request.language}",
                    execution_time=time.time() - start_time
                )
            
            # Add execution time
            result.execution_time = time.time() - start_time
            return result
            
        except Exception as e:
            logger.error(f"❌ Sandbox execution failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Sandbox execution error: {str(e)}",
                execution_time=time.time() - start_time
            )
    
    async def _get_or_create_sandbox(self):
        """Get existing sandbox or create new one with optimal configuration"""
        
        # Check for existing sandboxes first
        sandboxes = await self.list_sandboxes()
        if sandboxes:
            self.current_sandbox = sandboxes[0]  # Connect to the first available sandbox
            logger.info(f"♻️ Connecting to existing sandbox: {self.current_sandbox.id}")
            return self.current_sandbox
        
        # Create new sandbox with Daytona SDK
        try:
            logger.info("🚀 Creating new Daytona sandbox...")
            
            # Initialize Daytona client with proper configuration
            config = DaytonaConfig(
                api_key=os.getenv('DAYTONA_API_KEY'),
                api_url=os.getenv('DAYTONA_API_URL'),
                target=os.getenv('DAYTONA_TARGET')
            )
            daytona = Daytona(config)
            
            # Create sandbox with basic parameters for Python development
            params = CreateSandboxBaseParams(language="python")
            self.current_sandbox = daytona.create(params)
            logger.info(f"✅ New Daytona sandbox created successfully: {self.current_sandbox.id}")
            
            # Set up workspace environment
            await self._setup_sandbox_environment()
            
            return self.current_sandbox
            
        except Exception as e:
            logger.error(f"❌ Failed to create Daytona sandbox: {e}")
            raise
    
    async def _setup_sandbox_environment(self):
        """Setup optimal environment in the sandbox"""
        try:
            # Test basic functionality with Daytona SDK
            test_code = "import sys; print(f'Python {sys.version}'); print('Sandbox ready!')"
            response = self.current_sandbox.process.code_run(test_code)
            logger.info(f"🔧 Sandbox environment ready: {response.result if hasattr(response, 'result') else 'OK'}")
                
        except Exception as e:
            logger.warning(f"⚠️ Sandbox setup warning: {e}")
    
    def _execute_python_code(self, sandbox, code: str, timeout: int) -> ExecutionResult:
        """Execute Python code in the Daytona sandbox"""
        try:
            logger.info(f"🐍 Executing Python code ({len(code)} chars)")
            
            # Use Daytona SDK code execution API
            response = sandbox.process.code_run(code)
            
            # Parse response
            success = response.exit_code == 0
            output = response.result if hasattr(response, 'result') else str(response)
            error = ""
            
            if response.exit_code != 0:
                success = False
                error = f"Exit code {response.exit_code}: {response.result}"
            
            logger.info(f"{'✅' if success else '❌'} Python execution {'completed' if success else 'failed'}")
            
            return ExecutionResult(
                success=success,
                output=output or "",
                error=error
            )
            
        except Exception as e:
            logger.error(f"❌ Python execution error: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Execution error: {str(e)}"
            )
    
    async def create_file(self, file_path: str, content: str) -> ExecutionResult:
        """Create a file in the sandbox workspace using Daytona process execution"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use process execution as a more reliable method for file creation
            # Escape content for shell safety
            escaped_content = content.replace("'", "'\"'\"'")
            
            # Create file using echo command
            command = f"echo '{escaped_content}' > '{file_path}'"
            response = sandbox.process.exec(command)
            
            if response.exit_code == 0:
                logger.info(f"✅ File created via process: {file_path}")
                return ExecutionResult(
                    success=True,
                    output=f"SUCCESS: File created successfully: {file_path}",
                    error=""
                )
            else:
                logger.error(f"❌ File creation process failed: {response.stderr}")
                return ExecutionResult(
                    success=False,
                    output="",
                    error=f"Failed to create file via process: {response.stderr}"
                )
            
        except Exception as e:
            logger.error(f"❌ File creation failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to create file: {str(e)}"
            )
    
    async def read_file(self, file_path: str) -> ExecutionResult:
        """Read a file from the sandbox workspace using Daytona process execution"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use process execution to read file content
            command = f"cat '{file_path}'"
            response = sandbox.process.exec(command)
            
            if response.exit_code == 0:
                logger.info(f"✅ File read via process: {file_path}")
                return ExecutionResult(
                    success=True,
                    output=f"File content of {file_path}:\n---\n{response.result}\n---",
                    error=""
                )
            else:
                logger.error(f"❌ File read process failed: {response.result}")
                return ExecutionResult(
                    success=False,
                    output="",
                    error=f"Failed to read file: {response.result}"
                )
            
        except Exception as e:
            logger.error(f"❌ File read failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to read file: {str(e)}"
            )
    
    async def list_directory(self, directory_path: str = ".") -> ExecutionResult:
        """List directory contents using Daytona process execution"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use process execution to list directory contents
            command = f"ls -la '{directory_path}'"
            response = sandbox.process.exec(command)
            
            if response.exit_code == 0:
                logger.info(f"✅ Directory listed via process: {directory_path}")
                return ExecutionResult(
                    success=True,
                    output=f"Directory listing for {directory_path}:\n{response.result}",
                    error=""
                )
            else:
                logger.error(f"❌ Directory listing process failed: {response.result}")
                return ExecutionResult(
                    success=False,
                    output="",
                    error=f"Failed to list directory: {response.result}"
                )
            
        except Exception as e:
            logger.error(f"❌ Directory listing failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to list directory: {str(e)}"
            )
    
    async def list_files(self, directory_path: str = ".") -> ExecutionResult:
        """Alias for list_directory to maintain API compatibility"""
        return await self.list_directory(directory_path)
    
    async def create_folder(self, path: str) -> ExecutionResult:
        """Create a directory using native Daytona SDK"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use correct Daytona SDK file system operations
            sandbox.fs.create_folder(path, "755")
            
            logger.info(f"✅ Directory created: {path}")
            return ExecutionResult(
                success=True,
                output=f"Directory created successfully: {path}",
                error=""
            )
            
        except Exception as e:
            logger.error(f"❌ Directory creation failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to create directory: {str(e)}"
            )
    
    async def delete_file(self, file_path: str) -> ExecutionResult:
        """Delete a file using native Daytona SDK"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use correct Daytona SDK file system operations
            sandbox.fs.delete_file(file_path)
            
            logger.info(f"✅ File deleted: {file_path}")
            return ExecutionResult(
                success=True,
                output=f"File deleted successfully: {file_path}",
                error=""
            )
            
        except Exception as e:
            logger.error(f"❌ File deletion failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to delete file: {str(e)}"
            )
    
    async def find_files(self, path: str, pattern: str) -> ExecutionResult:
        """Search for text patterns in files using native Daytona SDK"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use native Daytona SDK file system operations
            if not self.daytona:
                self._initialize_client()
            
            sandbox_obj = self.daytona.get(sandbox.id)
            results = sandbox_obj.fs.find_files(path=path, pattern=pattern)
            
            output = f"Search results for pattern '{pattern}' in {path}:\n"
            for match in results:
                output += f"File: {match.file}\n"
                output += f"Line {match.line}: {match.content}\n\n"
            
            logger.info(f"✅ File search completed: {path}")
            return ExecutionResult(
                success=True,
                output=output,
                error=""
            )
            
        except Exception as e:
            logger.error(f"❌ File search failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to search files: {str(e)}"
            )
    
    async def replace_in_files(self, files: list, pattern: str, new_value: str) -> ExecutionResult:
        """Replace text patterns in files using native Daytona SDK"""
        try:
            sandbox = await self._get_or_create_sandbox()
            
            # Use native Daytona SDK file system operations
            if not self.daytona:
                self._initialize_client()
            
            sandbox_obj = self.daytona.get(sandbox.id)
            sandbox_obj.fs.replace_in_files(files=files, pattern=pattern, new_value=new_value)
            
            output = f"Text replacement completed:\n"
            output += f"Pattern: '{pattern}' -> '{new_value}'\n"
            output += f"Files modified: {', '.join(files)}\n"
            
            logger.info(f"✅ Text replacement completed in {len(files)} files")
            return ExecutionResult(
                success=True,
                output=output,
                error=""
            )
            
        except Exception as e:
            logger.error(f"❌ Text replacement failed: {e}")
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to replace text in files: {str(e)}"
            )
    
    async def create_volume(self, name: str, size_gb: int = 1) -> dict:
        """Create a Daytona Volume (persistent storage)"""
        try:
            # Daytona SDK: create or get volume (size is handled by Daytona)
            volume = self.daytona.volume.get(name, create=True)
            logger.info(f"✅ Volume ready: {name} (id={volume.id})")
            return {"success": True, "volume": {"id": volume.id, "name": name}, "volume_id": volume.id, "name": name, "size_gb": size_gb}
        except Exception as e:
            logger.error(f"❌ Failed to create volume: {e}")
            return {"success": False, "error": str(e)}

    async def list_volumes(self) -> dict:
        """List Daytona Volumes"""
        try:
            volumes = self.daytona.volume.list()
            result = []
            for v in volumes:
                result.append({"id": v.id, "name": v.name, "size_gb": getattr(v, 'size', None)})
            logger.info(f"✅ Listed {len(result)} volumes")
            return {"success": True, "volumes": result}
        except Exception as e:
            logger.error(f"❌ Failed to list volumes: {e}")
            return {"success": False, "error": str(e), "volumes": []}

    async def delete_volume(self, volume_id: str = None, volume_name: str = None) -> dict:
        """Delete a Daytona Volume by ID or name"""
        try:
            if volume_name:
                # Delete by volume name - get the volume first
                volume = self.daytona.volume.get(volume_name, create=False)
                if volume:
                    self.daytona.volume.delete(volume)
                    logger.info(f"✅ Volume deleted: {volume_name}")
                    return {"success": True, "volume_name": volume_name, "message": "Volume deleted successfully"}
                else:
                    return {"success": False, "error": f"Volume with name {volume_name} not found"}
            elif volume_id:
                # Delete by volume ID - find volume in list by ID
                volumes = self.daytona.volume.list()
                volume = None
                for v in volumes:
                    if v.id == volume_id:
                        volume = v
                        break
                
                if volume:
                    self.daytona.volume.delete(volume)
                    logger.info(f"✅ Volume deleted: {volume_id}")
                    return {"success": True, "volume_id": volume_id, "message": "Volume deleted successfully"}
                else:
                    return {"success": False, "error": f"Volume with ID {volume_id} not found"}
            else:
                return {"success": False, "error": "Either volume_id or volume_name must be provided"}
        except Exception as e:
            logger.error(f"❌ Failed to delete volume: {e}")
            return {"success": False, "error": str(e)}

    async def create_sandbox_with_volume(self, volume_id: str, mount_path: str = "/home/daytona/volume") -> dict:
        """Create a new sandbox with a volume mounted"""
        try:
            # Create sandbox with volume mount
            params = CreateSandboxBaseParams(
                language="python",
                volumes=[VolumeMount(volumeId=volume_id, mountPath=mount_path)]
            )
            sandbox = self.daytona.create(params)
            
            # Update current sandbox reference
            self.current_sandbox = sandbox
            
            logger.info(f"✅ Created sandbox with volume {volume_id} mounted at {mount_path}")
            return {
                "success": True, 
                "sandbox_id": sandbox.id, 
                "volume_id": volume_id, 
                "mount_path": mount_path
            }
        except Exception as e:
            logger.error(f"❌ Failed to create sandbox with volume: {e}")
            return {"success": False, "error": str(e)}

    async def create_snapshot(self, name: str, image_name: str = None, dockerfile_path: str = None, 
                            packages: list = None, resources: dict = None) -> dict:
        """Create a custom Daytona Snapshot"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            # Build image based on parameters
            if dockerfile_path:
                # Use existing Dockerfile
                image = Image.from_dockerfile(dockerfile_path)
            elif image_name:
                # Use specific base image
                if ":" in image_name:
                    base_name, tag = image_name.split(":", 1)
                    if base_name == "debian":
                        image = Image.debian_slim(tag)
                    else:
                        # For other images, we'll need to use a different approach
                        # This is a simplified implementation
                        image = Image.debian_slim("3.12")
                else:
                    image = Image.debian_slim("3.12")
            else:
                # Default to Python environment
                image = Image.debian_slim("3.12")
            
            # Add packages if specified
            if packages:
                image = image.pip_install(packages)
            
            # Set up basic environment
            image = image.run_commands(
                "apt-get update && apt-get install -y git curl",
                "mkdir -p /home/daytona/workspace"
            ).workdir("/home/daytona/workspace")
            
            # Configure resources
            snapshot_resources = Resources(
                cpu=resources.get("cpu", 2) if resources else 2,
                memory=resources.get("memory", 4) if resources else 4,
                disk=resources.get("disk", 8) if resources else 8
            )
            
            # Create snapshot
            self.daytona.snapshot.create(
                CreateSnapshotParams(
                    name=name,
                    image=image,
                    resources=snapshot_resources
                ),
                on_logs=lambda log: logger.info(f"📸 Snapshot build: {log}")
            )
            
            logger.info(f"✅ Snapshot created: {name}")
            return {"success": True, "name": name, "message": "Snapshot created successfully"}
            
        except Exception as e:
            logger.error(f"❌ Failed to create snapshot: {e}")
            return {"success": False, "error": str(e)}

    async def list_snapshots(self) -> dict:
        """List available Daytona Snapshots"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            snapshots = self.daytona.snapshot.list()
            result = []
            for snapshot in snapshots:
                result.append({
                    "name": snapshot.name,
                    "state": getattr(snapshot, 'state', 'unknown'),
                    "created_at": getattr(snapshot, 'created_at', None)
                })
            
            logger.info(f"✅ Listed {len(result)} snapshots")
            return {"success": True, "snapshots": result}
            
        except Exception as e:
            logger.error(f"❌ Failed to list snapshots: {e}")
            return {"success": False, "error": str(e), "snapshots": []}

    async def delete_snapshot(self, name: str) -> dict:
        """Delete a Daytona Snapshot"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            # Find snapshot by name
            snapshots = self.daytona.snapshot.list()
            snapshot_to_delete = None
            for snapshot in snapshots:
                if snapshot.name == name:
                    snapshot_to_delete = snapshot
                    break
            
            if snapshot_to_delete:
                self.daytona.snapshot.delete(snapshot_to_delete)
                logger.info(f"✅ Snapshot deleted: {name}")
                return {"success": True, "name": name, "message": "Snapshot deleted successfully"}
            else:
                return {"success": False, "error": f"Snapshot '{name}' not found"}
                
        except Exception as e:
            logger.error(f"❌ Failed to delete snapshot: {e}")
            return {"success": False, "error": str(e)}

    async def create_sandbox_from_dynamic_image(self, packages: list = None, commands: list = None, 
                                              base_image: str = "debian:3.12", resources: dict = None) -> dict:
        """Create a sandbox using dynamic image building"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            # Build dynamic image
            image = Image.debian_slim("3.12")
            
            # Add packages
            if packages:
                image = image.pip_install(packages)
            
            # Run custom commands
            if commands:
                image = image.run_commands(*commands)
            
            # Set up workspace
            image = image.run_commands(
                "mkdir -p /home/daytona/workspace"
            ).workdir("/home/daytona/workspace")
            
            # Configure resources
            sandbox_resources = Resources(
                cpu=resources.get("cpu", 2) if resources else 2,
                memory=resources.get("memory", 4) if resources else 4,
                disk=resources.get("disk", 8) if resources else 8
            )
            
            # Create sandbox with dynamic image
            sandbox = self.daytona.create(
                CreateSandboxFromImageParams(
                    image=image,
                    resources=sandbox_resources
                ),
                timeout=0,
                on_snapshot_create_logs=lambda log: logger.info(f"🔨 Dynamic build: {log}")
            )
            
            logger.info(f"✅ Dynamic sandbox created: {sandbox.id}")
            return {
                "success": True, 
                "sandbox_id": sandbox.id,
                "message": "Dynamic sandbox created successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to create dynamic sandbox: {e}")
            return {"success": False, "error": str(e)}

    async def get_vnc_url(self, sandbox_id: str) -> str:
        """Get a VNC URL for the sandbox if supported by Daytona SDK (placeholder)"""
        try:
            # Daytona SDK may provide a method to get VNC URL; placeholder implementation
            sandbox = self.current_sandbox
            if not sandbox or getattr(sandbox, 'id', None) != sandbox_id:
                raise Exception("Sandbox not found or not active")
            # If SDK supports, return sandbox.get_vnc_url() or similar
            if hasattr(sandbox, 'get_vnc_url'):
                url = sandbox.get_vnc_url()
                logger.info(f"✅ VNC URL for sandbox {sandbox_id}: {url}")
                return url
            else:
                logger.warning("VNC URL not supported by Daytona SDK")
                return None
        except Exception as e:
            logger.error(f"❌ Failed to get VNC URL: {e}")
            return None

    # Git Operations
    async def git_clone(self, sandbox_id: str, url: str, path: str, branch: str = None, 
                       username: str = None, password: str = None) -> dict:
        """Clone a Git repository in the sandbox"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Build clone parameters
            clone_params = {
                "url": url,
                "path": path
            }
            
            if branch:
                clone_params["branch"] = branch
            if username and password:
                clone_params["username"] = username
                clone_params["password"] = password
            
            # Execute git clone
            sandbox.git.clone(**clone_params)
            
            logger.info(f"✅ Git repository cloned: {url} -> {path}")
            return {
                "success": True,
                "message": f"Repository cloned successfully to {path}",
                "url": url,
                "path": path,
                "branch": branch or "main"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to clone repository: {e}")
            return {"success": False, "error": str(e)}

    async def git_status(self, sandbox_id: str, path: str) -> dict:
        """Get Git repository status"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            status = sandbox.git.status(path)
            
            result = {
                "success": True,
                "current_branch": status.current_branch,
                "ahead": status.ahead,
                "behind": status.behind,
                "files": []
            }
            
            for file in status.file_status:
                result["files"].append({
                    "name": file.name,
                    "status": getattr(file, 'status', 'unknown')
                })
            
            logger.info(f"✅ Git status retrieved for: {path}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to get git status: {e}")
            return {"success": False, "error": str(e)}

    async def git_branches(self, sandbox_id: str, path: str) -> dict:
        """List Git branches"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            response = sandbox.git.branches(path)
            
            result = {
                "success": True,
                "branches": list(response.branches)
            }
            
            logger.info(f"✅ Git branches listed for: {path}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to list git branches: {e}")
            return {"success": False, "error": str(e)}

    async def git_create_branch(self, sandbox_id: str, path: str, branch_name: str) -> dict:
        """Create a new Git branch"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.git.create_branch(path, branch_name)
            
            logger.info(f"✅ Git branch created: {branch_name}")
            return {
                "success": True,
                "message": f"Branch '{branch_name}' created successfully",
                "branch_name": branch_name
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to create git branch: {e}")
            return {"success": False, "error": str(e)}

    async def git_checkout_branch(self, sandbox_id: str, path: str, branch_name: str) -> dict:
        """Switch to a Git branch"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.git.checkout_branch(path, branch_name)
            
            logger.info(f"✅ Switched to git branch: {branch_name}")
            return {
                "success": True,
                "message": f"Switched to branch '{branch_name}'",
                "branch_name": branch_name
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to checkout git branch: {e}")
            return {"success": False, "error": str(e)}

    async def git_delete_branch(self, sandbox_id: str, path: str, branch_name: str) -> dict:
        """Delete a Git branch"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.git.delete_branch(path, branch_name)
            
            logger.info(f"✅ Git branch deleted: {branch_name}")
            return {
                "success": True,
                "message": f"Branch '{branch_name}' deleted successfully",
                "branch_name": branch_name
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to delete git branch: {e}")
            return {"success": False, "error": str(e)}

    async def git_add(self, sandbox_id: str, path: str, files: list) -> dict:
        """Stage files for commit"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.git.add(path, files)
            
            logger.info(f"✅ Files staged: {files}")
            return {
                "success": True,
                "message": f"Files staged successfully: {', '.join(files)}",
                "files": files
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to stage files: {e}")
            return {"success": False, "error": str(e)}

    async def git_commit(self, sandbox_id: str, path: str, message: str, 
                        author_name: str, author_email: str) -> dict:
        """Commit staged changes"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.git.commit(path, message, author_name, author_email)
            
            logger.info(f"✅ Changes committed: {message}")
            return {
                "success": True,
                "message": f"Changes committed successfully",
                "commit_message": message,
                "author": f"{author_name} <{author_email}>"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to commit changes: {e}")
            return {"success": False, "error": str(e)}

    async def git_push(self, sandbox_id: str, path: str, username: str = None, password: str = None) -> dict:
        """Push changes to remote repository"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Build push parameters
            push_params = {"path": path}
            if username and password:
                push_params["username"] = username
                push_params["password"] = password
            
            sandbox.git.push(**push_params)
            
            logger.info(f"✅ Changes pushed to remote")
            return {
                "success": True,
                "message": "Changes pushed to remote repository successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to push changes: {e}")
            return {"success": False, "error": str(e)}

    async def git_pull(self, sandbox_id: str, path: str, username: str = None, password: str = None) -> dict:
        """Pull changes from remote repository"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Build pull parameters
            pull_params = {"path": path}
            if username and password:
                pull_params["username"] = username
                pull_params["password"] = password
            
            sandbox.git.pull(**pull_params)
            
            logger.info(f"✅ Changes pulled from remote")
            return {
                "success": True,
                "message": "Changes pulled from remote repository successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to pull changes: {e}")
            return {"success": False, "error": str(e)}

    # File System Operations
    async def fs_list_files(self, sandbox_id: str, path: str) -> dict:
        """List files and directories in a path"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Use the proper path format - empty string for root directory
            list_path = path if path and path not in [".", "/"] else ""
            print(f"DEBUG: Listing files in path: '{list_path}'")
            
            files = sandbox.fs.list_files(list_path)
            print(f"DEBUG: Found {len(list(files)) if files else 0} files")
            
            result = {
                "success": True,
                "path": path,
                "files": []
            }
            
            for file in files:
                print(f"DEBUG: File - name: {file.name}, is_dir: {file.is_dir}, size: {file.size}")
                result["files"].append({
                    "name": file.name,
                    "is_dir": file.is_dir,
                    "size": file.size,
                    "mod_time": str(file.mod_time) if hasattr(file, 'mod_time') else None
                })
            
            logger.info(f"✅ Files listed for path: {path}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to list files: {e}")
            return {"success": False, "error": str(e)}

    async def fs_create_folder(self, sandbox_id: str, path: str, permissions: str = "755") -> dict:
        """Create a directory with specific permissions"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            sandbox.fs.create_folder(path, permissions)
            
            logger.info(f"✅ Directory created: {path}")
            return {
                "success": True,
                "message": f"Directory '{path}' created successfully",
                "path": path,
                "permissions": permissions
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to create directory: {e}")
            return {"success": False, "error": str(e)}

    async def fs_upload_file(self, sandbox_id: str, content: bytes, destination: str) -> dict:
        """Upload a single file to the sandbox using direct upload_file method"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Use direct upload_file method as per Daytona SDK documentation
            sandbox.fs.upload_file(content, destination)
            
            logger.info(f"✅ File uploaded: {destination}")
            return {
                "success": True,
                "message": f"File uploaded successfully to {destination}",
                "destination": destination,
                "size": len(content)
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to upload file: {e}")
            return {"success": False, "error": str(e)}

    async def fs_upload_files(self, sandbox_id: str, files: list) -> dict:
        """Upload multiple files to the sandbox using Daytona SDK upload_files method"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Convert files to proper FileUpload format if needed
            files_to_upload = []
            for file_data in files:
                if isinstance(file_data, dict):
                    # Convert dict format to FileUpload object
                    from daytona_sdk import FileUpload
                    files_to_upload.append(FileUpload(
                        source=file_data["source"],
                        destination=file_data["destination"]
                    ))
                else:
                    # Assume it's already a FileUpload object
                    files_to_upload.append(file_data)
            
            # Use the official Daytona SDK upload_files method
            sandbox.fs.upload_files(files_to_upload)
            
            logger.info(f"✅ Files uploaded successfully: {[f.destination for f in files_to_upload]}")
            return {
                "success": True,
                "message": f"Successfully uploaded {len(files_to_upload)} files",
                "files": [f.destination for f in files_to_upload]
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to upload files: {e}")
            return {"success": False, "error": str(e)}

    async def fs_download_file(self, sandbox_id: str, file_path: str) -> dict:
        """Download a file from the sandbox"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            content = sandbox.fs.download_file(file_path)
            
            logger.info(f"✅ File downloaded: {file_path}")
            return {
                "success": True,
                "message": f"File downloaded successfully from {file_path}",
                "file_path": file_path,
                "content": content,
                "size": len(content) if content else 0
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to download file: {e}")
            return {"success": False, "error": str(e)}

    async def fs_read_file(self, sandbox_id: str, file_path: str) -> dict:
        """Read file content as text"""
        try:
            result = await self.fs_download_file(sandbox_id, file_path)
            if result["success"] and result.get("content"):
                try:
                    # Try to decode as UTF-8 text
                    text_content = result["content"].decode('utf-8')
                    result["text_content"] = text_content
                    result["message"] = f"File read successfully from {file_path}"
                except UnicodeDecodeError:
                    result["message"] = f"File downloaded but contains binary data: {file_path}"
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to read file: {e}")
            return {"success": False, "error": str(e)}

    async def fs_write_file(self, sandbox_id: str, file_path: str, content: str) -> dict:
        """Write text content to a file using Daytona SDK process.code_run method with Python"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Escape content for Python string
            escaped_content = content.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\t', '\\t')
            
            # Use Python code to write file content
            python_code = f'''
import os
dir_path = os.path.dirname("{file_path}")
if dir_path:  # Only create directories if path is not empty
    os.makedirs(dir_path, exist_ok=True)
with open("{file_path}", "w", encoding="utf-8") as f:
    f.write("{escaped_content}")
print("File written successfully")
'''
            
            result = sandbox.process.code_run(python_code)
            
            if result.exit_code != 0:
                raise Exception(f"Command failed with exit code {result.exit_code}: {result.result}")
            
            logger.info(f"✅ File written: {file_path}")
            return {
                "success": True,
                "message": f"File written successfully to {file_path}",
                "file_path": file_path,
                "size": len(content)
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to write file: {e}")
            return {"success": False, "error": str(e)}

    async def fs_delete_file(self, sandbox_id: str, file_path: str) -> dict:
        """Delete a file from the sandbox using Daytona SDK delete_file method"""
        try:
            if not self.daytona:
                self._initialize_client()
            
            sandbox = self.daytona.get(sandbox_id)
            
            # Use the official Daytona SDK delete_file method
            sandbox.fs.delete_file(file_path)
            
            logger.info(f"✅ File deleted: {file_path}")
            return {
                "success": True,
                "message": f"File '{file_path}' deleted successfully",
                "file_path": file_path
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to delete file: {e}")
            return {"success": False, "error": str(e)}
    
    # Declarative Builder Operations
    async def create_dynamic_image(self, base_image="debian:3.12", packages=None, commands=None, 
                                 workdir=None, env_vars=None, local_files=None, dockerfile_commands=None):
        """Create a dynamic image using Daytona's declarative builder"""
        try:
            from daytona import Image
            
            # Start with base image
            if base_image.startswith("debian"):
                version = base_image.split(":")[1] if ":" in base_image else "3.12"
                image = Image.debian_slim(version)
            else:
                image = Image.from_base(base_image)
            
            # Add packages
            if packages:
                image = image.pip_install(packages)
            
            # Run commands
            if commands:
                if isinstance(commands, str):
                    commands = [commands]
                image = image.run_commands(*commands)
            
            # Set working directory
            if workdir:
                image = image.workdir(workdir)
            
            # Set environment variables
            if env_vars:
                image = image.env(env_vars)
            
            # Add local files
            if local_files:
                for local_file in local_files:
                    image = image.add_local_file(local_file["source"], local_file["destination"])
            
            # Add dockerfile commands
            if dockerfile_commands:
                image = image.dockerfile_commands(dockerfile_commands)
            
            return {
                "success": True,
                "image": image,
                "message": "Dynamic image created successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Dynamic image creation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_sandbox_from_dynamic_image_advanced(self, image_config, resources=None, timeout=0):
        """Create a sandbox from a dynamic image with advanced configuration"""
        try:
            from daytona import CreateSandboxFromImageParams, Resources
            
            # Create dynamic image
            image_result = await self.create_dynamic_image(**image_config)
            if not image_result["success"]:
                return image_result
            
            image = image_result["image"]
            
            # Set up resources if provided
            sandbox_resources = None
            if resources:
                sandbox_resources = Resources(
                    cpu=resources.get("cpu", 1),
                    memory=resources.get("memory", 1),
                    disk=resources.get("disk", 3)
                )
            
            # Create sandbox with dynamic image
            sandbox = self.daytona.create(
                CreateSandboxFromImageParams(
                    image=image,
                    resources=sandbox_resources
                ),
                timeout=timeout,
                on_snapshot_create_logs=lambda log: logger.info(f"🔨 Build log: {log}")
            )
            
            return {
                "success": True,
                "sandbox": sandbox,
                "sandbox_id": sandbox.id if hasattr(sandbox, 'id') else None,
                "message": "Sandbox created from dynamic image successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Advanced dynamic sandbox creation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_prebuilt_snapshot_advanced(self, name, image_config, resources=None):
        """Create a pre-built snapshot with advanced configuration"""
        try:
            from daytona import CreateSnapshotParams, Resources
            import time
            
            # Generate unique name if not provided
            if not name:
                name = f"snapshot-{int(time.time())}"
            
            # Create dynamic image
            image_result = await self.create_dynamic_image(**image_config)
            if not image_result["success"]:
                return image_result
            
            image = image_result["image"]
            
            # Set up resources
            snapshot_resources = Resources(
                cpu=resources.get("cpu", 1) if resources else 1,
                memory=resources.get("memory", 1) if resources else 1,
                disk=resources.get("disk", 3) if resources else 3
            )
            
            # Create snapshot
            self.daytona.snapshot.create(
                CreateSnapshotParams(
                    name=name,
                    image=image,
                    resources=snapshot_resources
                ),
                on_logs=lambda log: logger.info(f"📸 Snapshot build log: {log}")
            )
            
            return {
                "success": True,
                "snapshot_name": name,
                "message": f"Pre-built snapshot '{name}' created successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Advanced snapshot creation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_image_from_dockerfile(self, dockerfile_path, additional_packages=None, additional_commands=None):
        """Create an image from an existing Dockerfile with optional enhancements"""
        try:
            from daytona import Image
            
            # Start with dockerfile
            image = Image.from_dockerfile(dockerfile_path)
            
            # Add additional packages if specified
            if additional_packages:
                image = image.pip_install(additional_packages)
            
            # Add additional commands if specified
            if additional_commands:
                if isinstance(additional_commands, str):
                    additional_commands = [additional_commands]
                image = image.run_commands(*additional_commands)
            
            return {
                "success": True,
                "image": image,
                "message": f"Image created from Dockerfile: {dockerfile_path}"
            }
            
        except Exception as e:
            logger.error(f"❌ Dockerfile image creation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    # LSP (Language Server Protocol) Operations
    async def create_lsp_server(self, language_id, path_to_project="workspace/project"):
        """Create an LSP server for a specific language"""
        try:
            # Map language string to supported languages
            supported_languages = ["python", "typescript", "javascript"]
            
            if language_id.lower() not in supported_languages:
                return {
                    "success": False,
                    "error": f"Unsupported language: {language_id}. Supported: {supported_languages}"
                }
            
            # Create LSP server using current sandbox
            sandbox = await self._get_or_create_sandbox()
            
            # Note: This is a placeholder implementation as the exact LSP API may vary
            # The actual implementation would depend on the Daytona SDK's LSP capabilities
            if hasattr(sandbox, 'create_lsp_server'):
                lsp_server = sandbox.create_lsp_server(
                    language_id=language_id,
                    path_to_project=path_to_project
                )
            else:
                # Fallback: setup LSP via command execution
                setup_result = self._execute_python_code(
                    sandbox,
                    f"print('LSP server setup for {language_id} at {path_to_project}')",
                    30
                )
                if not setup_result.success:
                    return {
                        "success": False,
                        "error": f"Failed to setup LSP server: {setup_result.error}"
                    }
                lsp_server = {"language": language_id, "project_path": path_to_project}
            
            return {
                "success": True,
                "lsp_server": lsp_server,
                "language": language_id,
                "project_path": path_to_project,
                "message": f"LSP server created for {language_id}"
            }
            
        except Exception as e:
            logger.error(f"❌ LSP server creation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_code_completions(self, lsp_server, file_path, line, character):
        """Get code completions for a specific position in a file"""
        try:
            # Note: This is a placeholder implementation
            # The actual implementation would depend on the Daytona SDK's LSP capabilities
            if hasattr(lsp_server, 'completions'):
                completions = lsp_server.completions(
                    path=file_path,
                    position={"line": line, "character": character}
                )
            else:
                # Fallback: basic completion simulation
                completions = [
                    {"label": "print", "kind": "function"},
                    {"label": "len", "kind": "function"},
                    {"label": "str", "kind": "class"}
                ]
            
            return {
                "success": True,
                "completions": completions,
                "file_path": file_path,
                "position": {"line": line, "character": character}
            }
            
        except Exception as e:
            logger.error(f"❌ Code completions error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def _cleanup_sandbox(self):
        """Clean up current sandbox"""
        if self.current_sandbox:
            try:
                self.current_sandbox.delete()
                logger.info("🗑️ Sandbox cleaned up")
            except Exception as e:
                logger.warning(f"⚠️ Sandbox cleanup warning: {e}")
            finally:
                self.current_sandbox = None
    
    async def cleanup(self):
        """Clean up all resources including volumes"""
        await self._cleanup_sandbox()
        logger.info("🧹 Daytona sandbox manager cleaned up")
    
    def __del__(self):
        """Cleanup on destruction"""
        if self.current_sandbox:
            try:
                self.current_sandbox.delete()
            except:
                pass
        
        # Clean up workspace volume
        if self.workspace_volume:
            try:
                # Note: This is synchronous cleanup in destructor
                # For proper async cleanup, use the cleanup() method
                if hasattr(self, 'daytona') and self.daytona:
                    self.daytona.volume.delete(self.workspace_volume)
            except:
                pass


# Global manager instance
_daytona_manager = None

async def get_daytona_manager() -> DaytonaSandboxManager:
    """Get or create global Daytona sandbox manager"""
    global _daytona_manager
    
    if _daytona_manager is None:
        try:
            _daytona_manager = DaytonaSandboxManager()
        except Exception as e:
            logger.error(f"❌ Failed to create Daytona manager: {e}")
            raise
    
    return _daytona_manager


# Compatibility interface - drop-in replacement for sandbox_executor
class DaytonaSandboxExecutor:
    """Drop-in replacement for existing sandbox executor using Daytona"""
    
    async def execute_code(self, request: ExecutionRequest) -> ExecutionResult:
        """Execute code using Daytona cloud sandbox"""
        manager = await get_daytona_manager()
        return await manager.execute_code(request)
    
    async def list_directory(self, directory_path: str = ".") -> ExecutionResult:
        """List directory contents using Daytona cloud sandbox"""
        manager = await get_daytona_manager()
        return await manager.list_directory(directory_path)


# Create global instance for compatibility
daytona_sandbox_manager = None

async def get_daytona_sandbox_manager():
    """Get the global Daytona sandbox manager instance"""
    global daytona_sandbox_manager
    if daytona_sandbox_manager is None:
        daytona_sandbox_manager = await get_daytona_manager()
    return daytona_sandbox_manager
