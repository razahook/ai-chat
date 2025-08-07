"""
Enhanced Agent System with Direct Tool Access
Provides AI agents with full access to execution tools and capabilities.
"""

import asyncio
import logging
import json
from typing import Dict, Any, List, Optional
from enum import Enum
from datetime import datetime

# Import the toolkit
from agent_toolkit import (
    readFile, writeFile, runCommand, grepInFiles, 
    listDirectory, createFolder, deleteFile, generateCode, validateCode
)

logger = logging.getLogger(__name__)

class AgentType(Enum):
    FRONTEND_DEV = "frontend-dev"
    BACKEND_DEV = "backend-dev"
    TEST_RUNNER = "test-runner"
    FULLSTACK_ARCHITECT = "fullstack-architect"
    GENERAL_PURPOSE = "general-purpose"

class ToolEnabledAgent:
    """Base class for agents with full tool access"""
    
    def __init__(self, agent_type: AgentType):
        self.agent_type = agent_type
        self.tools = {
            'readFile': readFile,
            'writeFile': writeFile,
            'runCommand': runCommand,
            'grepInFiles': grepInFiles,
            'listDirectory': listDirectory,
            'createFolder': createFolder,
            'deleteFile': deleteFile,
            'generateCode': generateCode,
            'validateCode': validateCode
        }
        logger.info(f"Initialized {agent_type.value} with tool access")
    
    async def log_action(self, action: str, details: Dict[str, Any] = None):
        """Log agent actions with timestamp"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": self.agent_type.value,
            "action": action,
            "details": details or {}
        }
        logger.info(f"[{self.agent_type.value.upper()}] {action}: {details}")
        return log_entry
    
    async def execute_task(self, task_description: str) -> Dict[str, Any]:
        """Execute a task - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement execute_task")

