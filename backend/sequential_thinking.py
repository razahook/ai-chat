"""
Sequential Thinking System
Provides step-by-step reasoning and task breakdown for complex multi-step tasks
"""

import asyncio
import json
import uuid
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class TaskComplexity(Enum):
    """Task complexity levels"""
    SIMPLE = "simple"          # Single step task
    MODERATE = "moderate"      # 2-5 steps
    COMPLEX = "complex"        # 6-15 steps  
    ADVANCED = "advanced"      # 15+ steps

class StepStatus(Enum):
    """Individual step status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class TaskStep:
    """Individual task step"""
    id: str
    title: str
    description: str
    dependencies: List[str] = None  # IDs of steps that must complete first
    estimated_time: int = 60  # seconds
    status: StepStatus = StepStatus.PENDING
    agent_type: Optional[str] = None  # Which agent should handle this
    tools_needed: List[str] = None
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.tools_needed is None:
            self.tools_needed = []

@dataclass 
class TaskPlan:
    """Complete task execution plan"""
    id: str
    original_request: str
    title: str
    description: str
    complexity: TaskComplexity
    total_steps: int
    estimated_duration: int  # total seconds
    steps: List[TaskStep]
    created_at: datetime
    status: str = "planning"
    current_step: Optional[str] = None
    
class SequentialThinkingEngine:
    """
    Core engine for sequential task breakdown and execution planning
    """
    
    def __init__(self):
        self.active_tasks: Dict[str, TaskPlan] = {}
        
    async def analyze_and_plan_task(self, user_request: str) -> TaskPlan:
        """
        Analyze user request and create detailed execution plan
        """
        logger.info(f"🧠 Analyzing task: {user_request}")
        
        # Determine task type and complexity
        task_type = self._classify_task_type(user_request)
        complexity = self._assess_complexity(user_request, task_type)
        
        # Generate task plan based on type
        if task_type == "website_creation":
            plan = await self._plan_website_creation(user_request, complexity)
        elif task_type == "file_operations":
            plan = await self._plan_file_operations(user_request, complexity)
        elif task_type == "data_processing":
            plan = await self._plan_data_processing(user_request, complexity)
        elif task_type == "api_integration":
            plan = await self._plan_api_integration(user_request, complexity)
        else:
            plan = await self._plan_generic_task(user_request, complexity)
            
        self.active_tasks[plan.id] = plan
        logger.info(f"📋 Created plan with {plan.total_steps} steps")
        
        return plan
    
    def _classify_task_type(self, request: str) -> str:
        """Classify the type of task based on keywords"""
        request_lower = request.lower()
        
        # Website/web development
        if any(word in request_lower for word in [
            "website", "site", "web app", "landing page", "portfolio", 
            "blog", "dashboard", "frontend", "ui", "html", "css", "react"
        ]):
            return "website_creation"
            
        # File operations
        if any(word in request_lower for word in [
            "file", "create", "write", "read", "copy", "move", "delete",
            "folder", "directory", "upload", "download"
        ]):
            return "file_operations"
            
        # Data processing
        if any(word in request_lower for word in [
            "data", "csv", "json", "parse", "analyze", "process", "transform",
            "database", "query", "report"
        ]):
            return "data_processing"
            
        # API integration
        if any(word in request_lower for word in [
            "api", "endpoint", "integration", "webhook", "rest", "graphql",
            "service", "microservice"
        ]):
            return "api_integration"
            
        return "general"
    
    def _assess_complexity(self, request: str, task_type: str) -> TaskComplexity:
        """Assess task complexity based on request details"""
        request_lower = request.lower()
        word_count = len(request.split())
        
        # Complexity indicators
        complexity_indicators = [
            "multiple", "several", "many", "complete", "full", "comprehensive",
            "advanced", "complex", "sophisticated", "professional", "production"
        ]
        
        feature_indicators = [
            "database", "authentication", "user management", "admin panel",
            "responsive", "mobile", "testing", "deployment", "ci/cd"
        ]
        
        indicator_count = sum(1 for indicator in complexity_indicators if indicator in request_lower)
        feature_count = sum(1 for feature in feature_indicators if feature in request_lower)
        
        # Determine complexity
        if word_count <= 5 and indicator_count == 0:
            return TaskComplexity.SIMPLE
        elif word_count <= 15 and indicator_count <= 1 and feature_count <= 1:
            return TaskComplexity.MODERATE  
        elif word_count <= 30 and indicator_count <= 2 and feature_count <= 3:
            return TaskComplexity.COMPLEX
        else:
            return TaskComplexity.ADVANCED
    
    async def _plan_website_creation(self, request: str, complexity: TaskComplexity) -> TaskPlan:
        """Create detailed plan for website creation tasks"""
        task_id = str(uuid.uuid4())
        steps = []
        
        # Always needed steps
        steps.append(TaskStep(
            id="plan_structure",
            title="Plan Website Structure",
            description="Define site architecture, pages, and navigation",
            agent_type="fullstack-architect",
            tools_needed=["file_creation"],
            estimated_time=180
        ))
        
        steps.append(TaskStep(
            id="create_html",
            title="Create HTML Structure", 
            description="Build semantic HTML foundation",
            dependencies=["plan_structure"],
            agent_type="frontend-dev",
            tools_needed=["file_creation", "code_generation"],
            estimated_time=300
        ))
        
        steps.append(TaskStep(
            id="add_styling",
            title="Add CSS Styling",
            description="Implement responsive design and visual styling",
            dependencies=["create_html"],
            agent_type="frontend-dev", 
            tools_needed=["file_creation", "css_generation"],
            estimated_time=400
        ))
        
        # Complexity-based additional steps
        if complexity in [TaskComplexity.COMPLEX, TaskComplexity.ADVANCED]:
            steps.append(TaskStep(
                id="add_javascript",
                title="Add Interactive Features",
                description="Implement JavaScript functionality and interactions",
                dependencies=["add_styling"],
                agent_type="frontend-dev",
                tools_needed=["file_creation", "js_generation"],
                estimated_time=360
            ))
            
        if complexity == TaskComplexity.ADVANCED:
            steps.append(TaskStep(
                id="setup_backend",
                title="Setup Backend Services",
                description="Create API endpoints and database integration", 
                dependencies=["add_javascript"],
                agent_type="backend-dev",
                tools_needed=["api_creation", "database_setup"],
                estimated_time=600
            ))
            
            steps.append(TaskStep(
                id="add_authentication",
                title="Implement User Authentication",
                description="Add login/register functionality",
                dependencies=["setup_backend"],
                agent_type="fullstack-architect", 
                tools_needed=["auth_implementation"],
                estimated_time=480
            ))
        
        # Final steps
        steps.append(TaskStep(
            id="test_website",
            title="Test Website Functionality",
            description="Test all features and fix any issues",
            dependencies=[steps[-1].id],  # Depends on last step
            agent_type="test-runner",
            tools_needed=["testing_framework"],
            estimated_time=240
        ))
        
        total_time = sum(step.estimated_time for step in steps)
        
        return TaskPlan(
            id=task_id,
            original_request=request,
            title="Website Creation Project",
            description=f"Complete website creation with {len(steps)} steps",
            complexity=complexity,
            total_steps=len(steps),
            estimated_duration=total_time,
            steps=steps,
            created_at=datetime.now()
        )
    
    async def _plan_file_operations(self, request: str, complexity: TaskComplexity) -> TaskPlan:
        """Create plan for file operation tasks"""
        task_id = str(uuid.uuid4())
        request_lower = request.lower()
        
        steps = []
        
        if "create" in request_lower and "file" in request_lower:
            steps.append(TaskStep(
                id="create_file",
                title="Create File",
                description=f"Create file as requested: {request}",
                agent_type="general-purpose",
                tools_needed=["file_system"],
                estimated_time=30
            ))
            
        if "hello world" in request_lower:
            steps.append(TaskStep(
                id="add_content",
                title="Add Hello World Content",
                description="Write 'Hello World' content to the file",
                dependencies=["create_file"] if steps else [],
                agent_type="general-purpose", 
                tools_needed=["file_system"],
                estimated_time=15
            ))
        
        total_time = sum(step.estimated_time for step in steps) or 60
        
        return TaskPlan(
            id=task_id,
            original_request=request,
            title="File Operation Task",
            description=f"File operation with {len(steps)} steps",
            complexity=complexity,
            total_steps=len(steps) or 1,
            estimated_duration=total_time,
            steps=steps or [TaskStep(
                id="generic_file_op",
                title="File Operation",
                description=request,
                agent_type="general-purpose",
                tools_needed=["file_system"]
            )],
            created_at=datetime.now()
        )
    
    async def _plan_generic_task(self, request: str, complexity: TaskComplexity) -> TaskPlan:
        """Create plan for generic tasks"""
        task_id = str(uuid.uuid4())
        
        steps = [TaskStep(
            id="analyze_request", 
            title="Analyze Request",
            description="Understand and break down the request",
            agent_type="general-purpose",
            estimated_time=60
        )]
        
        steps.append(TaskStep(
            id="execute_task",
            title="Execute Task", 
            description=request,
            dependencies=["analyze_request"],
            agent_type="general-purpose",
            estimated_time=180
        ))
        
        if complexity in [TaskComplexity.COMPLEX, TaskComplexity.ADVANCED]:
            steps.append(TaskStep(
                id="validate_results",
                title="Validate Results",
                description="Check and verify task completion",
                dependencies=["execute_task"], 
                agent_type="general-purpose",
                estimated_time=90
            ))
        
        total_time = sum(step.estimated_time for step in steps)
        
        return TaskPlan(
            id=task_id,
            original_request=request,
            title="General Task",
            description=f"Generic task with {len(steps)} steps", 
            complexity=complexity,
            total_steps=len(steps),
            estimated_duration=total_time,
            steps=steps,
            created_at=datetime.now()
        )
        
    async def _plan_data_processing(self, request: str, complexity: TaskComplexity) -> TaskPlan:
        """Create plan for data processing tasks"""
        # Implementation for data processing tasks
        return await self._plan_generic_task(request, complexity)
        
    async def _plan_api_integration(self, request: str, complexity: TaskComplexity) -> TaskPlan:  
        """Create plan for API integration tasks"""
        # Implementation for API integration tasks
        return await self._plan_generic_task(request, complexity)
    
    def get_task_plan(self, task_id: str) -> Optional[TaskPlan]:
        """Get task plan by ID"""
        return self.active_tasks.get(task_id)
    
    def get_next_step(self, task_id: str) -> Optional[TaskStep]:
        """Get next step to execute for a task"""
        task = self.active_tasks.get(task_id)
        if not task:
            return None
            
        for step in task.steps:
            if step.status == StepStatus.PENDING:
                # Check if dependencies are completed
                if self._dependencies_completed(task, step):
                    return step
        return None
    
    def _dependencies_completed(self, task: TaskPlan, step: TaskStep) -> bool:
        """Check if all dependencies for a step are completed"""
        if not step.dependencies:
            return True
            
        step_map = {s.id: s for s in task.steps}
        
        for dep_id in step.dependencies:
            dep_step = step_map.get(dep_id)
            if not dep_step or dep_step.status != StepStatus.COMPLETED:
                return False
        return True
    
    def update_step_status(self, task_id: str, step_id: str, status: StepStatus, 
                          output: Optional[Dict[str, Any]] = None, error: Optional[str] = None):
        """Update step status and output"""
        task = self.active_tasks.get(task_id)
        if not task:
            return
            
        for step in task.steps:
            if step.id == step_id:
                step.status = status
                if output:
                    step.output = output
                if error:
                    step.error = error
                    
                if status == StepStatus.IN_PROGRESS:
                    step.started_at = datetime.now()
                elif status in [StepStatus.COMPLETED, StepStatus.FAILED]:
                    step.completed_at = datetime.now()
                break
    
    def get_task_progress(self, task_id: str) -> Dict[str, Any]:
        """Get task progress summary"""
        task = self.active_tasks.get(task_id) 
        if not task:
            return {}
            
        completed = sum(1 for step in task.steps if step.status == StepStatus.COMPLETED)
        in_progress = sum(1 for step in task.steps if step.status == StepStatus.IN_PROGRESS)
        failed = sum(1 for step in task.steps if step.status == StepStatus.FAILED)
        
        return {
            "task_id": task_id,
            "title": task.title,
            "total_steps": task.total_steps,
            "completed_steps": completed,
            "in_progress_steps": in_progress,
            "failed_steps": failed,
            "progress_percentage": (completed / task.total_steps) * 100 if task.total_steps > 0 else 0,
            "estimated_duration": task.estimated_duration,
            "status": task.status
        }

# Global instance
sequential_thinking = SequentialThinkingEngine()