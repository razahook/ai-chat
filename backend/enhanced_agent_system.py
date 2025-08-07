"""
Enhanced Multi-Mode Agent System
Implements Architect, Coder, Debugger, and Browser agent modes with MCP integration
"""

import asyncio
import json
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator
from enum import Enum
from pydantic import BaseModel
from datetime import datetime
import tempfile
import subprocess
import os
import re
import ast
import traceback
import logging
from dataclasses import dataclass

# Set up optimized logging for performance
logging.basicConfig(level=logging.WARNING)  # Reduced verbosity
logger = logging.getLogger(__name__)

from ai_model_manager import get_ai_model_manager_instance, AIProvider, AIMessage
from browser_integration import browser_router
# Serena client will be accessed via app.state.serena_client


class AgentMode(Enum):
    """Enhanced agent modes from KiloCode"""
    ARCHITECT = "architect"
    CODER = "coder"
    DEBUGGER = "debugger"
    BROWSER = "browser"
    GENERAL = "general"


class TaskComplexity(Enum):
    """Task complexity levels"""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    ENTERPRISE = "enterprise"


class CodeQuality(Enum):
    """Code quality levels"""
    DRAFT = "draft"
    REVIEW = "review"
    PRODUCTION = "production"
    ENTERPRISE = "enterprise"


@dataclass
class EnhancedTask(BaseModel):
    """Enhanced task with additional metadata"""
    id: str
    description: str
    mode: AgentMode
    complexity: TaskComplexity = TaskComplexity.MODERATE
    quality_level: CodeQuality = CodeQuality.PRODUCTION
    context: Dict[str, Any] = {}
    requirements: List[str] = []
    constraints: List[str] = []
    expected_deliverables: List[str] = []
    mcp_tools_used: List[str] = []
    
    class Config:
        use_enum_values = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert EnhancedTask to JSON-serializable dictionary"""
        data = self.model_dump()
        # Convert enum values to strings
        if data.get('mode'):
            data['mode'] = data['mode'].value if hasattr(data['mode'], 'value') else str(data['mode'])
        if data.get('complexity'):
            data['complexity'] = data['complexity'].value if hasattr(data['complexity'], 'value') else str(data['complexity'])
        if data.get('quality_level'):
            data['quality_level'] = data['quality_level'].value if hasattr(data['quality_level'], 'value') else str(data['quality_level'])
        return data


class ArchitectAgent:
    """Architect mode agent for system design and architecture planning"""
    
    def __init__(self):
        self.mode = AgentMode.ARCHITECT
        self.name = "System Architect"
        self.preferred_provider = AIProvider.OPENROUTER
    
    async def process_task(self, task: EnhancedTask) -> Dict[str, Any]:
        """Process architecture and design tasks"""
        
        # Use direct AI generation (Serena integration handled at app level)
        # Serena tools are available through the main application state
        return await self._design_architecture_direct(task)
    
    async def _design_architecture_direct(self, task: EnhancedTask) -> Dict[str, Any]:
        """Design architecture using direct AI generation"""
        
        complexity_context = {
            TaskComplexity.SIMPLE: "single service, minimal components",
            TaskComplexity.MODERATE: "microservices, standard patterns",
            TaskComplexity.COMPLEX: "distributed system, multiple services",
            TaskComplexity.ENTERPRISE: "enterprise-scale, high availability"
        }
        
        architecture_prompt = f"""
You are a senior system architect. Design a comprehensive architecture for:

Requirements: {task.description}

Additional Context:
- Complexity Level: {task.complexity.value} ({complexity_context[task.complexity]})
- Quality Level: {task.quality_level.value}
- Specific Requirements: {', '.join(task.requirements) if task.requirements else 'None specified'}
- Constraints: {', '.join(task.constraints) if task.constraints else 'None specified'}

Provide a detailed architecture design including:

1. SYSTEM OVERVIEW
   - High-level architecture description
   - Key architectural principles
   - Technology stack recommendations

2. COMPONENT ARCHITECTURE
   - Core components and their responsibilities
   - Component interaction patterns
   - Data flow between components

3. DATA ARCHITECTURE
   - Database design and data models
   - Data storage strategies
   - Data consistency and integrity

4. API DESIGN
   - API architecture and patterns (REST, GraphQL, etc.)
   - Authentication and authorization
   - Rate limiting and security