class FrontendDevAgent(ToolEnabledAgent):
    """Frontend development agent with full tool capabilities"""
    
    def __init__(self):
        super().__init__(AgentType.FRONTEND_DEV)
    
    async def execute_task(self, task_description: str) -> Dict[str, Any]:
        """Execute frontend development task"""
        await self.log_action("task_started", {"description": task_description})
        
        try:
            # Example: Create a React component
            if "react component" in task_description.lower():
                return await self._create_react_component(task_description)
            elif "css" in task_description.lower() or "style" in task_description.lower():
                return await self._handle_styling_task(task_description)
            elif "test" in task_description.lower():
                return await self._create_frontend_tests(task_description)
            else:
                return await self._general_frontend_task(task_description)
        except Exception as e:
            await self.log_action("task_failed", {"error": str(e)})
            return {"success": False, "error": str(e), "agent": self.agent_type.value}
    
    async def _create_react_component(self, task_description: str) -> Dict[str, Any]:
        """Create a React component with full tool access"""
        await self.log_action("creating_react_component", {"task": task_description})
        
        # Generate React component code
        code_result = await generateCode(
            language="javascript",
            specification=f"Create a React component based on: {task_description}",
            style="modern"
        )
        
        if not code_result.get("success"):
            return {"success": False, "error": "Failed to generate component code"}
        
        component_code = code_result.get("code", "")
        
        # Extract component name (basic parsing)
        component_name = "HelloWorld"  # Default
        if "component called" in task_description:
            try:
                component_name = task_description.split("component called ")[1].split()[0]
            except:
                pass
        
        # Ensure components directory exists
        await createFolder("frontend/src/components")
        
        # Write component file
        file_path = f"frontend/src/components/{component_name}.jsx"
        write_result = await writeFile(file_path, component_code)
        
        if write_result.get("success"):
            await self.log_action("component_created", {"file": file_path, "component": component_name})
            
            # Validate the code
            validation_result = await validateCode(component_code, "javascript", ["syntax", "react"])
            
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_react_component",
                "output": {
                    "file_created": file_path,
                    "component_name": component_name,
                    "code": component_code,
                    "validation": validation_result.get("validation", "No validation available")
                }
            }
        else:
            return {"success": False, "error": f"Failed to write component: {write_result.get('error')}"}
    
    async def _handle_styling_task(self, task_description: str) -> Dict[str, Any]:
        """Handle CSS/styling tasks"""
        await self.log_action("handling_styling_task", {"task": task_description})
        
        # Generate CSS code
        code_result = await generateCode(
            language="css",
            specification=f"Create CSS styles for: {task_description}",
            style="modern"
        )
        
        if not code_result.get("success"):
            return {"success": False, "error": "Failed to generate CSS code"}
        
        css_code = code_result.get("code", "")
        
        # Write CSS file
        file_path = "frontend/src/styles/generated.css"
        write_result = await writeFile(file_path, css_code)
        
        if write_result.get("success"):
            await self.log_action("styles_created", {"file": file_path})
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_styles",
                "output": {
                    "file_created": file_path,
                    "css_code": css_code
                }
            }
        else:
            return {"success": False, "error": f"Failed to write CSS: {write_result.get('error')}"}
    
    async def _create_frontend_tests(self, task_description: str) -> Dict[str, Any]:
        """Create frontend tests"""
        await self.log_action("creating_frontend_tests", {"task": task_description})
        
        # Generate test code
        test_code_result = await generateCode(
            language="javascript",
            specification=f"Create Jest/React Testing Library tests for: {task_description}",
            style="comprehensive"
        )
        
        if not test_code_result.get("success"):
            return {"success": False, "error": "Failed to generate test code"}
        
        test_code = test_code_result.get("code", "")
        
        # Write test file
        file_path = "frontend/src/__tests__/generated.test.js"
        write_result = await writeFile(file_path, test_code)
        
        if write_result.get("success"):
            await self.log_action("tests_created", {"file": file_path})
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_tests",
                "output": {
                    "file_created": file_path,
                    "test_code": test_code
                }
            }
        else:
            return {"success": False, "error": f"Failed to write test: {write_result.get('error')}"}
    
    async def _general_frontend_task(self, task_description: str) -> Dict[str, Any]:
        """Handle general frontend tasks"""
        await self.log_action("handling_general_frontend_task", {"task": task_description})
        
        # List current frontend structure
        structure = await listDirectory("frontend/src")
        
        return {
            "success": True,
            "agent": self.agent_type.value,
            "task": "general_frontend_task",
            "output": {
                "message": f"Frontend agent ready to handle: {task_description}",
                "current_structure": structure,
                "tools_available": list(self.tools.keys())
            }
        }

