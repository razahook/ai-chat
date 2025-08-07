"""
Agent Toolkit - Secure wrappers around execution tools for AI agents
Provides standard tool functions that agents can use for file operations, 
shell commands, and project manipulation.
"""

import os
import subprocess
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

logger = logging.getLogger(__name__)

class AgentToolkit:
    """Secure toolkit providing standardized tool access for AI agents"""
    
    def __init__(self):
        # Serena client integration is handled at the application level
        # Tools are now accessed through the main application state
        logger.info("AgentToolkit initialized (Serena integration at app level)")
            
            # Initialize connection to pre-spun sandbox
            try:
                from daytona_pre_spin import get_pre_spun_sandbox
                self._daytona_sandbox = None  # Will be lazily loaded
                logger.info("AgentToolkit ready to use pre-spun Daytona sandbox")
            except ImportError as e:
                logger.warning(f"Daytona pre-spin not available: {e}")
                
        except ImportError as e:
            logger.warning(f"MCP client not available: {e}")
    
    async def _get_daytona_sandbox(self):
        """Get the pre-spun Daytona sandbox"""
        if self._daytona_sandbox is None:
            try:
                from daytona_pre_spin import get_pre_spun_sandbox
                self._daytona_sandbox = await get_pre_spun_sandbox()
                logger.info("Connected to pre-spun Daytona sandbox")
            except Exception as e:
                logger.error(f"Failed to connect to pre-spun sandbox: {e}")
        return self._daytona_sandbox
    
    # File Operations
    async def readFile(self, path: str) -> Dict[str, Any]:
        """Read file contents"""
        try:
            # Direct file reading (Serena tools handled at app level)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {"success": True, "content": content, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}
    
    async def writeFile(self, path: str, content: str) -> Dict[str, Any]:
        """Write content to file"""
        try:
            # Direct file writing (Serena tools handled at app level)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return {"success": True, "path": path, "message": "File created successfully"}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}
    
    async def listDirectory(self, path: str = ".") -> Dict[str, Any]:
        """List directory contents"""
        try:
            # Direct directory listing (Serena tools handled at app level)
            items = os.listdir(path)
            files = [item for item in items if os.path.isfile(os.path.join(path, item))]
            directories = [item for item in items if os.path.isdir(os.path.join(path, item))]
            return {"success": True, "files": files, "directories": directories, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}
    
    async def createFolder(self, path: str, permissions: str = "755") -> Dict[str, Any]:
        """Create a directory"""
        try:
            # Direct directory creation (Serena tools handled at app level)
            os.makedirs(path, exist_ok=True)
            return {"success": True, "path": path, "message": "Directory created successfully"}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}
    
    async def deleteFile(self, path: str) -> Dict[str, Any]:
        """Delete a file"""
        try:
            # Direct file deletion (Serena tools handled at app level)
            os.remove(path)
            return {"success": True, "path": path, "message": "File deleted successfully"}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}
    
    # Shell Operations
    async def runCommand(self, command: str, cwd: str = None) -> Dict[str, Any]:
        """Execute shell command"""
        try:
            # Direct command execution (Serena tools handled at app level)
            result = subprocess.run(
                command, 
                shell=True, 
                capture_output=True, 
                text=True, 
                cwd=cwd,
                timeout=30
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr,
                "return_code": result.returncode,
                "command": command
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out", "command": command}
        except Exception as e:
            return {"success": False, "error": str(e), "command": command}
    
    # Search Operations
    async def grepInFiles(self, term: str, directory: str = ".", file_pattern: str = "*") -> Dict[str, Any]:
        """Search for term in files"""
        try:
            # Direct file search implementation (Serena tools handled at application level)
            import os
            import re
            from pathlib import Path
            
            matches = []
            search_path = Path(directory)
            
            if not search_path.exists():
                return {"success": False, "error": f"Directory '{directory}' does not exist", "term": term}
            
            # Search through files
            for root, dirs, files in os.walk(search_path):
                for file in files:
                    if file_pattern == "*" or re.match(file_pattern.replace("*", ".*"), file):
                        file_path = Path(root) / file
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                for line_num, line in enumerate(f, 1):
                                    if term in line:
                                        matches.append({
                                            "file": str(file_path),
                                            "line": line_num,
                                            "content": line.strip(),
                                            "match": term
                                        })
                        except (PermissionError, UnicodeDecodeError):
                            continue  # Skip files we can't read
            
            return {
                "success": True,
                "matches": matches,
                "term": term,
                "directory": directory,
                "total_matches": len(matches)
            }
        except Exception as e:
            return {"success": False, "error": str(e), "term": term}
    
    # Code Operations
    async def generateCode(self, language: str, specification: str, style: str = "clean") -> Dict[str, Any]:
        """Generate code using Serena tools (handled at application level)"""
        try:
            # Serena code generation is now handled at the application level
            # This method provides a placeholder for future Serena integration
            return {
                "success": False, 
                "error": "Code generation is now handled by Serena at the application level",
                "language": language,
                "specification": specification,
                "style": style
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def validateCode(self, code: str, language: str, checks: List[str] = None) -> Dict[str, Any]:
        """Validate code using Serena tools (handled at application level)"""
        try:
            # Serena code validation is now handled at the application level
            # This method provides a placeholder for future Serena integration
            return {
                "success": False,
                "error": "Code validation is now handled by Serena at the application level", 
                "language": language,
                "checks": checks or ["syntax", "style"]
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

# Global toolkit instance
toolkit = AgentToolkit()

# Convenience functions for agents
async def readFile(path: str) -> Dict[str, Any]:
    """Read file contents"""
    return await toolkit.readFile(path)

async def writeFile(path: str, content: str) -> Dict[str, Any]:
    """Write content to file"""
    return await toolkit.writeFile(path, content)

async def runCommand(command: str, cwd: str = None) -> Dict[str, Any]:
    """Execute shell command"""
    return await toolkit.runCommand(command, cwd)

async def grepInFiles(term: str, directory: str = ".", file_pattern: str = "*") -> Dict[str, Any]:
    """Search for term in files"""
    return await toolkit.grepInFiles(term, directory, file_pattern)

async def listDirectory(path: str = ".") -> Dict[str, Any]:
    """List directory contents"""
    return await toolkit.listDirectory(path)

async def createFolder(path: str, permissions: str = "755") -> Dict[str, Any]:
    """Create a directory"""
    return await toolkit.createFolder(path, permissions)

async def deleteFile(path: str) -> Dict[str, Any]:
    """Delete a file"""
    return await toolkit.deleteFile(path)

async def generateCode(language: str, specification: str, style: str = "clean") -> Dict[str, Any]:
    """Generate code using MCP tools"""
    return await toolkit.generateCode(language, specification, style)

async def validateCode(code: str, language: str, checks: List[str] = None) -> Dict[str, Any]:
    """Validate code using MCP tools"""
    return await toolkit.validateCode(code, language, checks)