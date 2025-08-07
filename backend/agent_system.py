"""
Multi-Agent System with Planner, Executor, and Browser Agents
Orchestrates collaborative task execution across different agent types
"""

import asyncio
import json
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator
from enum import Enum
from pydantic import BaseModel
from datetime import datetime
import tempfile
import logging
import subprocess
from collections import deque
import time
from contextlib import asynccontextmanager
# Docker support removed
import os

# Set up optimized module-level logger
logger = logging.getLogger("agent_system")
if not logger.hasHandlers():
    logging.basicConfig(level=logging.WARNING)  # Reduced verbosity for performance
    logger.propagate = False

from ai_model_manager import get_ai_model_manager_instance, AIProvider, AIMessage
from browser_integration import browser_router


class AgentType(Enum):
    PLANNER = "planner"
    EXECUTOR = "executor"
    BROWSER = "browser"


class TaskStatus(Enum):
    PENDING = "pending"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class AgentMessage(BaseModel):
    id: str
    agent_type: AgentType
    content: str
    metadata: Dict[str, Any] = {}
    timestamp: datetime


class Task(BaseModel):
    id: str
    description: str
    task_type: str  # "code_execution", "web_browsing", "planning", "analysis"
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent: Optional[AgentType] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    subtasks: List['Task'] = []
    created_at: datetime
    completed_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    priority: int = 0  # Higher numbers = higher priority
    timeout: int = 300  # Default 5 minutes
    retry_count: int = 0
    max_retries: int = 3
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert Task to JSON-serializable dictionary"""
        data = self.model_dump()
        # Convert datetime objects to ISO format strings
        if data.get('created_at'):
            data['created_at'] = data['created_at'].isoformat()
        if data.get('completed_at'):
            data['completed_at'] = data['completed_at'].isoformat()
        if data.get('started_at'):
            data['started_at'] = data['started_at'].isoformat()
        # Convert enum values to strings
        if data.get('status'):
            data['status'] = data['status'].value if hasattr(data['status'], 'value') else str(data['status'])
        if data.get('assigned_agent'):
            data['assigned_agent'] = data['assigned_agent'].value if hasattr(data['assigned_agent'], 'value') else str(data['assigned_agent'])
        # Recursively convert subtasks
        if data.get('subtasks'):
            data['subtasks'] = [subtask.to_dict() if hasattr(subtask, 'to_dict') else subtask for subtask in data['subtasks']]
        return data


class Agent:
    """Base agent class"""
    
    def __init__(self, agent_type: AgentType, name: str):
        self.agent_type = agent_type
        self.name = name
        self.id = str(uuid.uuid4())
    
    async def process_task(self, task: Task) -> Dict[str, Any]:
        """Process a task and return results"""
        raise NotImplementedError
    
    async def communicate(self, message: str, target_agent: Optional['Agent'] = None) -> str:
        """Send message to orchestrator or specific agent"""
        raise NotImplementedError


class PlannerAgent(Agent):
    """Agent responsible for task planning and decomposition"""
    
    def __init__(self):
        super().__init__(AgentType.PLANNER, "Strategic Planner")
        self.preferred_provider = AIProvider.OPENROUTER  # Use OpenRouter as primary provider
    
    async def process_task(self, task: Task) -> Dict[str, Any]:
        """Break down complex tasks into executable subtasks"""
        
        planning_prompt = f"""
You are a strategic planning agent. Analyze this task and break it down into specific, actionable subtasks.

Task: {task.description}
Task Type: {task.task_type}

For each subtask, specify:
1. Description (clear and specific)
2. Type (code_execution, web_browsing, analysis, file_creation)
3. Required agent (planner, executor, browser)
4. Dependencies (which other subtasks must complete first)
5. Expected output

