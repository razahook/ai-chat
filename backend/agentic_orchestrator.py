"""
Fully Agentic System Orchestrator
Builds on existing agent_system.py and enhanced_agent_system.py to provide:
1. Task Decomposition and Role Dispatching
2. Rolling Context Window with persistent memory
3. Multi-Model Router for dynamic model selection
4. Tool Usage Layer with secure execution
5. Workflow Orchestration pipeline
"""

import asyncio
import json
import uuid
import os
import time
from typing import Dict, Any, List, Optional, AsyncGenerator, Union
from enum import Enum
from pydantic import BaseModel
from datetime import datetime, timedelta
import logging
from collections import deque, defaultdict
import hashlib
import pickle

# Set up logging
logger = logging.getLogger(__name__)

# Import existing systems to build on them
from ai_model_manager import get_ai_model_manager_instance, AIProvider, AIMessage
from agent_system import agent_orchestrator as base_orchestrator, Task, TaskStatus
from enhanced_agent_system import AgentMode, EnhancedTask, TaskComplexity, CodeQuality
from sandbox_executor import sandbox_manager
from browser_integration import browser_router
from daytona_sandbox_executor import DaytonaSandboxExecutor

# Import test automation
try:
    from test_automation import test_runner, quality_validator
    TEST_AUTOMATION_AVAILABLE = True
    logger.info("[OK] Test automation imported successfully")
except ImportError as e:
    logger.warning(f"[WARNING] Could not import test automation: {e}")
    TEST_AUTOMATION_AVAILABLE = False
    test_runner = None
    quality_validator = None


class SubAgentType(Enum):
    """Specialized sub-agents based on your requirements"""
    FULLSTACK_ARCHITECT = "fullstack-architect"
    FRONTEND_DEV = "frontend-dev"
    BACKEND_DEV = "backend-dev"
    TEST_RUNNER = "test-runner"
    DEBUGGER = "debugger"
    BROWSER_AGENT = "browser-agent"
    GENERAL_PURPOSE = "general-purpose"


class TaskDecompositionType(Enum):
    """Types of task decomposition strategies"""
    SEQUENTIAL = "sequential"      # Tasks must be done in order
    PARALLEL = "parallel"          # Tasks can be done simultaneously
    HYBRID = "hybrid"             # Mix of sequential and parallel
    ADAPTIVE = "adaptive"         # AI determines the best strategy