5. INFRASTRUCTURE
   - Deployment architecture
   - Scalability considerations
   - High availability and disaster recovery

6. SECURITY ARCHITECTURE
   - Security layers and controls
   - Data protection strategies
   - Compliance considerations

7. MONITORING & OBSERVABILITY
   - Logging and monitoring strategy
   - Performance monitoring
   - Health checks and alerts

8. DEVELOPMENT WORKFLOW
   - Development environment setup
   - CI/CD pipeline design
   - Testing strategies

Format your response as structured JSON with clear sections.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            architecture_response = await ai_manager.get_simple_completion(
                architecture_prompt,
                self.preferred_provider
            )
            
            # Parse and structure the response
            deliverables = await self._generate_architecture_deliverables(task, {"result": architecture_response})
            
            return {
                "success": True,
                "mode": self.mode.value,
                "architecture_design": architecture_response,
                "mcp_enhanced": False,
                "complexity": task.complexity.value,
                "deliverables": deliverables,
                "recommendations": await self._generate_recommendations(task)
            }
            
        except Exception as e:
            return {
                "success": False,
                "mode": self.mode.value,
                "error": f"Architecture design failed: {str(e)}"
            }
    
    async def _generate_architecture_deliverables(self, task: EnhancedTask, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate architecture deliverables"""
        deliverables = []
        
        # System Architecture Document
        deliverables.append({
            "type": "document",
            "name": "System Architecture Document",
            "description": "Comprehensive system architecture documentation",
            "format": "markdown",
            "priority": "high"
        })
        
        # Component Diagrams
        deliverables.append({
            "type": "diagram",
            "name": "Component Architecture Diagram",
            "description": "Visual representation of system components",
            "format": "mermaid",
            "priority": "high"
        })
        
        # API Specifications
        deliverables.append({
            "type": "specification",
            "name": "API Specification",
            "description": "Detailed API design and endpoints",
            "format": "openapi",
            "priority": "medium"
        })
        
        # Database Schema
        if task.complexity in [TaskComplexity.MODERATE, TaskComplexity.COMPLEX, TaskComplexity.ENTERPRISE]:
            deliverables.append({
                "type": "schema",
                "name": "Database Schema",
                "description": "Database design and relationships",
                "format": "sql",
                "priority": "high"
            })
        
        # Infrastructure as Code
        if task.complexity in [TaskComplexity.COMPLEX, TaskComplexity.ENTERPRISE]:
            deliverables.append({
                "type": "infrastructure",
                "name": "Infrastructure as Code",
                "description": "Deployment and infrastructure configuration",
                "format": "terraform",
                "priority": "medium"
            })
        
        return deliverables
    
    async def _generate_recommendations(self, task: EnhancedTask) -> List[str]:
        """Generate architecture recommendations"""
        recommendations = []
        
        if task.complexity == TaskComplexity.ENTERPRISE:
            recommendations.extend([
                "Implement comprehensive monitoring and observability",
                "Design for high availability and disaster recovery",
                "Use container orchestration (Kubernetes)",
                "Implement proper security controls and compliance",
                "Design for horizontal scalability"
            ])
        
        if task.quality_level == CodeQuality.ENTERPRISE:
            recommendations.extend([
                "Implement comprehensive testing strategy",
                "Use infrastructure as code",
                "Implement proper CI/CD pipelines",
                "Document all architectural decisions",
                "Conduct regular architecture reviews"
            ])
        
        return recommendations


class CoderAgent:
    """Coder mode agent for code generation and implementation"""
    
    def __init__(self):
        self.mode = AgentMode.CODER
        self.name = "Code Generator"
        self.preferred_provider = AIProvider.OPENROUTER
        self.supported_languages = [
            "python", "javascript", "typescript", "java", "go", 
            "rust", "c++", "c#", "php", "ruby", "swift", "kotlin"
        ]
    
    async def process_task(self, task: EnhancedTask) -> Dict[str, Any]:
        """Process code generation and implementation tasks"""
        
        # Detect programming language from context
        language = self._detect_language(task)
        
        # Use direct code generation (Serena integration handled at app level)
        # Serena tools are available through the main application state
        return await self._generate_code_direct(task, language)
    
    def _detect_language(self, task: EnhancedTask) -> str:
        """Detect programming language from task context"""
        description_lower = task.description.lower()
        context_text = json.dumps(task.context).lower()
        combined_text = f"{description_lower} {context_text}"
        
        # Language detection patterns
        language_patterns = {
            "python": [r'\bpython\b', r'\.py\b', r'\bdjango\b', r'\bflask\b', r'\bfastapi\b'],
            "javascript": [r'\bjavascript\b', r'\bjs\b', r'\bnode\b', r'\breact\b', r'\bvue\b'],
            "typescript": [r'\btypescript\b', r'\bts\b', r'\bangular\b'],
            "java": [r'\bjava\b', r'\bspring\b', r'\.java\b'],
            "go": [r'\bgolang\b', r'\bgo\b(?!\s+to)', r'\.go\b'],
            "rust": [r'\brust\b', r'\.rs\b'],
            "c++": [r'\bc\+\+\b', r'\bcpp\b', r'\.cpp\b'],
            "c#": [r'\bc#\b', r'\bcsharp\b', r'\.cs\b', r'\b\.net\b'],
            "php": [r'\bphp\b', r'\.php\b'],
            "ruby": [r'\bruby\b', r'\.rb\b', r'\brails\b'],
            "swift": [r'\bswift\b', r'\bios\b'],
            "kotlin": [r'\bkotlin\b', r'\.kt\b']
        }
        
        for language, patterns in language_patterns.items():
            for pattern in patterns:
                if re.search(pattern, combined_text):
                    return language
        
        # Default to Python if no language detected
        return "python"
    
    async def _generate_code_direct(self, task: EnhancedTask, language: str) -> Dict[str, Any]:
        """Generate code using direct AI generation"""
        
        quality_requirements = {
            CodeQuality.DRAFT: "Basic functionality, minimal error handling",
            CodeQuality.REVIEW: "Good structure, basic error handling, some comments",
            CodeQuality.PRODUCTION: "Production-ready, comprehensive error handling, full documentation",
            CodeQuality.ENTERPRISE: "Enterprise-grade, extensive testing, security considerations"
        }
        
        code_prompt = f"""
You are an expert {language} developer. Generate high-quality code for:

Task: {task.description}

Requirements:
- Programming Language: {language}
- Quality Level: {task.quality_level.value} ({quality_requirements[task.quality_level]})
- Specific Requirements: {', '.join(task.requirements) if task.requirements else 'None specified'}
- Constraints: {', '.join(task.constraints) if task.constraints else 'None specified'}

Code Generation Guidelines:
1. Write clean, readable, and maintainable code
2. Include comprehensive error handling
3. Add detailed comments and docstrings
4. Follow language-specific best practices
5. Include type hints where applicable
6. Make code modular and reusable
7. Include input validation and security considerations
8. Add logging where appropriate

Additional Context: {json.dumps(task.context) if task.context else 'None'}

Provide ONLY the code without explanations. Ensure the code is complete and runnable.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            generated_code = await ai_manager.get_simple_completion(
                code_prompt,
                self.preferred_provider
            )
            
            # Clean up the generated code
            cleaned_code = self._clean_generated_code(generated_code)
            
            # Validate the generated code
            validation_result = await self._validate_generated_code(cleaned_code, language)
            
            # Generate additional deliverables
            deliverables = await self._generate_code_deliverables(task, cleaned_code, language)
            
            # Generate test cases if quality level requires it
            tests = None
            if task.quality_level in [CodeQuality.PRODUCTION, CodeQuality.ENTERPRISE]:
                tests = await self._generate_test_cases(cleaned_code, language, task)
            
            return {
                "success": True,
                "mode": self.mode.value,
                "language": language,
                "code": cleaned_code,
                "validation": validation_result,
                "tests": tests,
                "mcp_enhanced": False,
                "quality_level": task.quality_level.value,
                "deliverables": deliverables,
                "quality_score": validation_result.get("score", 0)
            }
            
        except Exception as e:
            return {
                "success": False,
                "mode": self.mode.value,
                "error": f"Code generation failed: {str(e)}"
            }
    
    def _clean_generated_code(self, code: str) -> str:
        """Clean up generated code by removing markdown formatting"""
        # Remove markdown code blocks
        code = re.sub(r'^```\w*\n', '', code, flags=re.MULTILINE)
        code = re.sub(r'\n```$', '', code, flags=re.MULTILINE)
        code = code.strip()
        return code
    
    async def _validate_generated_code(self, code: str, language: str) -> Dict[str, Any]:
        """Validate generated code quality and correctness"""
        validation_result = {
            "syntax_valid": False,
            "quality_score": 0,
            "issues": [],
            "recommendations": []
        }
        
        if language == "python":
            # Python syntax validation
            try:
                ast.parse(code)
                validation_result["syntax_valid"] = True
            except SyntaxError as e:
                validation_result["issues"].append({
                    "type": "syntax_error",
                    "message": str(e),
                    "line": e.lineno
                })
            
            # Basic quality checks
            lines = code.split('\n')
            
            # Check for docstrings
            if '"""' in code or "'''" in code:
                validation_result["quality_score"] += 20
            
            # Check for type hints
            if ': ' in code and '->' in code:
                validation_result["quality_score"] += 15
            
            # Check for error handling
            if 'try:' in code and 'except' in code:
                validation_result["quality_score"] += 20
            
            # Check for logging
            if 'logging' in code or 'logger' in code:
                validation_result["quality_score"] += 10
            
            # Check line length
            long_lines = [i for i, line in enumerate(lines, 1) if len(line) > 120]
            if long_lines:
                validation_result["issues"].append({
                    "type": "style",
                    "message": f"Lines too long (>120 chars): {long_lines[:5]}"
                })
            else:
                validation_result["quality_score"] += 10
            
            # Check for comments
            comment_lines = [line for line in lines if line.strip().startswith('#')]
            if len(comment_lines) > len(lines) * 0.1:
                validation_result["quality_score"] += 15
        
        # General code quality (language-agnostic)
        validation_result["quality_score"] += 10  # Base score
        
        # Ensure score is within bounds
        validation_result["quality_score"] = min(100, max(0, validation_result["quality_score"]))
        
        return validation_result
    
    async def _generate_test_cases(self, code: str, language: str, task: EnhancedTask) -> Dict[str, Any]:
        """Generate test cases for the code"""
        
        test_prompt = f"""
Generate comprehensive test cases for this {language} code:

```{language}
{code}
```

Task Context: {task.description}

Generate tests that cover:
1. Normal functionality
2. Edge cases
3. Error conditions
4. Input validation
5. Boundary conditions

Use appropriate testing framework for {language} (pytest for Python, Jest for JavaScript, etc.).
Provide complete, runnable test code.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            test_code = await ai_manager.get_simple_completion(
                test_prompt,
                self.preferred_provider
            )
            
            return {
                "language": language,
                "framework": self._get_test_framework(language),
                "code": self._clean_generated_code(test_code),
                "coverage_areas": [
                    "normal_functionality",
                    "edge_cases", 
                    "error_conditions",
                    "input_validation"
                ]
            }
            
        except Exception as e:
            return {
                "error": f"Test generation failed: {str(e)}"
            }
    
    def _get_test_framework(self, language: str) -> str:
        """Get recommended test framework for language"""
        frameworks = {
            "python": "pytest",
            "javascript": "jest",
            "typescript": "jest",
            "java": "junit",
            "go": "testing",
            "rust": "cargo test",
            "c++": "catch2",
            "c#": "nunit",
            "php": "phpunit",
            "ruby": "rspec"
        }
        return frameworks.get(language, "custom")
    
    async def _generate_code_deliverables(self, task: EnhancedTask, code: str, language: str) -> List[Dict[str, Any]]:
        """Generate code deliverables"""
        deliverables = []
        
        # Source code
        deliverables.append({
            "type": "source_code",
            "name": f"Implementation ({language})",
            "description": "Main implementation code",
            "format": language,
            "priority": "high",
            "content_preview": code[:200] + "..." if len(code) > 200 else code
        })
        
        # Documentation
        deliverables.append({
            "type": "documentation",
            "name": "Code Documentation",
            "description": "API documentation and usage guide",
            "format": "markdown",
            "priority": "medium"
        })
        
        # Test cases (for production and enterprise quality)
        if task.quality_level in [CodeQuality.PRODUCTION, CodeQuality.ENTERPRISE]:
            deliverables.append({
                "type": "tests",
                "name": "Test Suite",
                "description": "Comprehensive test cases",
                "format": language,
                "priority": "high"
            })
        
        # Configuration files
        if task.complexity in [TaskComplexity.COMPLEX, TaskComplexity.ENTERPRISE]:
            deliverables.append({
                "type": "configuration",
                "name": "Configuration Files",
                "description": "Environment and deployment configuration",
                "format": "yaml",
                "priority": "medium"
            })
        
        return deliverables


class DebuggerAgent:
    """Debugger mode agent for error analysis and debugging"""
    
    def __init__(self):
        self.mode = AgentMode.DEBUGGER
        self.name = "Error Analyzer"
        self.preferred_provider = AIProvider.OPENROUTER 
    
    async def process_task(self, task: EnhancedTask) -> Dict[str, Any]:
        """Process debugging and error analysis tasks"""
        
        # Use direct debugging analysis (Serena integration handled at app level)
        # Serena tools are available through the main application state
        return await self._analyze_error_direct(task)
    
    async def _analyze_error_direct(self, task: EnhancedTask) -> Dict[str, Any]:
        """Analyze errors using direct AI analysis"""
        
        debug_prompt = f"""
You are an expert debugging specialist. Analyze this error/issue and provide comprehensive debugging guidance:

Issue Description: {task.description}

Context Information:
{json.dumps(task.context, indent=2) if task.context else 'No additional context provided'}

Please provide:

1. ROOT CAUSE ANALYSIS
   - Identify the most likely cause of the issue
   - Explain why this error occurs
   - List contributing factors

2. DEBUGGING STEPS
   - Step-by-step debugging procedure
   - Tools and techniques to use
   - Data to collect for analysis

3. IMMEDIATE SOLUTIONS
   - Quick fixes to resolve the immediate issue
   - Workarounds if direct fix is not possible
   - Risk assessment for each solution

4. LONG-TERM PREVENTION
   - Code improvements to prevent recurrence
   - Best practices to follow
   - Monitoring and alerting recommendations

5. TESTING STRATEGY
   - How to verify the fix works
   - Regression testing approach
   - Performance impact assessment

Format your response as structured JSON for easy parsing.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            analysis_response = await ai_manager.get_simple_completion(
                debug_prompt,
                self.preferred_provider
            )
            
            # Generate debugging deliverables
            deliverables = await self._generate_debugging_deliverables(task, analysis_response)
            
            # Extract error patterns for learning
            error_patterns = self._extract_error_patterns(task.description)
            
            return {
                "success": True,
                "mode": self.mode.value,
                "analysis": analysis_response,
                "mcp_enhanced": False,
                "error_patterns": error_patterns,
                "debugging_strategy": await self._generate_debugging_strategy(task),
                "deliverables": deliverables,
                "confidence_score": self._calculate_confidence_score(task)
            }
            
        except Exception as e:
            return {
                "success": False,
                "mode": self.mode.value,
                "error": f"Error analysis failed: {str(e)}"
            }
    
    async def _generate_debugging_strategy(self, task: EnhancedTask) -> Dict[str, Any]:
        """Generate debugging strategy based on task complexity"""
        
        strategies = {
            TaskComplexity.SIMPLE: {
                "approach": "direct_debugging",
                "tools": ["logging", "print_statements", "debugger"],
                "time_estimate": "30 minutes - 2 hours"
            },
            TaskComplexity.MODERATE: {
                "approach": "systematic_debugging",
                "tools": ["logging", "debugger", "profiler", "unit_tests"],
                "time_estimate": "2 hours - 1 day"
            },
            TaskComplexity.COMPLEX: {
                "approach": "comprehensive_analysis",
                "tools": ["distributed_tracing", "profiler", "monitoring", "integration_tests"],
                "time_estimate": "1 day - 1 week"
            },
            TaskComplexity.ENTERPRISE: {
                "approach": "enterprise_debugging",
                "tools": ["APM_tools", "distributed_tracing", "comprehensive_monitoring", "automated_testing"],
                "time_estimate": "1 week+"
            }
        }
        
        return strategies.get(task.complexity, strategies[TaskComplexity.MODERATE])
    
    def _extract_error_patterns(self, error_description: str) -> List[str]:
        """Extract common error patterns from description"""
        patterns = []
        
        error_types = {
            "null_pointer": [r"null.*pointer", r"none.*type", r"null.*reference"],
            "index_error": [r"index.*out.*bounds", r"list.*index", r"array.*index"],
            "type_error": [r"type.*error", r"wrong.*type", r"invalid.*type"],
            "connection_error": [r"connection.*error", r"network.*error", r"timeout"],
            "authentication": [r"auth.*error", r"unauthorized", r"permission.*denied"],
            "memory_error": [r"memory.*error", r"out.*of.*memory", r"segmentation.*fault"],
            "syntax_error": [r"syntax.*error", r"parsing.*error", r"invalid.*syntax"]
        }
        
        description_lower = error_description.lower()
        for pattern_name, pattern_list in error_types.items():
            for pattern in pattern_list:
                if re.search(pattern, description_lower):
                    patterns.append(pattern_name)
                    break
        
        return patterns
    
    def _calculate_confidence_score(self, task: EnhancedTask) -> int:
        """Calculate confidence score for debugging analysis"""
        score = 50  # Base score
        
        # Increase score based on available context
        if task.context:
            score += 20
        
        # Increase score if error patterns are recognized
        error_patterns = self._extract_error_patterns(task.description)
        if error_patterns:
            score += 15
        
        # Adjust based on task complexity
        complexity_adjustment = {
            TaskComplexity.SIMPLE: 15,
            TaskComplexity.MODERATE: 10,
            TaskComplexity.COMPLEX: -5,
            TaskComplexity.ENTERPRISE: -10
        }
        score += complexity_adjustment.get(task.complexity, 0)
        
        return min(100, max(0, score))
    
    async def _generate_debugging_deliverables(self, task: EnhancedTask, analysis: str) -> List[Dict[str, Any]]:
        """Generate debugging deliverables"""
        deliverables = []
        
        # Debugging report
        deliverables.append({
            "type": "report",
            "name": "Error Analysis Report",
            "description": "Comprehensive error analysis and debugging guide",
            "format": "markdown",
            "priority": "high"
        })
        
        # Debugging checklist
        deliverables.append({
            "type": "checklist",
            "name": "Debugging Checklist",
            "description": "Step-by-step debugging procedure",
            "format": "markdown",
            "priority": "high"
        })
        
        # Test cases for verification
        deliverables.append({
            "type": "tests",
            "name": "Verification Tests",
            "description": "Tests to verify the fix works correctly",
            "format": "code",
            "priority": "medium"
        })
        
        # Monitoring setup (for complex issues)
        if task.complexity in [TaskComplexity.COMPLEX, TaskComplexity.ENTERPRISE]:
            deliverables.append({
                "type": "monitoring",
                "name": "Monitoring Configuration",
                "description": "Monitoring setup to prevent future occurrences",
                "format": "yaml",
                "priority": "medium"
            })
        
        return deliverables


class EnhancedAgentOrchestrator:
    """Enhanced orchestrator with mode-specific agents and MCP integration"""
    
    def __init__(self):
        self.architect = ArchitectAgent()
        self.coder = CoderAgent()
        self.debugger = DebuggerAgent()
        
        # Keep existing browser agent from original system
        from agent_system import BrowserAgent
        self.browser = BrowserAgent()
        
        self.agents = {
            AgentMode.ARCHITECT: self.architect,
            AgentMode.CODER: self.coder,
            AgentMode.DEBUGGER: self.debugger,
            AgentMode.BROWSER: self.browser
        }
        
        self.active_tasks = {}
        self.task_history = []
        
        # Initialize MCP integration (will be done when first used)
        self._mcp_initialized = False
    
    async def _initialize_mcp(self):
        """Initialize MCP integration (now handled by Serena at app level)"""
        if not self._mcp_initialized:
            # Serena client initialization is handled at the application level
            # No need for separate MCP initialization here
            self._mcp_initialized = True
    
    def detect_agent_mode(self, description: str) -> AgentMode:
        """Automatically detect the appropriate agent mode"""
        description_lower = description.lower()
        
        # Architecture keywords
        architecture_keywords = [
            "design", "architecture", "system", "plan", "structure",
            "components", "services", "infrastructure", "scalability",
            "database design", "api design", "system design"
        ]
        
        # Coding keywords
        coding_keywords = [
            "implement", "code", "function", "class", "algorithm",
            "develop", "create", "build", "write code", "programming",
            "generate code", "implementation"
        ]
        
        # Debugging keywords
        debugging_keywords = [
            "debug", "error", "bug", "fix", "issue", "problem",
            "crash", "exception", "troubleshoot", "analyze error",
            "not working", "broken"
        ]
        
        # Browser keywords
        browser_keywords = [
            "browse", "website", "web", "navigate", "click", "search",
            "scrape", "automation", "browser", "page", "url"
        ]
        
        # Count matches for each mode
        architecture_score = sum(1 for keyword in architecture_keywords if keyword in description_lower)
        coding_score = sum(1 for keyword in coding_keywords if keyword in description_lower)
        debugging_score = sum(1 for keyword in debugging_keywords if keyword in description_lower)
        browser_score = sum(1 for keyword in browser_keywords if keyword in description_lower)
        
        # Determine mode based on highest score
        scores = {
            AgentMode.ARCHITECT: architecture_score,
            AgentMode.CODER: coding_score,
            AgentMode.DEBUGGER: debugging_score,
            AgentMode.BROWSER: browser_score
        }
        
        max_score = max(scores.values())
        if max_score == 0:
            return AgentMode.GENERAL
        
        # Return the mode with highest score
        for mode, score in scores.items():
            if score == max_score:
                return mode
        
        return AgentMode.GENERAL
    
    async def execute_enhanced_task(
        self, 
        description: str, 
        mode: Optional[AgentMode] = None,
        complexity: TaskComplexity = TaskComplexity.MODERATE,
        quality_level: CodeQuality = CodeQuality.PRODUCTION,
        context: Dict[str, Any] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute task with enhanced agent capabilities"""
        
        # Auto-detect mode if not specified
        if mode is None:
            mode = self.detect_agent_mode(description)
        
        # Create enhanced task
        task = EnhancedTask(
            id=str(uuid.uuid4()),
            description=description,
            mode=mode,
            complexity=complexity,
            quality_level=quality_level,
            context=context or {}
        )
        
        self.active_tasks[task.id] = task
        
        yield {
            "type": "task_started",
            "task_id": task.id,
            "mode": mode.value,
            "complexity": complexity.value,
            "quality_level": quality_level.value,
            "description": description
        }
        
        try:
            # Route to appropriate agent
            if mode == AgentMode.BROWSER:
                # Use existing browser agent for browser tasks
                from agent_system import Task, TaskStatus
                browser_task = Task(
                    id=task.id,
                    description=description,
                    task_type="web_browsing",
                    created_at=datetime.utcnow()
                )
                result = await self.browser.process_task(browser_task)
            else:
                # Use enhanced agents
                agent = self.agents.get(mode)
                if not agent:
                    raise ValueError(f"No agent available for mode: {mode.value}")
                
                result = await agent.process_task(task)
            
            # Add result to task history
            self.task_history.append({
                "task": task,
                "result": result,
                "timestamp": datetime.utcnow()
            })
            
            yield {
                "type": "task_completed",
                "task_id": task.id,
                "mode": mode.value,
                "result": result,
                "success": result.get("success", False)
            }
            
        except Exception as e:
            error_result = {
                "success": False,
                "mode": mode.value,
                "error": str(e),
                "traceback": traceback.format_exc()
            }
            
            yield {
                "type": "task_failed",
                "task_id": task.id,
                "mode": mode.value,
                "error": str(e),
                "result": error_result
            }
        
        finally:
            # Clean up
            if task.id in self.active_tasks:
                del self.active_tasks[task.id]
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """Get enhanced orchestrator status"""
        # MCP status now handled by Serena at application level
        
        return {
            "agents": {
                "architect": {"status": "ready", "mode": "system_design"},
                "coder": {"status": "ready", "mode": "code_generation"},
                "debugger": {"status": "ready", "mode": "error_analysis"},
                "browser": {"status": "ready", "mode": "web_automation"}
            },
            "active_tasks": len(self.active_tasks),
            "completed_tasks": len(self.task_history),
            "mcp_integration": {
                "enabled": True,
                "connected_servers": mcp_status.get("connected_servers", 0),
                "total_tools": mcp_status.get("total_tools", 0),
                "total_resources": mcp_status.get("total_resources", 0)
            },
            "supported_modes": [mode.value for mode in AgentMode],
            "complexity_levels": [level.value for level in TaskComplexity],
            "quality_levels": [level.value for level in CodeQuality]
        }


# Global enhanced orchestrator instance
enhanced_orchestrator = EnhancedAgentOrchestrator()