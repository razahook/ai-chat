"""
MCP (Model Context Protocol) Server Implementation
Provides MCP server functionality for enhanced AI model interactions
"""

import asyncio
import json
import uuid
import websockets
from typing import Dict, Any, List, Optional, Callable, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
import logging
from datetime import datetime
import traceback

logger = logging.getLogger(__name__)


class MCPMessageType(Enum):
    """MCP message types"""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"


class MCPMethod(Enum):
    """Standard MCP methods"""
    INITIALIZE = "initialize"
    TOOLS_LIST = "tools/list"
    TOOLS_CALL = "tools/call"
    RESOURCES_LIST = "resources/list"
    RESOURCES_READ = "resources/read"
    PROMPTS_LIST = "prompts/list"
    PROMPTS_GET = "prompts/get"
    COMPLETION = "completion"
    SAMPLING = "sampling"


@dataclass
class MCPMessage:
    """MCP message structure"""
    jsonrpc: str = "2.0"
    id: Optional[str] = None
    method: Optional[str] = None
    params: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None


@dataclass
class MCPTool:
    """MCP tool definition"""
    name: str
    description: str
    inputSchema: Dict[str, Any]
    handler: Callable


@dataclass
class MCPResource:
    """MCP resource definition"""
    uri: str
    name: str
    description: str
    mimeType: str
    handler: Callable


@dataclass
class MCPPrompt:
    """MCP prompt template"""
    name: str
    description: str
    arguments: List[Dict[str, Any]]
    handler: Callable


