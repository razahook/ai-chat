"""Dynamic File Manager for AI Agent Integration with Daytona

This module provides dynamic file discovery and management capabilities
for AI agents to interact with Daytona sandbox files based on task requirements.
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from pydantic import BaseModel
from datetime import datetime
import os
import mimetypes
from pathlib import Path

from daytona_sandbox_executor import get_daytona_manager
from ai_model_manager import get_ai_model_manager_instance, AIMessage

logger = logging.getLogger(__name__)


class FileDiscoveryMode(Enum):
    """File discovery modes for different task types"""
    TASK_SPECIFIC = "task_specific"  # Find files relevant to specific task
    CONTENT_BASED = "content_based"  # Find files based on content analysis
    EXTENSION_BASED = "extension_based"  # Find files by extension/type
    RECENT_MODIFIED = "recent_modified"  # Find recently modified files
    ALL_FILES = "all_files"  # Comprehensive file listing


class FileContext(BaseModel):
    """Context information about a file"""
    path: str
    name: str
    size: Optional[int] = None
    type: str  # file or directory
    extension: Optional[str] = None
    mime_type: Optional[str] = None
    relevance_score: float = 0.0
    content_preview: Optional[str] = None
    last_modified: Optional[datetime] = None


class TaskFileRequirements(BaseModel):
    """File requirements extracted from task description"""
    required_extensions: List[str] = []
    keywords: List[str] = []
    file_patterns: List[str] = []
    content_requirements: List[str] = []
    exclude_patterns: List[str] = []
    max_files: int = 50


class DynamicFileManager:
    """Dynamic file manager for AI agent integration"""
    
    def __init__(self):
        self.daytona_manager = None
        self.ai_manager = get_ai_model_manager_instance()
        self.file_cache = {}
        self.discovery_cache = {}
    
    async def _get_daytona_manager(self):
        """Get or initialize Daytona manager"""
        if not self.daytona_manager:
            self.daytona_manager = await get_daytona_manager()
        return self.daytona_manager
    
    async def analyze_task_for_file_requirements(self, task_description: str) -> TaskFileRequirements:
        """Use AI to analyze task and determine file requirements"""
        try:
            analysis_prompt = f"""
Analyze the following task and determine what types of files might be needed:

Task: {task_description}

Please identify:
1. File extensions that might be relevant (e.g., .py, .js, .html, .css, .md, .json, .txt)
2. Keywords that might appear in relevant filenames
3. File name patterns to look for
4. Content requirements (what should be inside the files)
5. Patterns to exclude