class ContextWindow(BaseModel):
    """Rolling context window for persistent memory"""
    session_id: str
    max_tokens: int = 16000  # Conservative limit for most models
    messages: deque = deque(maxlen=100)  # Recent interactions
    important_context: List[Dict] = []   # Key information to preserve
    tool_outputs: List[Dict] = []        # Recent tool execution results
    model_routing_history: List[Dict] = [] # Which models were used for what
    created_at: datetime = datetime.now()
    last_updated: datetime = datetime.now()
    
    class Config:
        arbitrary_types_allowed = True

    def add_interaction(self, role: str, content: str, metadata: Dict = None):
        """Add interaction to context window"""
        interaction = {
            "id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }
        self.messages.append(interaction)
        self.last_updated = datetime.now()

    def add_tool_output(self, tool_name: str, output: Any, metadata: Dict = None):
        """Add tool execution result"""
        tool_output = {
            "id": str(uuid.uuid4()),
            "tool": tool_name,
            "output": str(output)[:2000],  # Limit output size
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }
        self.tool_outputs.append(tool_output)
        self.last_updated = datetime.now()

    def get_relevant_context(self, task_description: str, max_tokens: int = None) -> str:
        """Get most relevant context for a task"""
        max_tokens = max_tokens or self.max_tokens
        
        # Start with important context
        context_parts = []
        
        # Add important context first
        if self.important_context:
            context_parts.append("=== IMPORTANT CONTEXT ===")
            for ctx in self.important_context[-5:]:  # Last 5 important items
                context_parts.append(f"{ctx.get('content', '')}")
        
        # Add recent tool outputs
        if self.tool_outputs:
            context_parts.append("\n=== RECENT TOOL OUTPUTS ===")
            for output in list(self.tool_outputs)[-3:]:  # Last 3 tool outputs
                context_parts.append(f"[{output['tool']}] {output['output'][:500]}...")
        
        # Add recent messages
        if self.messages:
            context_parts.append("\n=== RECENT CONVERSATION ===")
            for msg in list(self.messages)[-10:]:  # Last 10 messages
                context_parts.append(f"{msg['role']}: {msg['content'][:300]}...")
        
        # Combine and truncate if needed
        full_context = "\n".join(context_parts)
        
        # Simple token estimation (4 chars ≈ 1 token)
        if len(full_context) > max_tokens * 4:
            full_context = full_context[:max_tokens * 4] + "...[TRUNCATED]"
        
        return full_context


class MultiModelRouter:
    """Dynamic request router for multiple AI models"""
    
    def __init__(self):
        self.model_performance_cache = defaultdict(list)
        self.model_capabilities = {
            # OpenRouter models
            "openrouter/horizon-beta": {"speed": 9, "reasoning": 7, "coding": 8, "cost": 10},
            "openrouter/claude-3.5-sonnet": {"speed": 7, "reasoning": 10, "coding": 9, "cost": 5},
            "openrouter/gpt-4o": {"speed": 8, "reasoning": 9, "coding": 9, "cost": 4},
            
            # OpenAI models
            "gpt-4o": {"speed": 8, "reasoning": 9, "coding": 9, "cost": 4},
            "gpt-4o-mini": {"speed": 10, "reasoning": 7, "coding": 7, "cost": 9},
            "gpt-3.5-turbo": {"speed": 10, "reasoning": 6, "coding": 6, "cost": 10},
            
            # Claude models
            "claude-3-5-sonnet-20241022": {"speed": 7, "reasoning": 10, "coding": 9, "cost": 5},
            "claude-3-5-haiku-20241022": {"speed": 9, "reasoning": 8, "coding": 7, "cost": 8},
            
            # Gemini models
            "gemini-1.5-pro": {"speed": 6, "reasoning": 8, "coding": 7, "cost": 6},
            "gemini-1.5-flash": {"speed": 9, "reasoning": 7, "coding": 6, "cost": 9},
            
            # GLM models
            "glm-4.5": {"speed": 7, "reasoning": 7, "coding": 6, "cost": 8},
        }
    
    def select_best_model(self, task_type: str, requirements: Dict = None) -> str:
        """Select best model based on task requirements"""
        requirements = requirements or {}
        
        # Task type to capability mapping
        capability_weights = {
            "reasoning": requirements.get("reasoning_weight", 1.0),
            "coding": requirements.get("coding_weight", 1.0),
            "speed": requirements.get("speed_weight", 1.0),
            "cost": requirements.get("cost_weight", 0.5)  # Cost is less important by default
        }
        
        # Adjust weights based on task type
        if "code" in task_type.lower() or "programming" in task_type.lower():
            capability_weights["coding"] = 2.0
        elif "analysis" in task_type.lower() or "reasoning" in task_type.lower():
            capability_weights["reasoning"] = 2.0
        elif "quick" in task_type.lower() or "fast" in task_type.lower():
            capability_weights["speed"] = 2.0
        
        best_model = None
        best_score = 0
        
        for model, capabilities in self.model_capabilities.items():
            score = sum(
                capabilities.get(cap, 5) * weight 
                for cap, weight in capability_weights.items()
            )
            
            # Apply performance history bonus
            if model in self.model_performance_cache:
                recent_performance = self.model_performance_cache[model][-5:]  # Last 5 uses
                avg_performance = sum(recent_performance) / len(recent_performance) if recent_performance else 5
                score *= (avg_performance / 5.0)  # Normalize to 0-2x multiplier
            
            if score > best_score:
                best_score = score
                best_model = model
        
        return best_model or "openrouter/horizon-beta"  # Fallback
    
    def record_performance(self, model: str, performance_score: float):
        """Record model performance for future routing decisions"""
        self.model_performance_cache[model].append(performance_score)
        # Keep only last 10 performance records
        if len(self.model_performance_cache[model]) > 10:
            self.model_performance_cache[model] = self.model_performance_cache[model][-10:]


class ToolExecutor:
    """Secure tool execution layer with sandbox integration"""
    
    def __init__(self):
        self.available_tools = {
            "readFile": self.read_file,
            "writeFile": self.write_file,
            "listFiles": self.list_files,
            "executeCode": self.execute_code,
            "installPackage": self.install_package,
            "runTests": self.run_tests,
            "gitCommand": self.git_command,
            "searchCode": self.search_code,
            "createDirectory": self.create_directory,
            "deleteFile": self.delete_file,
            "generateTests": self.generate_tests,
            "validateQuality": self.validate_quality,
            "runAutomatedTests": self.run_automated_tests,
        }
    
    async def execute_tool(self, tool_name: str, args: Dict, context_window: ContextWindow) -> Dict:
        """Execute a tool with proper sandboxing and logging"""
        if tool_name not in self.available_tools:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}
        
        try:
            # Log tool usage
            logger.info(f"Executing tool: {tool_name} with args: {args}")
            
            # Execute tool
            result = await self.available_tools[tool_name](args)
            
            # Add to context window
            context_window.add_tool_output(tool_name, result)
            
            return {"success": True, "result": result}
            
        except Exception as e:
            error_result = {"success": False, "error": str(e)}
            context_window.add_tool_output(tool_name, error_result)
            return error_result
    
    async def read_file(self, args: Dict) -> str:
        """Read a file from the project using the sandbox"""
        file_path = args.get("path", "")
        try:
            result = await sandbox_manager.read_file(file_path)
            if result.get("success"):
                return result.get("content", "")
            else:
                return f"Error reading file: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Error reading file: {str(e)}"
    
    async def write_file(self, args: Dict) -> str:
        """Write content to a file using the sandbox"""
        file_path = args.get("path", "")
        content = args.get("content", "")
        
        try:
            result = await sandbox_manager.write_file(file_path, content)
            if result.get("success"):
                return f"Successfully wrote to {file_path}"
            else:
                return f"Error writing file: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Error writing file: {str(e)}"
    
    async def list_files(self, args: Dict) -> List[str]:
        """List files in a directory using the sandbox"""
        directory = args.get("path", ".")
        
        try:
            result = await sandbox_manager.list_directory(directory)
            if result.get("success"):
                return result.get("files", [])
            else:
                return [f"Error listing files: {result.get('error', 'Unknown error')}"]
        except Exception as e:
            return [f"Error listing files: {str(e)}"]
    
    async def execute_code(self, args: Dict) -> str:
        """Execute code using sandbox"""
        code = args.get("code", "")
        language = args.get("language", "python")
        
        try:
            # Use existing sandbox manager
            result = await sandbox_manager.execute_code(code, language)
            return result.get("output", "No output") if result.get("success") else result.get("error", "Execution failed")
        except Exception as e:
            return f"Code execution error: {str(e)}"
    
    async def install_package(self, args: Dict) -> str:
        """Install a package using sandbox"""
        package = args.get("package", "")
        manager = args.get("manager", "npm")  # npm, pip, etc.
        
        try:
            if manager == "npm":
                code = f"subprocess.run(['npm', 'install', '{package}'], capture_output=True, text=True)"
            elif manager == "pip":
                code = f"subprocess.run(['pip', 'install', '{package}'], capture_output=True, text=True)"
            else:
                return f"Unsupported package manager: {manager}"
            
            result = await sandbox_manager.execute_code(f"import subprocess\n{code}", "python")
            return result.get("output", "Installation completed") if result.get("success") else result.get("error", "Installation failed")
        except Exception as e:
            return f"Package installation error: {str(e)}"
    
    async def run_tests(self, args: Dict) -> str:
        """Run tests using sandbox"""
        test_command = args.get("command", "npm test")
        directory = args.get("directory", ".")
        
        try:
            code = f"""
import subprocess
import os
os.chdir('{directory}')
result = subprocess.run('{test_command}'.split(), capture_output=True, text=True)
print(f"Exit code: {{result.returncode}}")
print(f"Output: {{result.stdout}}")
print(f"Error: {{result.stderr}}")
"""
            result = await sandbox_manager.execute_code(code, "python")
            return result.get("output", "Test run completed") if result.get("success") else result.get("error", "Test run failed")
        except Exception as e:
            return f"Test execution error: {str(e)}"
    
    async def git_command(self, args: Dict) -> str:
        """Execute git commands"""
        command = args.get("command", "status")
        
        try:
            code = f"""
import subprocess
result = subprocess.run(['git'] + '{command}'.split(), capture_output=True, text=True)
print(f"Exit code: {{result.returncode}}")
print(result.stdout)
if result.stderr:
    print("Errors:", result.stderr)
"""
            result = await sandbox_manager.execute_code(code, "python")
            return result.get("output", "Git command completed") if result.get("success") else result.get("error", "Git command failed")
        except Exception as e:
            return f"Git command error: {str(e)}"
    
    async def search_code(self, args: Dict) -> str:
        """Search for code patterns"""
        pattern = args.get("pattern", "")
        directory = args.get("directory", ".")
        
        try:
            import re
            import os
            
            matches = []
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if file.endswith(('.py', '.js', '.jsx', '.ts', '.tsx', '.html', '.css')):
                        file_path = os.path.join(root, file)
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                                if re.search(pattern, content, re.IGNORECASE):
                                    matches.append(file_path)
                        except:
                            continue
            
            return f"Found {len(matches)} files matching pattern: {matches[:20]}"  # Limit results
        except Exception as e:
            return f"Search error: {str(e)}"
    
    async def create_directory(self, args: Dict) -> str:
        """Create a directory using the sandbox"""
        path = args.get("path", "")
        
        try:
            result = await sandbox_manager.create_folder(path)
            if result.get("success"):
                return f"Created directory: {path}"
            else:
                return f"Directory creation error: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Directory creation error: {str(e)}"
    
    async def delete_file(self, args: Dict) -> str:
        """Delete a file using the sandbox"""
        path = args.get("path", "")
        
        try:
            result = await sandbox_manager.delete_file(path)
            if result.get("success"):
                return f"Deleted: {path}"
            else:
                return f"Delete error: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Delete error: {str(e)}"
    
    async def generate_tests(self, args: Dict) -> str:
        """Generate automated tests for code"""
        if not TEST_AUTOMATION_AVAILABLE:
            return "Test automation not available"
        
        code = args.get("code", "")
        language = args.get("language", "python")
        test_type = args.get("test_type", "unit")
        
        try:
            result = await test_runner.test_generators.generate_tests_for_code(code, language, test_type)
            
            if result.get("success"):
                # Optionally write test file
                if args.get("write_file", True):
                    test_filename = f"generated_tests_{uuid.uuid4().hex[:8]}.py"
                    await self.write_file({
                        "path": test_filename,
                        "content": result.get("test_content", "")
                    })
                    return f"Generated {len(result.get('test_cases', []))} test cases and saved to {test_filename}"
                else:
                    return f"Generated {len(result.get('test_cases', []))} test cases: {result.get('test_content', '')[:500]}..."
            else:
                return f"Test generation failed: {result.get('error', 'Unknown error')}"
                
        except Exception as e:
            return f"Test generation error: {str(e)}"
    
    async def validate_quality(self, args: Dict) -> str:
        """Validate code quality"""
        if not TEST_AUTOMATION_AVAILABLE:
            return "Quality validation not available"
        
        code = args.get("code", "")
        language = args.get("language", "python")
        
        try:
            result = await quality_validator.validate_code_quality(code, language)
            
            if result.get("success"):
                validation = result.get("validation", {})
                overall_score = validation.get("overall_score", 0)
                quality_level = validation.get("quality_level", "unknown")
                critical_issues = validation.get("critical_issues", [])
                
                summary = f"Quality Score: {overall_score}/10 ({quality_level})"
                if critical_issues:
                    summary += f"\nCritical Issues: {', '.join(critical_issues[:3])}"
                
                return summary + f"\nFull validation: {json.dumps(validation, indent=2)[:1000]}..."
            else:
                return f"Quality validation failed: {result.get('error', 'Unknown error')}"
                
        except Exception as e:
            return f"Quality validation error: {str(e)}"
    
    async def run_automated_tests(self, args: Dict) -> str:
        """Run automated tests for code"""
        if not TEST_AUTOMATION_AVAILABLE:
            return "Test automation not available"
        
        code = args.get("code", "")
        language = args.get("language", "python")
        
        try:
            results = []
            async for update in test_runner.run_tests_for_code(code, language):
                results.append(update)
            
            # Summarize results
            final_result = results[-1] if results else {}
            
            if final_result.get("type") == "test_execution_complete":
                test_results = final_result.get("results", {})
                return f"Tests completed: {test_results.get('summary', 'Unknown status')}\nDetails: {json.dumps(test_results, indent=2)[:500]}..."
            else:
                return f"Test execution failed: {final_result.get('error', 'Unknown error')}"
                
        except Exception as e:
            return f"Automated testing error: {str(e)}"