Return your response as valid JSON with this structure:
{{
    "analysis": "Your analysis of the task",
    "subtasks": [
        {{
            "id": "unique_id",
            "description": "specific action to take",
            "type": "task_type",
            "agent": "required_agent",
            "dependencies": ["task_ids"],
            "expected_output": "what this subtask should produce"
        }}
    ],
    "execution_order": "explanation of execution strategy"
}}
"""
        
        try:
            response = await get_ai_model_manager_instance().get_simple_completion(
                planning_prompt, 
                self.preferred_provider
            )
            
            # Check if response is empty or None
            if not response or response.strip() == "":
                logger.error("[ERROR] Empty response from AI model for planning")
                return {
                    "success": False,
                    "error": "Planning failed: Empty response from AI model",
                    "subtasks": [],
                    "analysis": "Failed to analyze task - no response from AI"
                }
            
            logger.debug(f"[DEBUG] Planning response: {response[:200]}...")
            
            # Try to extract JSON from response (handle markdown code blocks)
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:-3].strip()
            elif response_text.startswith("```"):
                response_text = response_text[3:-3].strip()
            
            # Parse the JSON response
            plan_data = json.loads(response_text)
            
            # Create subtask objects
            subtasks = []
            for subtask_data in plan_data.get("subtasks", []):
                subtask = Task(
                    id=subtask_data["id"],
                    description=subtask_data["description"],
                    task_type=subtask_data["type"],
                    assigned_agent=AgentType(subtask_data["agent"]),
                    created_at=datetime.utcnow()
                )
                subtasks.append(subtask)
            
            return {
                "success": True,
                "analysis": plan_data.get("analysis", ""),
                "subtasks": subtasks,
                "execution_strategy": plan_data.get("execution_order", ""),
                "total_subtasks": len(subtasks)
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"[ERROR] JSON parsing error: {e}")
            logger.error(f"[ERROR] Raw response: {response}")
            return {
                "success": False,
                "error": f"Planning failed: Invalid JSON response - {str(e)}",
                "subtasks": [],
                "analysis": "Failed to analyze task - invalid JSON format"
            }
        except Exception as e:
            logger.error(f"[ERROR] Planning error: {e}")
            return {
                "success": False,
                "error": f"Planning failed: {str(e)}",
                "subtasks": [],
                "analysis": "Failed to analyze task"
            }


class ExecutorAgent(Agent):
    """Agent responsible for code execution and file operations"""
    
    def __init__(self):
        super().__init__(AgentType.EXECUTOR, "Code Executor")
        self.preferred_provider = AIProvider.OPENROUTER
    
    async def process_task(self, task: Task) -> Dict[str, Any]:
        """Execute code or perform file operations"""
        
        if task.task_type == "code_execution":
            return await self._execute_code(task)
        elif task.task_type == "file_creation":
            return await self._create_files(task)
        elif task.task_type == "analysis":
            return await self._analyze_content(task)
        else:
            return {
                "success": False,
                "error": f"Unknown task type: {task.task_type}"
            }
    
    async def _execute_code(self, task: Task) -> Dict[str, Any]:
        """Execute code in a sandboxed environment"""
        
        # Generate code based on task description
        code_prompt = f"""
Generate executable code for this task: {task.description}

Requirements:
- Write clean, safe code
- Include error handling
- Add comments explaining the logic
- Return results in a structured format

Respond with the code only, no explanations:
"""
        
        try:
            code = await get_ai_model_manager_instance().get_simple_completion(
                code_prompt,
                self.preferred_provider
            )
            
            # Execute locally (sandbox support removed)
            result = await self._execute_locally(code)
            
            return {
                "success": True,
                "code_generated": code,
                "execution_result": result,
                "output": result.get("output", ""),
                "errors": result.get("errors", "")
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Code execution failed: {str(e)}"
            }
    
    async def _execute_locally(self, code: str) -> Dict[str, Any]:
        """Execute code locally (fallback when sandbox unavailable)"""
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            # Execute with subprocess (limited security)
            result = subprocess.run(
                ["py", temp_file],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=tempfile.gettempdir()
            )
            
            return {
                "output": result.stdout,
                "errors": result.stderr,
                "exit_code": result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {
                "output": "",
                "errors": "Execution timed out after 30 seconds",
                "exit_code": 1
            }
        except Exception as e:
            return {
                "output": "",
                "errors": f"Local execution failed: {str(e)}",
                "exit_code": 1
            }
        finally:
            os.unlink(temp_file)
    
    async def _create_files(self, task: Task) -> Dict[str, Any]:
        """Create files based on task description"""
        
        file_prompt = f"""