Respond in JSON format:
{{
    "required_extensions": ["list of extensions"],
    "keywords": ["list of keywords"],
    "file_patterns": ["list of patterns"],
    "content_requirements": ["list of content requirements"],
    "exclude_patterns": ["list of exclude patterns"],
    "max_files": 50
}}
"""
            
            messages = [AIMessage(role="user", content=analysis_prompt)]
            
            async for chunk in self.ai_manager.get_completion(
                messages=messages,
                provider="openrouter",
                model="openrouter/horizon-beta",
                temperature=0.3
            ):
                if chunk.get("type") == "content":
                    response_content = chunk.get("content", "")
                    
            # Try to extract JSON from response
            try:
                # Find JSON in the response
                start_idx = response_content.find('{')
                end_idx = response_content.rfind('}') + 1
                if start_idx != -1 and end_idx != -1:
                    json_str = response_content[start_idx:end_idx]
                    requirements_data = json.loads(json_str)
                    return TaskFileRequirements(**requirements_data)
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"Failed to parse AI response as JSON: {e}")
            
            # Fallback to basic analysis
            return self._basic_task_analysis(task_description)
            
        except Exception as e:
            logger.error(f"Error analyzing task for file requirements: {e}")
            return self._basic_task_analysis(task_description)
    
    def _basic_task_analysis(self, task_description: str) -> TaskFileRequirements:
        """Basic fallback analysis of task description"""
        task_lower = task_description.lower()
        
        # Common file extensions based on keywords
        extension_mapping = {
            'web': ['.html', '.css', '.js', '.jsx', '.ts', '.tsx'],
            'python': ['.py', '.ipynb', '.pyx'],
            'data': ['.csv', '.json', '.xml', '.yaml', '.yml'],
            'config': ['.env', '.ini', '.conf', '.config'],
            'document': ['.md', '.txt', '.doc', '.pdf'],
            'image': ['.png', '.jpg', '.jpeg', '.gif', '.svg'],
            'code': ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c']
        }
        
        required_extensions = []
        keywords = []
        
        for category, extensions in extension_mapping.items():
            if category in task_lower:
                required_extensions.extend(extensions)
                keywords.append(category)
        
        # Extract potential keywords from task
        words = task_lower.split()
        potential_keywords = [word for word in words if len(word) > 3 and word.isalpha()]
        keywords.extend(potential_keywords[:10])  # Limit to 10 keywords
        
        return TaskFileRequirements(
            required_extensions=list(set(required_extensions)),
            keywords=keywords,
            file_patterns=['*'],
            content_requirements=[],
            exclude_patterns=['.git', '__pycache__', 'node_modules', '.env'],
            max_files=50
        )
    
    async def discover_relevant_files(
        self, 
        task_description: str, 
        mode: FileDiscoveryMode = FileDiscoveryMode.TASK_SPECIFIC,
        directory: str = "."
    ) -> List[FileContext]:
        """Discover files relevant to the given task"""
        try:
            # Analyze task requirements
            requirements = await self.analyze_task_for_file_requirements(task_description)
            
            # Get Daytona manager
            daytona_manager = await self._get_daytona_manager()
            
            # Get all files recursively
            all_files = await self._get_all_files_recursive(daytona_manager, directory)
            
            # Filter and score files based on requirements
            relevant_files = []
            
            for file_info in all_files:
                if file_info['type'] == 'file':
                    file_context = await self._create_file_context(file_info, requirements)
                    if file_context.relevance_score > 0:
                        relevant_files.append(file_context)
            
            # Sort by relevance score
            relevant_files.sort(key=lambda x: x.relevance_score, reverse=True)
            
            # Limit results
            return relevant_files[:requirements.max_files]
            
        except Exception as e:
            logger.error(f"Error discovering relevant files: {e}")
            return []
    
    async def _get_all_files_recursive(self, daytona_manager, directory: str, max_depth: int = 5) -> List[Dict]:
        """Recursively get all files from directory"""
        all_files = []
        
        async def _scan_directory(dir_path: str, current_depth: int = 0):
            if current_depth >= max_depth:
                return
            
            try:
                result = await daytona_manager.list_directory(dir_path)
                if result.success:
                    lines = result.output.split('\n')[1:]  # Skip header
                    
                    for line in lines:
                        if line.strip():
                            if line.startswith('[DIR]'):
                                dir_name = line[5:].strip()
                                if not any(exclude in dir_name for exclude in ['.git', '__pycache__', 'node_modules']):
                                    subdir_path = f"{dir_path}/{dir_name}" if dir_path != "." else dir_name
                                    all_files.append({
                                        'name': dir_name,
                                        'path': subdir_path,
                                        'type': 'directory'
                                    })
                                    await _scan_directory(subdir_path, current_depth + 1)
                            
                            elif line.startswith('[FILE]'):
                                parts = line[6:].strip()
                                if '(' in parts and parts.endswith(')'):
                                    name = parts[:parts.rfind('(')].strip()
                                    size_info = parts[parts.rfind('('):]
                                else:
                                    name = parts
                                    size_info = ""
                                
                                file_path = f"{dir_path}/{name}" if dir_path != "." else name
                                all_files.append({
                                    'name': name,
                                    'path': file_path,
                                    'type': 'file',
                                    'size_info': size_info
                                })
            except Exception as e:
                logger.warning(f"Error scanning directory {dir_path}: {e}")
        
        await _scan_directory(directory)
        return all_files
    
    async def _create_file_context(self, file_info: Dict, requirements: TaskFileRequirements) -> FileContext:
        """Create file context with relevance scoring"""
        file_path = file_info['path']
        file_name = file_info['name']
        
        # Calculate relevance score
        relevance_score = 0.0
        
        # Extension matching
        file_ext = Path(file_name).suffix.lower()
        if file_ext in requirements.required_extensions:
            relevance_score += 3.0
        
        # Keyword matching in filename
        file_name_lower = file_name.lower()
        for keyword in requirements.keywords:
            if keyword.lower() in file_name_lower:
                relevance_score += 2.0
        
        # Pattern matching
        for pattern in requirements.file_patterns:
            if pattern == '*' or pattern.lower() in file_name_lower:
                relevance_score += 1.0
        
        # Exclude patterns
        for exclude_pattern in requirements.exclude_patterns:
            if exclude_pattern.lower() in file_name_lower:
                relevance_score = 0.0
                break
        
        # Determine MIME type
        mime_type, _ = mimetypes.guess_type(file_name)
        
        return FileContext(
            path=file_path,
            name=file_name,
            type=file_info['type'],
            extension=file_ext,
            mime_type=mime_type,
            relevance_score=relevance_score,
            size=self._parse_size_info(file_info.get('size_info', ''))
        )
    
    def _parse_size_info(self, size_info: str) -> Optional[int]:
        """Parse size information from file listing"""
        try:
            if 'bytes' in size_info:
                return int(size_info.split()[0].replace('(', '').replace(',', ''))
        except:
            pass
        return None
    
    async def get_file_content_preview(self, file_path: str, max_lines: int = 10) -> Optional[str]:
        """Get a preview of file content"""
        try:
            daytona_manager = await self._get_daytona_manager()
            result = await daytona_manager.read_file(file_path)
            
            if result.success:
                # Extract content from the formatted output
                content_lines = result.output.split('\n')
                if len(content_lines) >= 3 and content_lines[1] == '---':
                    end_index = -1
                    for i in range(2, len(content_lines)):
                        if content_lines[i] == '---':
                            end_index = i
                            break
                    
                    if end_index > 2:
                        file_content = '\n'.join(content_lines[2:end_index])
                    else:
                        file_content = '\n'.join(content_lines[2:])
                else:
                    file_content = result.output
                
                # Return preview (first max_lines)
                preview_lines = file_content.split('\n')[:max_lines]
                return '\n'.join(preview_lines)
            
        except Exception as e:
            logger.error(f"Error getting file preview for {file_path}: {e}")
        
        return None
    
    async def request_files_for_task(self, task_description: str) -> Dict[str, Any]:
        """Main method to request relevant files for a task"""
        try:
            # Discover relevant files
            relevant_files = await self.discover_relevant_files(task_description)
            
            # Get content previews for top files
            files_with_previews = []
            for file_context in relevant_files[:10]:  # Preview top 10 files
                preview = await self.get_file_content_preview(file_context.path)
                file_context.content_preview = preview
                files_with_previews.append(file_context)
            
            return {
                "success": True,
                "task_description": task_description,
                "total_files_found": len(relevant_files),
                "files_with_previews": len(files_with_previews),
                "relevant_files": [file.dict() for file in files_with_previews],
                "all_relevant_files": [file.dict() for file in relevant_files],
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error requesting files for task: {e}")
            return {
                "success": False,
                "error": str(e),
                "task_description": task_description,
                "timestamp": datetime.utcnow().isoformat()
            }


# Global instance
_dynamic_file_manager = None


def get_dynamic_file_manager() -> DynamicFileManager:
    """Get global dynamic file manager instance"""
    global _dynamic_file_manager
    if _dynamic_file_manager is None:
        _dynamic_file_manager = DynamicFileManager()
    return _dynamic_file_manager


# Enhanced tools for AI agents
DYNAMIC_FILE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "discover_relevant_files",
            "description": "Discover files in the Daytona sandbox that are relevant to the current task",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_description": {
                        "type": "string",
                        "description": "Description of the task to find relevant files for"
                    },
                    "directory": {
                        "type": "string",
                        "description": "Directory to search in (default: current directory)",
                        "default": "."
                    }
                },
                "required": ["task_description"],
                "additionalProperties": False
            },
            "strict": True
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_file_content_preview",
            "description": "Get a preview of file content to understand what's in the file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to preview"
                    },
                    "max_lines": {
                        "type": "integer",
                        "description": "Maximum number of lines to preview (default: 10)",
                        "default": 10
                    }
                },
                "required": ["file_path"],
                "additionalProperties": False
            },
            "strict": True
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_files_for_task",
            "description": "Request all relevant files for a specific task with analysis and previews",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_description": {
                        "type": "string",
                        "description": "Detailed description of the task"
                    }
                },
                "required": ["task_description"],
                "additionalProperties": False
            },
            "strict": True
        }
    }
]