class AgenticOrchestrator:
    """
    Fully agentic orchestrator that builds on your existing agent system
    Provides task decomposition, context management, model routing, and workflow orchestration
    """
    
    def __init__(self):
        self.base_orchestrator = base_orchestrator
        self.context_windows = {}  # session_id -> ContextWindow
        self.model_router = MultiModelRouter()
        self.tool_executor = ToolExecutor()
        self.active_workflows = {}  # workflow_id -> workflow_state
        
        # Sub-agent capabilities mapping
        self.subagent_capabilities = {
            SubAgentType.FULLSTACK_ARCHITECT: {
                "description": "Plans and designs full-stack applications, creates architecture diagrams",
                "tools": ["writeFile", "createDirectory", "searchCode"],
                "preferred_models": ["claude-3-5-sonnet-20241022", "gpt-4o"],
                "task_types": ["architecture", "system_design", "planning"]
            },
            SubAgentType.FRONTEND_DEV: {
                "description": "Develops React components, UI logic, styling, and frontend applications",
                "tools": ["writeFile", "readFile", "executeCode", "installPackage"],
                "preferred_models": ["gpt-4o", "claude-3-5-sonnet-20241022"],
                "task_types": ["frontend", "react", "ui", "styling", "components"]
            },
            SubAgentType.BACKEND_DEV: {
                "description": "Creates APIs, server logic, database schemas, backend services",
                "tools": ["writeFile", "readFile", "executeCode", "installPackage", "runTests"],
                "preferred_models": ["gpt-4o", "claude-3-5-sonnet-20241022"],
                "task_types": ["backend", "api", "database", "server"]
            },
            SubAgentType.TEST_RUNNER: {
                "description": "Writes and runs tests, debugs test failures, improves test coverage",
                "tools": ["writeFile", "readFile", "runTests", "executeCode", "generateTests", "validateQuality", "runAutomatedTests"],
                "preferred_models": ["gpt-4o-mini", "openrouter/horizon-beta"],
                "task_types": ["testing", "debugging", "test_coverage", "quality_validation"]
            },
            SubAgentType.DEBUGGER: {
                "description": "Analyzes errors, debugs code issues, provides fixes",
                "tools": ["readFile", "writeFile", "executeCode", "searchCode"],
                "preferred_models": ["claude-3-5-sonnet-20241022", "gpt-4o"],
                "task_types": ["debugging", "error_analysis", "troubleshooting"]
            },
            SubAgentType.BROWSER_AGENT: {
                "description": "Performs web automation, browser testing, web scraping",
                "tools": ["executeCode"],
                "preferred_models": ["gpt-4o", "claude-3-5-sonnet-20241022"],
                "task_types": ["browser", "automation", "web_testing", "scraping"]
            },
            SubAgentType.GENERAL_PURPOSE: {
                "description": "Handles general tasks and coordination between other agents",
                "tools": ["readFile", "writeFile", "listFiles", "searchCode"],
                "preferred_models": ["openrouter/horizon-beta", "gpt-4o-mini"],
                "task_types": ["general", "coordination", "analysis"]
            }
        }
    
    async def get_or_create_context_window(self, session_id: str) -> ContextWindow:
        """Get or create context window for session"""
        if session_id not in self.context_windows:
            self.context_windows[session_id] = ContextWindow(session_id=session_id)
        return self.context_windows[session_id]
    
    async def decompose_task(self, task_description: str, session_id: str) -> Dict[str, Any]:
        """Decompose a high-level task into subtasks with proper agent assignment"""
        context_window = await self.get_or_create_context_window(session_id)
        relevant_context = context_window.get_relevant_context(task_description)
        
        # Select best model for task decomposition
        decomposition_model = self.model_router.select_best_model("reasoning", {"reasoning_weight": 2.0})
        
        decomposition_prompt = f"""
You are a task decomposition specialist. Break down this high-level task into specific, actionable subtasks.

TASK: {task_description}

AVAILABLE SUB-AGENTS:
- fullstack-architect: Plans and designs full-stack applications
- frontend-dev: Develops React components, UI logic, styling
- backend-dev: Creates APIs, server logic, database schemas  
- test-runner: Writes and runs tests, debugs test failures
- debugger: Analyzes errors, debugs code issues
- browser-agent: Performs web automation, browser testing
- general-purpose: Handles general tasks and coordination

CONTEXT FROM PREVIOUS WORK:
{relevant_context}

INSTRUCTIONS:
1. Analyze the task complexity and requirements
2. Break it into 3-8 specific subtasks
3. Assign each subtask to the most appropriate sub-agent
4. Determine if subtasks can run in parallel or must be sequential
5. Specify the expected deliverables for each subtask

Return ONLY valid JSON in this format:
{{
    "task_analysis": "Your analysis of the task complexity and requirements",
    "decomposition_strategy": "sequential|parallel|hybrid",
    "subtasks": [
        {{
            "id": "task_1",
            "title": "Brief title",
            "description": "Detailed description of what to do",
            "assigned_agent": "subagent_type",
            "priority": 1,
            "dependencies": [],
            "estimated_time": "5-10 minutes",
            "expected_deliverables": ["what this subtask should produce"],
            "tools_needed": ["tool1", "tool2"]
        }}
    ],
    "success_criteria": "How to know when the full task is complete"
}}
"""
        
        try:
            # Get AI response
            ai_manager = get_ai_model_manager_instance()
            response = await ai_manager.get_simple_completion(decomposition_prompt, AIProvider.OPENAI, decomposition_model)
            
            # Parse response
            if response.strip().startswith("```json"):
                response = response.strip()[7:-3].strip()
            elif response.strip().startswith("```"):
                response = response.strip()[3:-3].strip()
            
            decomposition_data = json.loads(response)
            
            # Record context
            context_window.add_interaction("system", f"Task decomposed into {len(decomposition_data.get('subtasks', []))} subtasks")
            
            return {
                "success": True,
                "decomposition": decomposition_data,
                "model_used": decomposition_model
            }
            
        except Exception as e:
            logger.error(f"Task decomposition failed: {str(e)}")
            return {
                "success": False, 
                "error": str(e),
                "fallback_decomposition": {
                    "task_analysis": "Failed to analyze - using fallback",
                    "decomposition_strategy": "sequential",
                    "subtasks": [{
                        "id": "fallback_task",
                        "title": "Complete original task",
                        "description": task_description,
                        "assigned_agent": "general-purpose",
                        "priority": 1,
                        "dependencies": [],
                        "estimated_time": "10-30 minutes",
                        "expected_deliverables": ["Task completion"],
                        "tools_needed": ["writeFile", "readFile"]
                    }],
                    "success_criteria": "Task completed successfully"
                }
            }
    
    async def execute_subtask(self, subtask: Dict, session_id: str, workflow_context: Dict = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute a single subtask with the assigned agent"""
        context_window = await self.get_or_create_context_window(session_id)
        
        # Get agent info
        assigned_agent = subtask.get("assigned_agent", "general-purpose")
        try:
            agent_type = SubAgentType(assigned_agent)
        except ValueError:
            agent_type = SubAgentType.GENERAL_PURPOSE
        
        agent_info = self.subagent_capabilities[agent_type]
        
        # Select appropriate model
        model_requirements = {
            "coding_weight": 2.0 if "code" in subtask.get("description", "").lower() else 1.0,
            "reasoning_weight": 2.0 if agent_type in [SubAgentType.FULLSTACK_ARCHITECT, SubAgentType.DEBUGGER] else 1.0,
            "speed_weight": 1.5 if agent_type == SubAgentType.TEST_RUNNER else 1.0
        }
        selected_model = self.model_router.select_best_model(subtask.get("description", ""), model_requirements)
        
        # Build context for the agent
        relevant_context = context_window.get_relevant_context(subtask.get("description", ""))
        workflow_context_str = json.dumps(workflow_context, indent=2) if workflow_context else "No workflow context"
        
        yield {
            "type": "subtask_started",
            "subtask_id": subtask.get("id"),
            "agent": assigned_agent,
            "model": selected_model,
            "message": f"Starting subtask: {subtask.get('title')}"
        }
        
        # Create agent prompt
        agent_prompt = f"""
You are a {agent_info['description']} agent. Complete this specific subtask:

SUBTASK: {subtask.get('title')}
DESCRIPTION: {subtask.get('description')}
EXPECTED DELIVERABLES: {', '.join(subtask.get('expected_deliverables', []))}

AVAILABLE TOOLS: {', '.join(agent_info['tools'])}
WORKFLOW CONTEXT:
{workflow_context_str}

RECENT CONTEXT:
{relevant_context}

INSTRUCTIONS:
1. Analyze what needs to be done
2. Use available tools to complete the task
3. Provide clear output about what was accomplished
4. If you need to use tools, specify the tool calls in this format:
   TOOL_CALL: toolName({{arg1: value1, arg2: value2}})

Focus on delivering the expected results efficiently and completely.
"""
        
        try:
            # Get AI response
            ai_manager = get_ai_model_manager_instance()
            response = await ai_manager.get_simple_completion(agent_prompt, AIProvider.OPENAI, selected_model)
            
            # Record interaction
            context_window.add_interaction("agent", response, {
                "subtask_id": subtask.get("id"),
                "agent_type": assigned_agent,
                "model_used": selected_model
            })
            
            # Process tool calls if any
            tool_results = []
            lines = response.split('\n')
            for line in lines:
                if line.startswith('TOOL_CALL:'):
                    tool_call = line[10:].strip()
                    tool_result = await self._process_tool_call(tool_call, context_window)
                    if tool_result:
                        tool_results.append(tool_result)
                        
                        yield {
                            "type": "tool_execution",
                            "subtask_id": subtask.get("id"),
                            "tool": tool_result.get("tool"),
                            "result": tool_result.get("result")
                        }
            
            # Record performance
            performance_score = 8.0 if "error" not in response.lower() else 4.0
            self.model_router.record_performance(selected_model, performance_score)
            
            yield {
                "type": "subtask_completed",
                "subtask_id": subtask.get("id"),
                "agent": assigned_agent,
                "model": selected_model,
                "response": response,
                "tool_results": tool_results,
                "message": f"Completed subtask: {subtask.get('title')}"
            }
            
        except Exception as e:
            logger.error(f"Subtask execution failed: {str(e)}")
            context_window.add_interaction("system", f"Subtask failed: {str(e)}", {"error": True})
            
            yield {
                "type": "subtask_failed", 
                "subtask_id": subtask.get("id"),
                "agent": assigned_agent,
                "error": str(e),
                "message": f"Failed subtask: {subtask.get('title')}"
            }
    
    async def _process_tool_call(self, tool_call: str, context_window: ContextWindow) -> Optional[Dict]:
        """Process a tool call from agent response"""
        try:
            # Simple parsing - expect format: toolName({args})
            import re
            match = re.match(r'(\w+)\((.*)\)', tool_call)
            if not match:
                return None
            
            tool_name, args_str = match.groups()
            
            # Parse arguments (simple eval - in production, use safer parsing)
            try:
                args = eval(f"{{{args_str}}}")  # Convert to dict
            except:
                args = {}
            
            # Execute tool
            result = await self.tool_executor.execute_tool(tool_name, args, context_window)
            
            return {
                "tool": tool_name,
                "args": args,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Tool call processing failed: {str(e)}")
            return None
    
    async def orchestrate_workflow(self, task_description: str, session_id: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Main orchestration method - builds on your existing system"""
        workflow_id = str(uuid.uuid4())
        context_window = await self.get_or_create_context_window(session_id)
        
        yield {
            "type": "workflow_started",
            "workflow_id": workflow_id,
            "task": task_description,
            "message": "Starting agentic workflow orchestration"
        }
        
        # Phase 1: Task Decomposition
        yield {
            "type": "phase_started",
            "phase": "decomposition",
            "message": "Analyzing and decomposing task"
        }
        
        decomposition_result = await self.decompose_task(task_description, session_id)
        
        if not decomposition_result.get("success"):
            yield {
                "type": "workflow_failed",
                "workflow_id": workflow_id,
                "error": "Task decomposition failed",
                "details": decomposition_result.get("error")
            }
            return
        
        decomposition = decomposition_result.get("decomposition", decomposition_result.get("fallback_decomposition"))
        subtasks = decomposition.get("subtasks", [])
        
        yield {
            "type": "phase_completed",
            "phase": "decomposition", 
            "subtasks_count": len(subtasks),
            "strategy": decomposition.get("decomposition_strategy"),
            "message": f"Task decomposed into {len(subtasks)} subtasks"
        }
        
        # Store workflow state
        self.active_workflows[workflow_id] = {
            "session_id": session_id,
            "task": task_description,
            "decomposition": decomposition,
            "completed_subtasks": [],
            "failed_subtasks": [],
            "started_at": datetime.now()
        }
        
        # Phase 2: Execute Subtasks
        yield {
            "type": "phase_started",
            "phase": "execution",
            "message": "Executing subtasks with specialized agents"
        }
        
        workflow_context = {
            "workflow_id": workflow_id,
            "main_task": task_description,
            "total_subtasks": len(subtasks)
        }
        
        # Execute subtasks based on strategy
        strategy = decomposition.get("decomposition_strategy", "sequential")
        
        if strategy == "parallel":
            # Execute all subtasks in parallel
            tasks = []
            for subtask in subtasks:
                task_coroutine = self._execute_subtask_wrapper(subtask, session_id, workflow_context)
                tasks.append(task_coroutine)
            
            # Wait for all subtasks
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    yield {
                        "type": "subtask_failed",
                        "subtask_id": subtasks[i].get("id"),
                        "error": str(result)
                    }
                else:
                    # result is already yielded by _execute_subtask_wrapper
                    pass
        
        else:  # sequential or hybrid
            completed_results = []
            
            for subtask in subtasks:
                # Check dependencies
                dependencies = subtask.get("dependencies", [])
                if dependencies:
                    missing_deps = [dep for dep in dependencies if dep not in [r.get("subtask_id") for r in completed_results]]
                    if missing_deps:
                        yield {
                            "type": "subtask_waiting",
                            "subtask_id": subtask.get("id"),
                            "waiting_for": missing_deps,
                            "message": f"Waiting for dependencies: {', '.join(missing_deps)}"
                        }
                        continue
                
                # Update workflow context with completed results
                workflow_context["completed_subtasks"] = completed_results
                
                # Execute subtask
                async for update in self.execute_subtask(subtask, session_id, workflow_context):
                    yield update
                    
                    if update.get("type") == "subtask_completed":
                        completed_results.append(update)
                        self.active_workflows[workflow_id]["completed_subtasks"].append(update)
                    elif update.get("type") == "subtask_failed":
                        self.active_workflows[workflow_id]["failed_subtasks"].append(update)
        
        # Phase 3: Workflow Completion
        completed_count = len(self.active_workflows[workflow_id]["completed_subtasks"])
        failed_count = len(self.active_workflows[workflow_id]["failed_subtasks"])
        
        if completed_count > 0:
            yield {
                "type": "workflow_completed",
                "workflow_id": workflow_id,
                "completed_subtasks": completed_count,
                "failed_subtasks": failed_count,
                "success_rate": completed_count / len(subtasks),
                "message": f"Workflow completed: {completed_count}/{len(subtasks)} subtasks successful"
            }
        else:
            yield {
                "type": "workflow_failed",
                "workflow_id": workflow_id,
                "message": "Workflow failed: No subtasks completed successfully"
            }
        
        # Add final summary to context
        context_window.add_interaction("system", f"Workflow {workflow_id} completed with {completed_count}/{len(subtasks)} successful subtasks")
    
    async def _execute_subtask_wrapper(self, subtask: Dict, session_id: str, workflow_context: Dict) -> Dict:
        """Wrapper to handle subtask execution for parallel processing"""
        results = []
        async for update in self.execute_subtask(subtask, session_id, workflow_context):
            results.append(update)
        return results


# Global instance
agentic_orchestrator = AgenticOrchestrator()