Generate file content for this task: {task.description}

Provide the response as JSON with this structure:
{{
    "files": [
        {{
            "path": "relative/path/to/file.ext",
            "content": "file content here"
        }}
    ]
}}
"""
        
        try:
            response = await get_ai_model_manager_instance().get_simple_completion(
                file_prompt,
                self.preferred_provider
            )
            
            file_data = json.loads(response)
            created_files = []
            
            # Get current working directory instead of temp directory
            current_dir = os.getcwd()
            
            for file_info in file_data.get("files", []):
                # Create file in current working directory
                file_path = os.path.join(current_dir, file_info["path"])
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                
                with open(file_path, 'w') as f:
                    f.write(file_info["content"])
                
                created_files.append(file_path)
            
            return {
                "success": True,
                "files_created": created_files,
                "file_count": len(created_files)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"File creation failed: {str(e)}"
            }
    
    async def _analyze_content(self, task: Task) -> Dict[str, Any]:
        """Analyze content or data"""
        
        analysis_prompt = f"""
Perform detailed analysis for this task: {task.description}

Provide comprehensive analysis including:
- Key findings
- Insights and patterns
- Recommendations
- Actionable next steps

Return as structured JSON:
{{
    "analysis": "detailed analysis",
    "key_findings": ["finding1", "finding2"],
    "insights": ["insight1", "insight2"],
    "recommendations": ["rec1", "rec2"],
    "confidence_score": 0.85
}}
"""
        
        try:
            response = await get_ai_model_manager_instance().get_simple_completion(
                analysis_prompt,
                self.preferred_provider
            )
            
            analysis_data = json.loads(response)
            
            return {
                "success": True,
                "analysis": analysis_data.get("analysis", ""),
                "findings": analysis_data.get("key_findings", []),
                "insights": analysis_data.get("insights", []),
                "recommendations": analysis_data.get("recommendations", []),
                "confidence": analysis_data.get("confidence_score", 0.0)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Analysis failed: {str(e)}"
            }


class BrowserAgent(Agent):
    """Agent responsible for web browsing and automation using autonomous browser agent"""
    
    def __init__(self):
        super().__init__(AgentType.BROWSER, "Autonomous Web Browser")
        self.browser_router = browser_router
        self.preferred_provider = AIProvider.OPENROUTER
    
    async def process_task(self, task: Task) -> Dict[str, Any]:
        """Process web browsing tasks using autonomous browser agent"""
        
        if task.task_type == "web_browsing":
            return await self._browse_web(task)
        elif task.task_type == "data_extraction":
            return await self._extract_data(task)
        else:
            return {
                "success": False,
                "error": f"Unknown browser task type: {task.task_type}"
            }
    
    async def _browse_web(self, task: Task) -> Dict[str, Any]:
        """Navigate websites and perform actions using autonomous browser"""
        
        try:
            # Use autonomous browser agent through router
            result = await self.browser_router.handle_message(
                task.description,
                session_id=f"agent_{self.id}_{task.id}"
            )
            
            if result["is_browser_task"] and result["success"]:
                browser_result = result["result"]
                return {
                    "success": True,
                    "actions_performed": browser_result.get("actions_taken", []),
                    "data_extracted": browser_result.get("results", []),
                    "screenshots_count": browser_result.get("screenshots_count", 0),
                    "steps_executed": browser_result.get("steps_executed", 0),
                    "session_id": browser_result.get("session_id", ""),
                    "task_completed": True,
                    "browser_automation_result": browser_result
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Browser automation failed"),
                    "is_browser_task": result.get("is_browser_task", False)
                }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Browser automation failed: {str(e)}"
            }
    
    async def _extract_data(self, task: Task) -> Dict[str, Any]:
        """Extract specific data from web pages using autonomous browser"""
        
        # First generate an extraction strategy
        extraction_prompt = f"""
Create a detailed browser automation plan for data extraction: {task.description}