class BackendDevAgent(ToolEnabledAgent):
    """Backend development agent with full tool capabilities"""
    
    def __init__(self):
        super().__init__(AgentType.BACKEND_DEV)
    
    async def execute_task(self, task_description: str) -> Dict[str, Any]:
        """Execute backend development task"""
        await self.log_action("task_started", {"description": task_description})
        
        try:
            if "api" in task_description.lower() or "endpoint" in task_description.lower():
                return await self._create_api_endpoint(task_description)
            elif "database" in task_description.lower() or "model" in task_description.lower():
                return await self._handle_database_task(task_description)
            elif "test" in task_description.lower():
                return await self._create_backend_tests(task_description)
            else:
                return await self._general_backend_task(task_description)
        except Exception as e:
            await self.log_action("task_failed", {"error": str(e)})
            return {"success": False, "error": str(e), "agent": self.agent_type.value}
    
    async def _create_api_endpoint(self, task_description: str) -> Dict[str, Any]:
        """Create API endpoint with full tool access"""
        await self.log_action("creating_api_endpoint", {"task": task_description})
        
        # Generate API endpoint code
        code_result = await generateCode(
            language="python",
            specification=f"Create FastAPI endpoint for: {task_description}",
            style="production"
        )
        
        if not code_result.get("success"):
            return {"success": False, "error": "Failed to generate API code"}
        
        api_code = code_result.get("code", "")
        
        # Write API file
        file_path = "backend/api_endpoints/generated_endpoint.py"
        await createFolder("backend/api_endpoints")
        write_result = await writeFile(file_path, api_code)
        
        if write_result.get("success"):
            await self.log_action("api_endpoint_created", {"file": file_path})
            
            # Validate the code
            validation_result = await validateCode(api_code, "python", ["syntax", "fastapi"])
            
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_api_endpoint",
                "output": {
                    "file_created": file_path,
                    "api_code": api_code,
                    "validation": validation_result.get("validation", "No validation available")
                }
            }
        else:
            return {"success": False, "error": f"Failed to write API: {write_result.get('error')}"}
    
    async def _handle_database_task(self, task_description: str) -> Dict[str, Any]:
        """Handle database-related tasks"""
        await self.log_action("handling_database_task", {"task": task_description})
        
        # Generate database model code
        code_result = await generateCode(
            language="python",
            specification=f"Create database model/schema for: {task_description}",
            style="production"
        )
        
        if not code_result.get("success"):
            return {"success": False, "error": "Failed to generate database code"}
        
        db_code = code_result.get("code", "")
        
        # Write database model file
        file_path = "backend/models/generated_model.py"
        await createFolder("backend/models")
        write_result = await writeFile(file_path, db_code)
        
        if write_result.get("success"):
            await self.log_action("database_model_created", {"file": file_path})
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_database_model",
                "output": {
                    "file_created": file_path,
                    "db_code": db_code
                }
            }
        else:
            return {"success": False, "error": f"Failed to write model: {write_result.get('error')}"}
    
    async def _create_backend_tests(self, task_description: str) -> Dict[str, Any]:
        """Create backend tests"""
        await self.log_action("creating_backend_tests", {"task": task_description})
        
        # Generate test code
        test_code_result = await generateCode(
            language="python",
            specification=f"Create pytest tests for: {task_description}",
            style="comprehensive"
        )
        
        if not test_code_result.get("success"):
            return {"success": False, "error": "Failed to generate test code"}
        
        test_code = test_code_result.get("code", "")
        
        # Write test file
        file_path = "backend/tests/test_generated.py"
        await createFolder("backend/tests")
        write_result = await writeFile(file_path, test_code)
        
        if write_result.get("success"):
            await self.log_action("tests_created", {"file": file_path})
            return {
                "success": True,
                "agent": self.agent_type.value,
                "task": "create_tests",
                "output": {
                    "file_created": file_path,
                    "test_code": test_code
                }
            }
        else:
            return {"success": False, "error": f"Failed to write test: {write_result.get('error')}"}
    
    async def _general_backend_task(self, task_description: str) -> Dict[str, Any]:
        """Handle general backend tasks"""
        await self.log_action("handling_general_backend_task", {"task": task_description})
        
        # List current backend structure
        structure = await listDirectory("backend")
        
        return {
            "success": True,
            "agent": self.agent_type.value,
            "task": "general_backend_task",
            "output": {
                "message": f"Backend agent ready to handle: {task_description}",
                "current_structure": structure,
                "tools_available": list(self.tools.keys())
            }
        }