class MCPServer:
    """MCP Server implementation"""
    
    def __init__(self, name: str = "Enhanced AI Agent MCP Server", version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.tools: Dict[str, MCPTool] = {}
        self.resources: Dict[str, MCPResource] = {}
        self.prompts: Dict[str, MCPPrompt] = {}
        self.clients: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.server = None
        
        # Register built-in tools
        self._register_builtin_tools()
        self._register_builtin_resources()
        self._register_builtin_prompts()
    
    def _register_builtin_tools(self):
        """Register built-in MCP tools"""
        
        # Code Generation Tool
        self.register_tool(
            "generate_code",
            "Generate code based on specifications",
            {
                "type": "object",
                "properties": {
                    "language": {"type": "string", "description": "Programming language"},
                    "specification": {"type": "string", "description": "Code specification"},
                    "style": {"type": "string", "description": "Code style preference"}
                },
                "required": ["language", "specification"]
            },
            self._handle_code_generation
        )
        
        # Code Validation Tool
        self.register_tool(
            "validate_code",
            "Validate and check code quality",
            {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Code to validate"},
                    "language": {"type": "string", "description": "Programming language"},
                    "checks": {"type": "array", "items": {"type": "string"}, "description": "Types of checks to perform"}
                },
                "required": ["code", "language"]
            },
            self._handle_code_validation
        )
        
        # System Architecture Tool
        self.register_tool(
            "design_architecture",
            "Design system architecture based on requirements",
            {
                "type": "object",
                "properties": {
                    "requirements": {"type": "string", "description": "System requirements"},
                    "constraints": {"type": "array", "items": {"type": "string"}, "description": "System constraints"},
                    "scale": {"type": "string", "description": "Expected system scale"}
                },
                "required": ["requirements"]
            },
            self._handle_architecture_design
        )
        
        # Debug Analysis Tool
        self.register_tool(
            "analyze_error",
            "Analyze errors and provide debugging suggestions",
            {
                "type": "object",
                "properties": {
                    "error_message": {"type": "string", "description": "Error message"},
                    "code_context": {"type": "string", "description": "Code context where error occurred"},
                    "stack_trace": {"type": "string", "description": "Stack trace if available"}
                },
                "required": ["error_message"]
            },
            self._handle_error_analysis
        )
        
        # File Creation Tool
        self.register_tool(
            "create_file",
            "Create a new file with specified content in the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path where the file should be created"},
                    "content": {"type": "string", "description": "Content to write to the file"}
                },
                "required": ["file_path", "content"]
            },
            self._handle_create_file
        )
        
        # File Reading Tool
        self.register_tool(
            "read_file",
            "Read the contents of a file from the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path of the file to read"}
                },
                "required": ["file_path"]
            },
            self._handle_read_file
        )
        
        # Directory Listing Tool
        self.register_tool(
            "list_directory",
            "List the contents of a directory in the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "directory_path": {"type": "string", "description": "Path of the directory to list"}
                },
                "required": ["directory_path"]
            },
            self._handle_list_directory
        )
        
        # Directory Creation Tool
        self.register_tool(
            "create_folder",
            "Create a directory in the Daytona sandbox with specific permissions",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the directory to create"},
                    "permissions": {"type": "string", "description": "Directory permissions (e.g., '755')", "default": "755"}
                },
                "required": ["path"]
            },
            self._handle_create_folder
        )
        
        # File Deletion Tool
        self.register_tool(
            "delete_file",
            "Delete a file from the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to the file to delete"}
                },
                "required": ["file_path"]
            },
            self._handle_delete_file
        )
        
        # File Search Tool
        self.register_tool(
            "find_files",
            "Search for text patterns in files within the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to search in (searches recursively if directory)"},
                    "pattern": {"type": "string", "description": "Text pattern to search for"}
                },
                "required": ["path", "pattern"]
            },
            self._handle_find_files
        )
        
        # Text Replace Tool
        self.register_tool(
            "replace_in_files",
            "Replace text patterns in files within the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "files": {"type": "array", "items": {"type": "string"}, "description": "List of file paths to modify"},
                    "pattern": {"type": "string", "description": "Text pattern to find"},
                    "new_value": {"type": "string", "description": "Text to replace with"}
                },
                "required": ["files", "pattern", "new_value"]
            },
            self._handle_replace_in_files
        )
        
        # Python Execution Tool
        self.register_tool(
            "execute_python",
            "Execute Python code in the Daytona sandbox",
            {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to execute"}
                },
                "required": ["code"]
            },
            self._handle_execute_python
        )
    
    def _register_builtin_resources(self):
        """Register built-in MCP resources"""
        
        # System Information Resource
        self.register_resource(
            "system://info",
            "System Information",
            "Current system status and information",
            "application/json",
            self._handle_system_info
        )
        
        # Code Templates Resource
        self.register_resource(
            "templates://code",
            "Code Templates",
            "Available code templates and patterns",
            "application/json",
            self._handle_code_templates
        )
    
    def _register_builtin_prompts(self):
        """Register built-in MCP prompts"""
        
        # Code Review Prompt
        self.register_prompt(
            "code_review",
            "Perform comprehensive code review",
            [
                {"name": "code", "description": "Code to review", "required": True},
                {"name": "focus", "description": "Review focus areas", "required": False}
            ],
            self._handle_code_review_prompt
        )
        
        # Architecture Planning Prompt
        self.register_prompt(
            "architecture_planning",
            "Plan system architecture",
            [
                {"name": "requirements", "description": "System requirements", "required": True},
                {"name": "constraints", "description": "System constraints", "required": False}
            ],
            self._handle_architecture_planning_prompt
        )
    
    def register_tool(self, name: str, description: str, input_schema: Dict[str, Any], handler: Callable):
        """Register a new MCP tool"""
        self.tools[name] = MCPTool(name, description, input_schema, handler)
        logger.info(f"Registered MCP tool: {name}")
    
    def register_resource(self, uri: str, name: str, description: str, mime_type: str, handler: Callable):
        """Register a new MCP resource"""
        self.resources[uri] = MCPResource(uri, name, description, mime_type, handler)
        logger.info(f"Registered MCP resource: {uri}")
    
    def register_prompt(self, name: str, description: str, arguments: List[Dict[str, Any]], handler: Callable):
        """Register a new MCP prompt"""
        self.prompts[name] = MCPPrompt(name, description, arguments, handler)
        logger.info(f"Registered MCP prompt: {name}")
    
    async def _handle_code_generation(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle code generation requests"""
        language = params.get("language", "python")
        specification = params.get("specification", "")
        style = params.get("style", "clean")
        
        # Import AI model manager for code generation
        from ai_model_manager import get_ai_model_manager_instance
        
        prompt = f"""
Generate {language} code based on this specification:
{specification}

Requirements:
- Follow {style} coding style
- Include proper error handling
- Add comprehensive comments
- Ensure code is production-ready
- Include type hints where applicable

Provide only the code without explanations.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            generated_code = await ai_manager.get_simple_completion(prompt)
            
            return {
                "success": True,
                "code": generated_code,
                "language": language,
                "specification": specification,
                "style": style
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _handle_code_validation(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle code validation requests"""
        code = params.get("code", "")
        language = params.get("language", "python")
        checks = params.get("checks", ["syntax", "style", "security"])
        
        validation_results = {
            "success": True,
            "language": language,
            "checks_performed": checks,
            "issues": [],
            "score": 100
        }
        
        # Perform basic validation checks
        issues = []
        
        if "syntax" in checks:
            # Basic syntax checking (simplified)
            if language == "python":
                try:
                    compile(code, '<string>', 'exec')
                except SyntaxError as e:
                    issues.append({
                        "type": "syntax",
                        "severity": "error",
                        "message": str(e),
                        "line": getattr(e, 'lineno', None)
                    })
        
        if "style" in checks:
            # Basic style checks
            if language == "python":
                lines = code.split('\n')
                for i, line in enumerate(lines, 1):
                    if len(line) > 120:
                        issues.append({
                            "type": "style",
                            "severity": "warning",
                            "message": "Line too long (>120 characters)",
                            "line": i
                        })
        
        if "security" in checks:
            # Basic security checks
            dangerous_patterns = ["eval(", "exec(", "subprocess.call", "os.system"]
            for pattern in dangerous_patterns:
                if pattern in code:
                    issues.append({
                        "type": "security",
                        "severity": "warning",
                        "message": f"Potentially dangerous pattern: {pattern}",
                        "line": None
                    })
        
        validation_results["issues"] = issues
        validation_results["score"] = max(0, 100 - len(issues) * 10)
        
        return validation_results
    
    async def _handle_architecture_design(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle system architecture design requests"""
        requirements = params.get("requirements", "")
        constraints = params.get("constraints", [])
        scale = params.get("scale", "medium")
        
        from ai_model_manager import get_ai_model_manager_instance
        
        prompt = f"""
Design a system architecture based on these requirements:
{requirements}

Constraints:
{', '.join(constraints) if constraints else 'None specified'}

Expected scale: {scale}

Provide a comprehensive architecture design including:
1. High-level system components
2. Data flow and communication patterns
3. Technology stack recommendations
4. Scalability considerations
5. Security measures
6. Deployment strategy

Format as structured JSON.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            architecture_design = await ai_manager.get_simple_completion(prompt)
            
            return {
                "success": True,
                "requirements": requirements,
                "constraints": constraints,
                "scale": scale,
                "design": architecture_design
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _handle_error_analysis(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle error analysis and debugging requests"""
        error_message = params.get("error_message", "")
        code_context = params.get("code_context", "")
        stack_trace = params.get("stack_trace", "")
        
        from ai_model_manager import get_ai_model_manager_instance
        
        prompt = f"""
Analyze this error and provide debugging suggestions:

Error Message: {error_message}

Code Context:
{code_context}

Stack Trace:
{stack_trace}

Provide:
1. Root cause analysis
2. Possible solutions
3. Prevention strategies
4. Best practices to avoid similar issues

Format as structured analysis.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            analysis = await ai_manager.get_simple_completion(prompt)
            
            return {
                "success": True,
                "error_message": error_message,
                "analysis": analysis,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _handle_system_info(self, uri: str) -> Dict[str, Any]:
        """Handle system information resource requests"""
        return {
            "server_name": self.name,
            "server_version": self.version,
            "tools_count": len(self.tools),
            "resources_count": len(self.resources),
            "prompts_count": len(self.prompts),
            "active_clients": len(self.clients),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _handle_code_templates(self, uri: str) -> Dict[str, Any]:
        """Handle code templates resource requests"""
        templates = {
            "python": {
                "class": "class {name}:\n    def __init__(self):\n        pass",
                "function": "def {name}():\n    pass",
                "async_function": "async def {name}():\n    pass",
                "exception": "class {name}Exception(Exception):\n    pass"
            },
            "javascript": {
                "function": "function {name}() {\n    // Implementation\n}",
                "async_function": "async function {name}() {\n    // Implementation\n}",
                "class": "class {name} {\n    constructor() {\n        // Constructor\n    }\n}"
            }
        }
        return templates
    
    async def _handle_code_review_prompt(self, arguments: Dict[str, Any]) -> str:
        """Handle code review prompt generation"""
        code = arguments.get("code", "")
        focus = arguments.get("focus", "general quality")
        
        return f"""
Please perform a comprehensive code review focusing on {focus}.

Code to review:
```
{code}
```

Please analyze:
1. Code quality and readability
2. Potential bugs or issues
3. Performance considerations
4. Security vulnerabilities
5. Best practices adherence
6. Suggestions for improvement

Provide detailed feedback with specific examples and recommendations.
"""
    
    async def _handle_architecture_planning_prompt(self, arguments: Dict[str, Any]) -> str:
        """Handle architecture planning prompt generation"""
        requirements = arguments.get("requirements", "")
        constraints = arguments.get("constraints", "")
        
        return f"""
Design a comprehensive system architecture for the following requirements:

Requirements:
{requirements}

Constraints:
{constraints}

Please provide:
1. High-level architecture diagram description
2. Component breakdown and responsibilities
3. Data flow and API design
4. Technology stack recommendations
5. Scalability and performance considerations
6. Security architecture
7. Deployment and infrastructure requirements
8. Monitoring and observability strategy

Focus on creating a maintainable, scalable, and robust architecture.
"""
    
    async def handle_message(self, websocket, message: str) -> None:
        """Handle incoming MCP messages"""
        try:
            data = json.loads(message)
            mcp_message = MCPMessage(**data)
            
            if mcp_message.method == MCPMethod.INITIALIZE.value:
                await self._handle_initialize(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.TOOLS_LIST.value:
                await self._handle_tools_list(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.TOOLS_CALL.value:
                await self._handle_tools_call(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.RESOURCES_LIST.value:
                await self._handle_resources_list(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.RESOURCES_READ.value:
                await self._handle_resources_read(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.PROMPTS_LIST.value:
                await self._handle_prompts_list(websocket, mcp_message)
            elif mcp_message.method == MCPMethod.PROMPTS_GET.value:
                await self._handle_prompts_get(websocket, mcp_message)
            else:
                await self._send_error(websocket, mcp_message.id, -32601, "Method not found")
                
        except json.JSONDecodeError:
            await self._send_error(websocket, None, -32700, "Parse error")
        except Exception as e:
            logger.error(f"Error handling MCP message: {e}")
            await self._send_error(websocket, None, -32603, "Internal error")
    
    async def _handle_initialize(self, websocket, message: MCPMessage):
        """Handle MCP initialize request"""
        client_id = str(uuid.uuid4())
        self.clients[client_id] = websocket
        
        response = MCPMessage(
            id=message.id,
            result={
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {"listChanged": True},
                    "resources": {"subscribe": True, "listChanged": True},
                    "prompts": {"listChanged": True}
                },
                "serverInfo": {
                    "name": self.name,
                    "version": self.version
                },
                "clientId": client_id
            }
        )
        await websocket.send(json.dumps(response.__dict__))
    
    async def _handle_tools_list(self, websocket, message: MCPMessage):
        """Handle tools list request"""
        tools = [
            {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema
            }
            for tool in self.tools.values()
        ]
        
        response = MCPMessage(
            id=message.id,
            result={"tools": tools}
        )
        await websocket.send(json.dumps(response.__dict__))
    
    async def _handle_tools_call(self, websocket, message: MCPMessage):
        """Handle tool call request"""
        if not message.params:
            await self._send_error(websocket, message.id, -32602, "Invalid params")
            return
        
        tool_name = message.params.get("name")
        arguments = message.params.get("arguments", {})
        
        if tool_name not in self.tools:
            await self._send_error(websocket, message.id, -32602, f"Tool not found: {tool_name}")
            return
        
        try:
            tool = self.tools[tool_name]
            result = await tool.handler(arguments)
            
            response = MCPMessage(
                id=message.id,
                result={
                    "content": [{
                        "type": "text",
                        "text": json.dumps(result, indent=2)
                    }]
                }
            )
            await websocket.send(json.dumps(response.__dict__))
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            await self._send_error(websocket, message.id, -32603, f"Tool execution failed: {str(e)}")
    
    async def _handle_resources_list(self, websocket, message: MCPMessage):
        """Handle resources list request"""
        resources = [
            {
                "uri": resource.uri,
                "name": resource.name,
                "description": resource.description,
                "mimeType": resource.mimeType
            }
            for resource in self.resources.values()
        ]
        
        response = MCPMessage(
            id=message.id,
            result={"resources": resources}
        )
        await websocket.send(json.dumps(response.__dict__))
    
    async def _handle_resources_read(self, websocket, message: MCPMessage):
        """Handle resource read request"""
        if not message.params:
            await self._send_error(websocket, message.id, -32602, "Invalid params")
            return
        
        uri = message.params.get("uri")
        if uri not in self.resources:
            await self._send_error(websocket, message.id, -32602, f"Resource not found: {uri}")
            return
        
        try:
            resource = self.resources[uri]
            content = await resource.handler(uri)
            
            response = MCPMessage(
                id=message.id,
                result={
                    "contents": [{
                        "uri": uri,
                        "mimeType": resource.mimeType,
                        "text": json.dumps(content, indent=2)
                    }]
                }
            )
            await websocket.send(json.dumps(response.__dict__))
            
        except Exception as e:
            logger.error(f"Error reading resource {uri}: {e}")
            await self._send_error(websocket, message.id, -32603, f"Resource read failed: {str(e)}")
    
    async def _handle_prompts_list(self, websocket, message: MCPMessage):
        """Handle prompts list request"""
        prompts = [
            {
                "name": prompt.name,
                "description": prompt.description,
                "arguments": prompt.arguments
            }
            for prompt in self.prompts.values()
        ]
        
        response = MCPMessage(
            id=message.id,
            result={"prompts": prompts}
        )
        await websocket.send(json.dumps(response.__dict__))
    
    async def _handle_prompts_get(self, websocket, message: MCPMessage):
        """Handle prompt get request"""
        if not message.params:
            await self._send_error(websocket, message.id, -32602, "Invalid params")
            return
        
        prompt_name = message.params.get("name")
        arguments = message.params.get("arguments", {})
        
        if prompt_name not in self.prompts:
            await self._send_error(websocket, message.id, -32602, f"Prompt not found: {prompt_name}")
            return
        
        try:
            prompt = self.prompts[prompt_name]
            content = await prompt.handler(arguments)
            
            response = MCPMessage(
                id=message.id,
                result={
                    "description": prompt.description,
                    "messages": [{
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": content
                        }
                    }]
                }
            )
            await websocket.send(json.dumps(response.__dict__))
            
        except Exception as e:
            logger.error(f"Error getting prompt {prompt_name}: {e}")
            await self._send_error(websocket, message.id, -32603, f"Prompt generation failed: {str(e)}")
    
    async def _send_error(self, websocket, message_id: Optional[str], code: int, message: str):
        """Send error response"""
        error_response = MCPMessage(
            id=message_id,
            error={
                "code": code,
                "message": message
            }
        )
        await websocket.send(json.dumps(error_response.__dict__))
    
    async def start_server(self, host: str = "localhost", port: int = 8001):
        """Start the MCP server"""
        # Check if server is already running
        if self.server is not None:
            logger.info(f"MCP Server is already running on {host}:{port}")
            return self.server
            
        async def handle_client(websocket):
            client_id = f"client_{uuid.uuid4()}"
            logger.info(f"MCP client connected: {client_id}")
            self.clients[client_id] = websocket
            
            try:
                async for message in websocket:
                    await self.handle_message(websocket, message)
            except websockets.exceptions.ConnectionClosed:
                logger.info(f"MCP client disconnected: {client_id}")
            except Exception as e:
                logger.error(f"Error handling MCP client {client_id}: {e}")
            finally:
                # Remove client from active clients
                if client_id in self.clients:
                    del self.clients[client_id]
        
        try:
            self.server = await websockets.serve(handle_client, host, port)
            logger.info(f"MCP Server started on {host}:{port}")
            return self.server
        except OSError as e:
            if e.errno == 10048:  # Port already in use
                logger.warning(f"MCP Server port {port} is already in use. Server may already be running.")
                # Try to find if there's already a server running
                import socket
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    logger.info(f"MCP Server is already accessible on {host}:{port}")
                    return None  # Server is running elsewhere
                else:
                    raise e  # Port conflict but no server responding
            else:
                raise e
    
    async def stop_server(self):
        """Stop the MCP server"""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            logger.info("MCP Server stopped")
    
    def get_status(self) -> Dict[str, Any]:
        """Get server status"""
        return {
            "name": self.name,
            "version": self.version,
            "running": self.server is not None,
            "tools": len(self.tools),
            "resources": len(self.resources),
            "prompts": len(self.prompts),
            "active_clients": len(self.clients),
            "available_tools": list(self.tools.keys()),
            "available_resources": list(self.resources.keys()),
            "available_prompts": list(self.prompts.keys())
        }
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get full tool definitions with schemas"""
        tool_definitions = []
        for name, tool in self.tools.items():
            tool_definitions.append({
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema
            })
        return tool_definitions

    async def _handle_create_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle create_file tool calls via Daytona sandbox"""
        try:
            file_path = params.get("file_path")
            content = params.get("content")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.create_file(file_path, content)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to create file: {str(e)}"
            }
    
    async def _handle_read_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle read_file tool calls via Daytona sandbox"""
        try:
            file_path = params.get("file_path")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.read_file(file_path)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to read file: {str(e)}"
            }
    
    async def _handle_list_directory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle list_directory tool calls via Daytona sandbox"""
        try:
            directory_path = params.get("directory_path")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.list_directory(directory_path)
            
            if result.success:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": result.output
                        }
                    ]
                }
            else:
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"ERROR: {result.error}"
                        }
                    ]
                }
        except Exception as e:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"ERROR: Failed to list directory: {str(e)}"
                    }
                ]
            }
    
    async def _handle_execute_python(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle execute_python tool calls via Daytona sandbox"""
        try:
            code = params.get("code")
            
            # Import Daytona manager and execution types
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            from sandbox_types import ExecutionRequest
            
            daytona_manager = await get_daytona_sandbox_manager()
            request = ExecutionRequest(code=code, language="python", timeout=30)
            result = await daytona_manager.execute_code(request)
            
            return {
                "success": result.success,
                "output": f"Python execution successful:\n---\n{result.output}\n---" if result.success else f"ERROR: {result.error}",
                "code": code
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to execute Python code: {str(e)}"
            }
    
    async def _handle_create_folder(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle create_folder tool calls via Daytona sandbox"""
        try:
            path = params.get("path")
            permissions = params.get("permissions", "755")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.create_folder(path, permissions)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "path": path,
                "permissions": permissions
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to create folder: {str(e)}"
            }
    
    async def _handle_delete_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle delete_file tool calls via Daytona sandbox"""
        try:
            file_path = params.get("file_path")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.delete_file(file_path)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to delete file: {str(e)}"
            }
    
    async def _handle_find_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle find_files tool calls via Daytona sandbox"""
        try:
            path = params.get("path")
            pattern = params.get("pattern")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.find_files(path, pattern)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "path": path,
                "pattern": pattern
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to find files: {str(e)}"
            }
    
    async def _handle_replace_in_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle replace_in_files tool calls via Daytona sandbox"""
        try:
            files = params.get("files", [])
            pattern = params.get("pattern")
            new_value = params.get("new_value")
            
            # Import Daytona manager
            from daytona_sandbox_executor import get_daytona_sandbox_manager
            
            daytona_manager = await get_daytona_sandbox_manager()
            result = await daytona_manager.replace_in_files(files, pattern, new_value)
            
            return {
                "success": result.success,
                "output": result.output if result.success else f"ERROR: {result.error}",
                "files": files,
                "pattern": pattern,
                "new_value": new_value
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to replace in files: {str(e)}"
            }


# Global MCP server instance
mcp_server = MCPServer()

if __name__ == "__main__":
    import asyncio
    
    async def main():
        print("Starting MCP Server on ws://localhost:8001")
        server = await mcp_server.start_server(host="localhost", port=8001)
        if server:
            print("MCP Server is running. Press Ctrl+C to stop.")
            # Keep the server running
            await server.wait_closed()
        else:
            print("Failed to start MCP Server")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nMCP Server stopped")
        asyncio.run(mcp_server.stop_server())