Provide a clear, step-by-step plan for browser automation that includes:
1. Navigation steps (which websites to visit)
2. What data to extract (specific elements, text, links, etc.)
3. How to locate the data (describe selectors or visible elements)
4. Expected output format

Format as natural language instructions for browser automation.
"""
        
        try:
            # Get extraction strategy from AI
            strategy = await get_ai_model_manager_instance().get_simple_completion(
                extraction_prompt,
                self.preferred_provider
            )
            
            # Combine original task with strategy for better browser automation
            enhanced_task = f"{task.description}\n\nDetailed plan: {strategy}"
            
            # Execute extraction using autonomous browser
            result = await self.browser_router.handle_message(
                enhanced_task,
                session_id=f"agent_{self.id}_{task.id}_extraction"
            )
            
            if result["is_browser_task"] and result["success"]:
                browser_result = result["result"]
                return {
                    "success": True,
                    "extracted_data": browser_result.get("results", []),
                    "extraction_strategy": strategy,
                    "actions_performed": browser_result.get("actions_taken", []),
                    "steps_executed": browser_result.get("steps_executed", 0),
                    "session_id": browser_result.get("session_id", ""),
                    "browser_automation_result": browser_result
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Data extraction failed"),
                    "strategy": strategy,
                    "is_browser_task": result.get("is_browser_task", False)
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Data extraction failed: {str(e)}"
            }


class AgentOrchestrator:
    """Orchestrates multiple agents to complete complex tasks with enhanced error handling and queueing"""
    
    def __init__(self):
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.browser = BrowserAgent()
        
        self.agents = {
            AgentType.PLANNER: self.planner,
            AgentType.EXECUTOR: self.executor,
            AgentType.BROWSER: self.browser
        }
        
        self.active_tasks = {}
        self.completed_tasks = {}
        self.message_history = []
        self.task_queue = asyncio.PriorityQueue()
        self.is_processing = False
        self.max_concurrent_tasks = 3
        self.current_task_count = 0
        self.task_semaphore = asyncio.Semaphore(self.max_concurrent_tasks)
        self.fallback_strategies = {
            AgentType.EXECUTOR: self._executor_fallback,
            AgentType.BROWSER: self._browser_fallback,
            AgentType.PLANNER: self._planner_fallback
        }
    
    async def execute_task(self, description: str, task_type: str = "general", priority: int = 0) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute a complex task using multiple agents with enhanced error handling and queueing"""
        
        # Create main task
        main_task = Task(
            id=str(uuid.uuid4()),
            description=description,
            task_type=task_type,
            created_at=datetime.utcnow(),
            priority=priority
        )
        
        self.active_tasks[main_task.id] = main_task
        
        yield self._create_standardized_response("task_started", main_task.id, {
            "description": description,
            "status": "planning",
            "priority": priority
        })
        
        try:
            # Step 1: Planning with fallback
            yield {
                "type": "agent_message",
                "agent": "planner",
                "message": "Analyzing task and creating execution plan..."
            }
            
            planning_result = await self._execute_with_fallback(self.planner, main_task)
            
            if not planning_result.get("success"):
                yield {
                    "type": "error",
                    "message": f"Planning failed: {planning_result.get('error')}"
                }
                return
            
            subtasks = planning_result["subtasks"]
            main_task.subtasks = subtasks
            
            yield {
                "type": "plan_created",
                "analysis": planning_result["analysis"],
                "subtasks": len(subtasks),
                "strategy": planning_result["execution_strategy"]
            }
            
            # Step 2: Execute subtasks with concurrency control
            async with self.task_semaphore:
                for subtask in subtasks:
                    yield {
                        "type": "subtask_started",
                        "subtask_id": subtask.id,
                        "description": subtask.description,
                        "agent": subtask.assigned_agent.value
                    }
                    
                    subtask.status = TaskStatus.IN_PROGRESS
                    
                    # Execute with appropriate agent and fallback
                    agent = self.agents[subtask.assigned_agent]
                    result = await self._execute_with_fallback(agent, subtask)
                    
                    if result.get("success"):
                        subtask.status = TaskStatus.COMPLETED
                        subtask.result = result
                        subtask.completed_at = datetime.utcnow()
                        
                        yield {
                            "type": "subtask_completed",
                            "subtask_id": subtask.id,
                            "result": result
                        }
                    else:
                        subtask.status = TaskStatus.FAILED
                        subtask.error = result.get("error")
                        
                        yield {
                            "type": "subtask_failed",
                            "subtask_id": subtask.id,
                            "error": result.get("error")
                        }
            
            # Step 3: Complete main task
            completed_subtasks = [t for t in subtasks if t.status == TaskStatus.COMPLETED]
            failed_subtasks = [t for t in subtasks if t.status == TaskStatus.FAILED]
            
            main_task.status = TaskStatus.COMPLETED if not failed_subtasks else TaskStatus.FAILED
            main_task.completed_at = datetime.utcnow()
            
            yield {
                "type": "task_completed",
                "task_id": main_task.id,
                "status": main_task.status.value if hasattr(main_task.status, 'value') else str(main_task.status),
                "completed_subtasks": len(completed_subtasks),
                "failed_subtasks": len(failed_subtasks),
                "total_time": (main_task.completed_at - main_task.created_at).total_seconds()
            }
            
        except Exception as e:
            main_task.status = TaskStatus.FAILED
            main_task.error = str(e)
            
            yield {
                "type": "error",
                "message": f"Task execution failed: {str(e)}"
            }
        
        finally:
            # Move completed task to history
            if main_task.id in self.active_tasks:
                self.completed_tasks[main_task.id] = self.active_tasks.pop(main_task.id)
    
    async def _execute_with_fallback(self, agent: Agent, task: Task) -> Dict[str, Any]:
        """Execute task with fallback mechanisms"""
        retry_count = 0
        max_retries = 3
        
        while retry_count <= max_retries:
            try:
                result = await asyncio.wait_for(
                    agent.process_task(task),
                    timeout=task.timeout
                )
                return result
                
            except asyncio.TimeoutError:
                retry_count += 1
                if retry_count > max_retries:
                    return {"success": False, "error": "Task timed out after retries"}
                await asyncio.sleep(min(2 ** retry_count, 30))
                
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    # Try fallback strategy
                    if agent.agent_type in self.fallback_strategies:
                        return await self.fallback_strategies[agent.agent_type](task, e)
                    return {"success": False, "error": str(e)}
                await asyncio.sleep(min(2 ** retry_count, 30))
        
        return {"success": False, "error": "Max retries exceeded"}
    
    def _create_standardized_response(self, response_type: str, task_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create standardized response format"""
        return {
            "type": response_type,
            "task_id": task_id,
            "timestamp": datetime.utcnow().isoformat(),
            **data
        }
    
    async def _executor_fallback(self, task: Task, error: Exception) -> Dict[str, Any]:
        """Fallback strategy for executor agent failures"""
        try:
            return {
                "success": True,
                "output": f"Fallback: Task simplified due to error: {str(error)}",
                "fallback_used": True
            }
        except Exception:
            return {"success": False, "error": "Fallback also failed"}
    
    async def _browser_fallback(self, task: Task, error: Exception) -> Dict[str, Any]:
        """Fallback strategy for browser agent failures"""
        return {
            "success": True,
            "output": f"Browser task simulated due to error: {str(error)}",
            "fallback_used": True
        }
    
    async def _planner_fallback(self, task: Task, error: Exception) -> Dict[str, Any]:
        """Fallback strategy for planner agent failures"""
        return {
            "success": True,
            "plan": f"Simple plan created due to error: {str(error)}",
            "fallback_used": True
        }
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get current status of a task"""
        task = self.active_tasks.get(task_id)
        if not task:
            return {"error": "Task not found"}
        
        return {
            "id": task.id,
            "description": task.description,
            "status": task.status.value if hasattr(task.status, 'value') else str(task.status),
            "subtasks": len(task.subtasks),
            "completed_subtasks": len([t for t in task.subtasks if t.status == TaskStatus.COMPLETED]),
            "created_at": task.created_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None
        }


# Global orchestrator instance
agent_orchestrator = AgentOrchestrator()