class TestRunnerAgent(ToolEnabledAgent):
    """Test runner agent with full tool capabilities"""
    
    def __init__(self):
        super().__init__(AgentType.TEST_RUNNER)
    
    async def execute_task(self, task_description: str) -> Dict[str, Any]:
        """Execute testing task"""
        await self.log_action("task_started", {"description": task_description})
        
        try:
            if "frontend" in task_description.lower() or "react" in task_description.lower():
                return await self._run_frontend_tests(task_description)
            elif "backend" in task_description.lower() or "python" in task_description.lower():
                return await self._run_backend_tests(task_description)
            else:
                return await self._run_all_tests(task_description)
        except Exception as e:
            await self.log_action("task_failed", {"error": str(e)})
            return {"success": False, "error": str(e), "agent": self.agent_type.value}
    
    async def _run_frontend_tests(self, task_description: str) -> Dict[str, Any]:
        """Run frontend tests"""
        await self.log_action("running_frontend_tests", {"task": task_description})
        
        # Run npm test
        test_result = await runCommand("npm test", cwd="frontend")
        
        await self.log_action("frontend_tests_completed", {
            "success": test_result.get("success"),
            "output": test_result.get("output", "")[:500]  # Truncate long output
        })
        
        return {
            "success": True,
            "agent": self.agent_type.value,
            "task": "run_frontend_tests",
            "output": {
                "test_results": test_result,
                "command_executed": "npm test",
                "working_directory": "frontend"
            }
        }
    
    async def _run_backend_tests(self, task_description: str) -> Dict[str, Any]:
        """Run backend tests"""
        await self.log_action("running_backend_tests", {"task": task_description})
        
        # Run pytest
        test_result = await runCommand("python -m pytest -v", cwd="backend")
        
        await self.log_action("backend_tests_completed", {
            "success": test_result.get("success"),
            "output": test_result.get("output", "")[:500]  # Truncate long output
        })
        
        return {
            "success": True,
            "agent": self.agent_type.value,
            "task": "run_backend_tests",
            "output": {
                "test_results": test_result,
                "command_executed": "python -m pytest -v",
                "working_directory": "backend"
            }
        }
    
    async def _run_all_tests(self, task_description: str) -> Dict[str, Any]:
        """Run all tests"""
        await self.log_action("running_all_tests", {"task": task_description})
        
        # Run both frontend and backend tests
        frontend_result = await self._run_frontend_tests("frontend tests")
        backend_result = await self._run_backend_tests("backend tests")
        
        return {
            "success": True,
            "agent": self.agent_type.value,
            "task": "run_all_tests",
            "output": {
                "frontend_tests": frontend_result.get("output"),
                "backend_tests": backend_result.get("output")
            }
        }

class ToolEnabledAgentOrchestrator:
    """Orchestrator for tool-enabled agents"""
    
    def __init__(self):
        self.agents = {
            AgentType.FRONTEND_DEV: FrontendDevAgent(),
            AgentType.BACKEND_DEV: BackendDevAgent(),
            AgentType.TEST_RUNNER: TestRunnerAgent()
        }
        logger.info("Initialized ToolEnabledAgentOrchestrator with all agents")
    
    async def execute_task(self, task_description: str, agent_type: str = None) -> Dict[str, Any]:
        """Execute task using appropriate agent"""
        
        # Auto-detect agent type if not specified
        if not agent_type:
            agent_type = self._detect_agent_type(task_description)
        
        # Convert string to enum
        if isinstance(agent_type, str):
            try:
                agent_type = AgentType(agent_type)
            except ValueError:
                return {"success": False, "error": f"Unknown agent type: {agent_type}"}
        
        agent = self.agents.get(agent_type)
        if not agent:
            return {"success": False, "error": f"Agent {agent_type.value} not available"}
        
        logger.info(f"Executing task with {agent_type.value}: {task_description[:100]}...")
        result = await agent.execute_task(task_description)
        logger.info(f"Task completed by {agent_type.value}: {result.get('success', False)}")
        
        return result
    
    def _detect_agent_type(self, task_description: str) -> AgentType:
        """Auto-detect appropriate agent type based on task description"""
        task_lower = task_description.lower()
        
        if any(keyword in task_lower for keyword in ["react", "component", "frontend", "css", "html", "javascript"]):
            return AgentType.FRONTEND_DEV
        elif any(keyword in task_lower for keyword in ["api", "backend", "database", "server", "python", "fastapi"]):
            return AgentType.BACKEND_DEV
        elif any(keyword in task_lower for keyword in ["test", "testing", "pytest", "jest", "coverage"]):
            return AgentType.TEST_RUNNER
        else:
            return AgentType.BACKEND_DEV  # Default to backend for general tasks

# Global orchestrator instance
orchestrator = ToolEnabledAgentOrchestrator()

# Convenience function
async def execute_agent_task(task_description: str, agent_type: str = None) -> Dict[str, Any]:
    """Execute a task using the tool-enabled agent system"""
    return await orchestrator.execute_task(task_description, agent_type)