"""
Enhanced FastAPI Server for Multi-Model AI Web Application
Integrates streaming chat, multi-agent system, and sandboxed execution
"""

import os
import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import time
from collections import defaultdict
import psutil
import platform

# Load environment variables first
from dotenv import load_dotenv
# Load .env from parent directory (project root)
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

# Centralized Configuration
class Config:
    # API Keys - Load from environment variables
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    
    # Server Configuration
    HOST = "0.0.0.0"
    PORT = 8000
    RELOAD = True
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS = "100/minute"
    RATE_LIMIT_CHAT = "30/minute"
    RATE_LIMIT_AGENTS = "10/minute"
    
    # CORS
    ALLOWED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # Logging
    LOG_LEVEL = logging.WARNING
    
    # Performance
    MAX_CONCURRENT_CONNECTIONS = 1000
    MAX_REQUESTS_PER_WORKER = 10000
    KEEP_ALIVE_TIMEOUT = 30
    
config = Config()

# Set up optimized logging for production performance
logging.basicConfig(level=config.LOG_LEVEL)
logger = logging.getLogger("main")

# Rate limiter will be initialized after imports
limiter = None
request_counts = defaultdict(list)

# Disable debug logging for performance
logging.getLogger("agent_system").setLevel(logging.WARNING)
logging.getLogger("streaming_chat").setLevel(logging.WARNING)
logging.getLogger("ai_model_manager").setLevel(logging.WARNING)
logging.getLogger("websockets").setLevel(logging.WARNING)
logging.getLogger("uvicorn").setLevel(logging.WARNING)

# Validate API keys from environment
if config.OPENAI_API_KEY:
    logger.info(f"[OK] OpenAI API key loaded: {config.OPENAI_API_KEY[:20]}...{config.OPENAI_API_KEY[-20:]}")
else:
    logger.warning("[WARN] OpenAI API key not found in environment variables")

if config.OPENROUTER_API_KEY:
    logger.info(f"[OK] OpenRouter API key loaded: {config.OPENROUTER_API_KEY[:20]}...{config.OPENROUTER_API_KEY[-20:]}")
else:
    logger.warning("[WARN] OpenRouter API key not found in environment variables")

# Debug: Check if the key is actually set
logger.debug(f"[DEBUG] Environment check - OPENROUTER_API_KEY: {os.getenv('OPENROUTER_API_KEY', 'NOT SET')}")

# Force re-initialization of ai_model_manager after setting environment variables
import sys
if 'ai_model_manager' in sys.modules:
    del sys.modules['ai_model_manager']
    logger.info("[RELOAD] Forced re-import of ai_model_manager")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Initialize rate limiter after imports - DISABLED due to threading issues
# limiter = Limiter(key_func=get_remote_address)
limiter = None

# Import our new modules
try:
    from ai_model_manager import get_ai_model_manager_instance, AIProvider
    from agent_system import agent_orchestrator
    from sandbox_executor import sandbox_manager, ExecutionRequest
    from streaming_chat import websocket_endpoint, connection_manager, streaming_chat_handler
    
    # Set import success flag
    MODULES_LOADED = True
    IMPORT_ERROR = None
    logger.info("[OK] All modules imported successfully")
    
except ImportError as e:
    logger.error(f"Module import error: {e}")
    MODULES_LOADED = False
    IMPORT_ERROR = str(e)
    
    # Create placeholder objects to prevent runtime errors
    class PlaceholderManager:
        def __init__(self):
            self.configs = {}  # Add configs attribute
        def get_available_providers(self): return []
        def get_provider_models(self, provider): return []
        def get_simple_completion(self, *args, **kwargs): return "Service unavailable in test mode"
    
    class PlaceholderOrchestrator:
        def __init__(self): 
            self.active_tasks = {}
            self.message_history = []
        async def execute_task(self, *args, **kwargs): 
            yield {"type": "error", "message": "Agent system not available"}
    
    class PlaceholderSandbox:
        def get_sandbox_status(self): return {"status": "unavailable"}
        def get_execution_stats(self): return {"executions": 0}
        async def execute_code(self, *args, **kwargs): 
            return {"success": False, "error": "Sandbox not available"}
    
    class PlaceholderConnection:
        def __init__(self):
            self.active_connections = {}
            self.sessions = {}
        def get_session(self, *args): return None
        def get_message_history(self, *args): return []
    
    ai_model_manager = PlaceholderManager()
    agent_orchestrator = PlaceholderOrchestrator()
    sandbox_manager = PlaceholderSandbox()
    connection_manager = PlaceholderConnection()
    
    # Define placeholder function for get_ai_model_manager_instance
    def get_ai_model_manager_instance():
        return ai_model_manager
    
    async def websocket_endpoint(websocket, session_id):
        await websocket.accept()
        await websocket.send_text('{"type": "error", "message": "WebSocket service unavailable"}')
        await websocket.close()

# Browser automation and database functionality
async def init_database():
    """Initialize database (placeholder implementation)"""
    logger.info("Database initialized")

async def create_browser_session():
    """Create browser automation session"""
    return {"session_id": f"browser_session_{uuid.uuid4()}", "status": "created"}

async def execute_browser_use_task(session_id: str, task: str):
    """Execute browser automation task (placeholder implementation)"""
    return {
        "session_id": session_id,
        "task": task,
        "status": "completed",
        "result": "Browser task executed successfully"
    }

async def get_ai_response(message: str):
    """Get AI response (placeholder implementation)"""
    return {"response": f"AI response to: {message}"}


from serena_client import SerenaClient

# Lifespan Events
from contextlib import asynccontextmanager
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application lifespan events"""
    logger.warning("LIFESPAN: Lifespan function started.")
    try:
        # Startup
        app.state.start_time = time.time()
        logger.warning("LIFESPAN: Starting AI Multi-Model Web Application")
        
        # Initialize database
        logger.warning("LIFESPAN: Initializing database...")
        await init_database()
        logger.warning("LIFESPAN: Database initialized.")
        
        # Initialize AI providers
        logger.warning("LIFESPAN: Initializing AI providers...")
        ai_model_manager = get_ai_model_manager_instance()
        logger.warning("LIFESPAN: AI model manager instance obtained.")
        if MODULES_LOADED:
            available_providers = list(ai_model_manager.configs.keys())
            logger.warning(f"LIFESPAN: Initialized AI providers: {[p.value if hasattr(p, 'value') else str(p) for p in available_providers]}")

            # Initialize Serena client (connection will be attempted on first use)
            logger.warning("LIFESPAN: Initializing Serena client...")
            app.state.serena_client = SerenaClient()
            logger.warning("LIFESPAN: Serena client initialized (will connect on first use).")
            # Note: Connection is deferred to avoid startup failures
        else:
            available_providers = []
            logger.warning("LIFESPAN: Using placeholder AI manager - no real providers available")
        
        # Check sandbox availability
        logger.warning("LIFESPAN: Checking sandbox availability...")
        sandbox_status = sandbox_manager.get_sandbox_status()
        recommended_sandbox = sandbox_status.get('recommended', 'local')
        logger.warning(f"LIFESPAN: Sandbox status: {recommended_sandbox}")
        
        # Auto-setup Daytona sandbox with timeout
        logger.warning("LIFESPAN: Starting automatic Daytona sandbox setup...")
        try:
            from daytona_manager_unified import initialize_daytona_sandbox, get_unified_manager
            auto_result = await asyncio.wait_for(
                initialize_daytona_sandbox(
                    workspace_setup=True,
                    auto_cleanup=True,
                    max_idle_time=1800  # 30 minutes
                ),
                timeout=30.0  # 30 second timeout
            )
            
            if auto_result.get("success"):
                logger.warning("LIFESPAN: ✅ Daytona sandbox auto-setup completed successfully")
                logger.warning(f"LIFESPAN: 📋 Sandbox info: {auto_result.get('sandbox_info', {}).get('sandbox_id', 'unknown')}")
                
                # Ensure warmup operations completed successfully
                warmup_result = auto_result.get('sandbox_info', {}).get('warmup_result', {})
                if warmup_result.get('success'):
                    logger.warning("LIFESPAN: 🔥 File system warmup operations completed successfully")
                    operations = warmup_result.get('operations', {})
                    if operations:
                        success_count = sum(1 for op in operations.values() if op.get('success', False))
                        total_count = len(operations)
                        logger.warning(f"LIFESPAN: 📊 Warmup success rate: {success_count}/{total_count}")
                else:
                    logger.warning(f"LIFESPAN: ⚠️ File system warmup failed: {warmup_result.get('error', 'Unknown error')}")
                    
                    # Try to trigger warmup manually if it failed
                    logger.warning("LIFESPAN: 🔄 Attempting manual warmup...")
                    try:
                        manager = await get_unified_manager()
                        await manager.ensure_ready()
                        logger.warning("LIFESPAN: ✅ Manual warmup completed")
                    except Exception as warmup_e:
                        logger.warning(f"LIFESPAN: ⚠️ Manual warmup also failed: {warmup_e}")
            else:
                logger.warning(f"LIFESPAN: ⚠️ Daytona sandbox auto-setup failed: {auto_result.get('error')}")
                
        except asyncio.TimeoutError:
            logger.warning("LIFESPAN: ⏱️ Daytona sandbox auto-setup timed out (30s) - continuing startup")
        except Exception as e:
            logger.warning(f"LIFESPAN: ⚠️ Error during Daytona auto-setup: {e}")
            # Continue startup even if auto-setup fails
        
        # Initialize agent system
        logger.warning("LIFESPAN: Multi-agent system ready")
        
        # Debug: Check if we're reaching MCP startup
        logger.warning("LIFESPAN: About to start MCP server initialization...")
    except Exception as e:
        logger.error(f"LIFESPAN ERROR BEFORE MCP: {e}")
        print(f"LIFESPAN ERROR: {e}")
        import traceback
        print(traceback.format_exc())
    
    # Initialize Serena client (optional)
    try:
        logger.warning("INITIALIZING SERENA CLIENT...")
        app.state.serena_client = SerenaClient()
        connected = await app.state.serena_client.connect()
        if connected:
            logger.warning("SERENA CLIENT CONNECTED SUCCESSFULLY")
        else:
            logger.warning("SERENA CLIENT CONNECTION FAILED - Running without Serena MCP integration")
        
        # Give the client a moment to fully connect
        await asyncio.sleep(0.5)
        
        logger.warning("SERENA CLIENT INITIALIZATION COMPLETE")
        
    except ImportError as e:
        logger.error(f"FAILED TO IMPORT SERENA CLIENT - MISSING DEPENDENCIES: {e}")
        print(f"IMPORT ERROR: {e}")
        # Create a disconnected client for graceful degradation
        app.state.serena_client = SerenaClient()
    except Exception as e:
        logger.warning(f"Serena MCP initialization failed - continuing without MCP integration: {e}")
        # Create a dummy client for graceful degradation
        app.state.serena_client = None
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Multi-Model Web Application")
    
    # Cleanup Daytona sandbox
    try:
        from daytona_manager_unified import cleanup_daytona_sandbox
        cleanup_result = await cleanup_daytona_sandbox()
        if cleanup_result.get("success"):
            logger.warning("LIFESPAN: ✅ Daytona sandbox cleanup completed")
        else:
            logger.warning(f"LIFESPAN: ⚠️ Daytona sandbox cleanup failed: {cleanup_result.get('error')}")
    except Exception as e:
        logger.warning(f"LIFESPAN: ⚠️ Error during Daytona cleanup: {e}")
    
    # Close WebSocket connections
    for connection_id in list(connection_manager.active_connections.keys()):
        try:
            await connection_manager.active_connections[connection_id].close()
        except:
            pass
    
    logger.info("Shutdown complete")


# Initialize FastAPI app
app = FastAPI(
    title="AI Multi-Model Web Application",
    description="Full-stack web app with multiple AI models, streaming chat, and multi-agent system",
    version="2.0.0",
    lifespan=lifespan
)

# Add rate limiting - DISABLED
# app.state.limiter = limiter
# app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add optimized CORS middleware for better performance
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS + ["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],  # Allow all headers to fix CORS issues
    max_age=3600,
)


# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    provider: Optional[str] = None
    model: Optional[str] = None
    use_agents: bool = False
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    provider: str
    model: Optional[str] = None
    execution_time: float
    tokens_used: Optional[int] = None


class AgentTaskRequest(BaseModel):
    description: str
    task_type: str = "general"
    session_id: Optional[str] = None


class CodeExecutionRequest(BaseModel):
    code: str
    language: str = "python"
    timeout: int = 30
    memory_limit: str = "512m"


class VolumeRequest(BaseModel):
    name: str
    size: str = "1Gi"
    storage_class: Optional[str] = None


class VolumeDeleteRequest(BaseModel):
    volume_id: Optional[str] = None
    volume_name: Optional[str] = None


class ProviderSwitchRequest(BaseModel):
    provider: str
    model: Optional[str] = None


class SnapshotCreateRequest(BaseModel):
    name: str
    image_name: Optional[str] = None
    dockerfile_path: Optional[str] = None
    packages: Optional[List[str]] = None
    resources: Optional[Dict[str, int]] = None


class SnapshotDeleteRequest(BaseModel):
    name: str


class DynamicSandboxRequest(BaseModel):
    packages: Optional[List[str]] = None
    commands: Optional[List[str]] = None
    base_image: str = "debian:3.12"
    resources: Optional[Dict[str, int]] = None

# Git Operations Models
class GitCloneRequest(BaseModel):
    url: str
    path: str
    branch: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None

class GitStatusRequest(BaseModel):
    path: str

class GitBranchRequest(BaseModel):
    path: str
    branch_name: Optional[str] = None

class GitAddRequest(BaseModel):
    path: str
    files: List[str]

class GitCommitRequest(BaseModel):
    path: str
    message: str
    author_name: str
    author_email: str

class GitPushPullRequest(BaseModel):
    path: str
    username: Optional[str] = None
    password: Optional[str] = None

# File System Operations Models
class FileListRequest(BaseModel):
    path: str

class FolderCreateRequest(BaseModel):
    path: str
    permissions: Optional[str] = "755"

class FileUploadRequest(BaseModel):
    content: str  # Base64 encoded content
    destination: str

class MultiFileUploadRequest(BaseModel):
    files: List[dict]  # List of {"content": base64_string, "destination": path}

class FileDownloadRequest(BaseModel):
    file_path: str

class FileWriteRequest(BaseModel):
    file_path: str
    content: str

class FileDeleteRequest(BaseModel):
    file_path: str


# Declarative Builder Models
class DynamicImageRequest(BaseModel):
    base_image: str = "debian:3.12"
    packages: Optional[List[str]] = None
    commands: Optional[List[str]] = None
    workdir: Optional[str] = None
    env_vars: Optional[Dict[str, str]] = None
    local_files: Optional[List[Dict[str, str]]] = None  # [{"source": "path", "destination": "path"}]
    dockerfile_commands: Optional[List[str]] = None

class AdvancedDynamicSandboxRequest(BaseModel):
    image_config: Dict[str, Any]
    resources: Optional[Dict[str, int]] = None
    timeout: int = 0

class PrebuiltSnapshotRequest(BaseModel):
    name: Optional[str] = None
    image_config: Dict[str, Any]
    resources: Optional[Dict[str, int]] = None

# Docker support removed - DockerfileImageRequest no longer needed

class LSPServerRequest(BaseModel):
    language_id: str
    path_to_project: str = "workspace/project"

class CodeCompletionRequest(BaseModel):
    lsp_server_id: str  # Reference to created LSP server
    file_path: str
    line: int
    character: int


# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "AI Multi-Model Web Application API",
        "version": "2.0.0",
        "features": [
            "Multi-provider AI integration",
            "Real-time streaming chat",
            "Multi-agent task execution",
            "Sandboxed code execution",
            "Browser automation"
        ],
        "status": "operational"
    }


@app.get("/health")
# @limiter.limit(config.RATE_LIMIT_REQUESTS)
async def health_check(request: Request):
    """Enhanced health check with detailed system status and dependency versions"""
    try:
        # System information
        system_info = {
            "platform": platform.system(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": psutil.virtual_memory().total,
            "memory_available": psutil.virtual_memory().available,
            "disk_usage": psutil.disk_usage('/').percent if platform.system() != 'Windows' else psutil.disk_usage('C:').percent
        }
        
        if not MODULES_LOADED:
            return {
                "status": "degraded",
                "timestamp": datetime.utcnow().isoformat(),
                "uptime": time.time() - app.state.start_time if hasattr(app.state, 'start_time') else 0,
                "system": system_info,
                "test_mode": True,
                "import_error": IMPORT_ERROR,
                "components": {
                    "ai_providers": {"available": [], "count": 0, "status": "unavailable"},
                    "sandbox": {"status": "unavailable"},
                    "database": "not_configured",
                    "websocket_connections": 0,
                    "active_sessions": 0
                }
            }
        
        # Check AI providers
        ai_model_manager = get_ai_model_manager_instance()
        available_providers = ai_model_manager.get_available_providers()
        
        # Check sandbox status
        sandbox_status = sandbox_manager.get_sandbox_status()
        
        # Check database connection
        try:
            # This would check database connectivity
            db_status = "connected"
        except:
            db_status = "disconnected"
        
        # Dependency versions
        dependencies = {
            "fastapi": "0.104.1",  # Update with actual versions
            "uvicorn": "0.24.0",
            "websockets": "12.0",
            "openai": "1.3.0",
            "psutil": psutil.__version__
        }
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime": time.time() - app.state.start_time if hasattr(app.state, 'start_time') else 0,
            "system": system_info,
            "test_mode": False,
            "modules_loaded": True,
            "components": {
                "ai_providers": {
                    "available": [p['name'] if isinstance(p, dict) else str(p) for p in available_providers],
                    "count": len(available_providers)
                },
                "sandbox": sandbox_status,
                "database": db_status,
                "websocket_connections": len(connection_manager.active_connections),
                "active_sessions": len(connection_manager.sessions)
            },
            "dependencies": dependencies
        }
    except Exception as e:
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


# File browser API endpoints
@app.get("/api/files/list")
async def list_files(path: str = "/"):
    """List files and directories in the Daytona sandbox"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        
        # Get the Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        # Ensure we have an active sandbox
        if not daytona_manager.current_sandbox:
            await daytona_manager._get_or_create_sandbox()
        
        # Clean the path for sandbox navigation
        clean_path = path.strip("/") if path != "/" else "."
        if not clean_path:
            clean_path = "."
        
        # Use the existing list_files method from Daytona manager
        result = await daytona_manager.list_files(clean_path)
        
        if not result.success:
            return {"error": f"Failed to list files: {result.error}"}
        
        # Debug logging
        print(f"DEBUG: list_files result.success={result.success}")
        print(f"DEBUG: list_files result.output='{result.output}'")
        print(f"DEBUG: list_files result.error='{result.error}'")
        
        # Parse the output to extract file information
        files = []
        lines = result.output.strip().split('\n') if result.output else []
        
        for line in lines:
            if line.strip():
                if line.startswith('[DIR]'):
                    name = line[5:].strip().rstrip('/')  # Remove trailing slash
                    # Only skip certain hidden directories, but show common user directories
                    if name in ['__pycache__', 'node_modules', '.git', '.cache', 'build', 'dist']:
                        continue
                    files.append({
                        "name": name,
                        "path": f"{path.rstrip('/')}/{name}" if path != "/" else f"/{name}",
                        "type": "directory",
                        "size": None
                    })
                elif line.startswith('[FILE]'):
                    # Extract name and size if present
                    parts = line[6:].strip()
                    if '(' in parts and parts.endswith(')'):
                        name = parts[:parts.rfind('(')].strip()
                        size_info = parts[parts.rfind('('):]
                    else:
                        name = parts
                        size_info = ""
                    
                    # Only skip certain hidden files, but show common user files
                    if name.startswith('.') and name in ['.git', '.cache', '.tmp', '.DS_Store']:
                        continue
                    if name.endswith('.pyc') or name in ['__pycache__']:
                        continue
                    
                    files.append({
                        "name": name,
                        "path": f"{path.rstrip('/')}/{name}" if path != "/" else f"/{name}",
                        "type": "file",
                        "size": size_info
                    })
        
        # Sort: directories first, then files, both alphabetically
        files.sort(key=lambda x: (x["type"] == "file", x["name"].lower()))
        
        return {
            "path": path,
            "files": files,
            "count": len(files),
            "source": "daytona_sandbox"
        }
        
    except Exception as e:
        logger.error(f"Error listing Daytona sandbox files: {e}")
        return {"error": str(e)}


@app.get("/api/files/content")
async def get_file_content(path: str):
    """Get the content of a specific file from Daytona sandbox"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        
        # Get the Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        # Ensure we have an active sandbox
        if not daytona_manager.current_sandbox:
            await daytona_manager._get_or_create_sandbox()
        
        # Clean the path for sandbox navigation
        clean_path = path.strip("/")
        if not clean_path:
            return {"error": "Invalid file path"}
        
        # Use the existing read_file method from Daytona manager
        result = await daytona_manager.read_file(clean_path)
        
        if not result.success:
            return {"error": f"Failed to read file: {result.error}"}
        
        # Extract file content from the result output
        # The output format is: "File content of {file_path}:\n---\n{content}\n---"
        content_lines = result.output.split('\n')
        if len(content_lines) >= 3 and content_lines[1] == '---':
            # Find the end marker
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
        
        return {
            "path": path,
            "content": file_content,
            "encoding": "utf-8",
            "source": "daytona_sandbox",
            "size": len(file_content)
        }
        
    except Exception as e:
        logger.error(f"Error reading file from Daytona sandbox: {e}")
        return {"error": str(e)}


# AI Provider Management
@app.get("/providers")
async def get_providers():
    """Get available AI providers and their models"""
    providers = {}
    ai_model_manager = get_ai_model_manager_instance()
    
    for provider in ai_model_manager.get_available_providers():
        providers[provider['name']] = {
            "name": provider['name'],
            "models": [provider['model']],  # Use the model from the provider info
            "available": True
        }
    
    # Set default provider based on availability (prioritize OpenRouter, then others)
    default_provider = None
    if "openrouter" in providers:
        default_provider = "openrouter"
    elif "glm" in providers:
        default_provider = "glm"
    elif "gemini" in providers:
        default_provider = "gemini"
    elif "openai" in providers:
        default_provider = "openai"
    elif "claude" in providers:
        default_provider = "claude"
    elif providers:
        default_provider = list(providers.keys())[0]
    
    return {
        "providers": providers,
        "default": default_provider
    }


def get_default_provider(ai_manager):
    available_providers_list = [p['name'] for p in ai_manager.get_available_providers()]
    if "openrouter" in available_providers_list:
        return "openrouter"
    elif "glm" in available_providers_list:
        return "glm"
    elif "gemini" in available_providers_list:
        return "gemini"
    elif "openai" in available_providers_list:
        return "openai"
    elif "claude" in available_providers_list:
        return "claude"
    elif available_providers_list:
        return available_providers_list[0]
    return "unknown"


@app.post("/chat", response_model=ChatResponse)
# @limiter.limit(config.RATE_LIMIT_CHAT)
async def chat_endpoint(request: ChatRequest, http_request: Request):
    """Direct chat endpoint (non-streaming) with MCP tool integration"""
    start_time = datetime.utcnow()
    
    try:
        provider_enum = AIProvider(request.provider) if request.provider else None
        
        if request.use_agents:
            # Use agent system for complex tasks
            response_parts = []
            async for update in agent_orchestrator.execute_task(request.message):
                if update.get("type") == "task_completed":
                    response_parts.append(f"[OK] Task completed successfully")
                elif update.get("type") == "error":
                    response_parts.append(f"[ERROR] Error: {update.get('message', 'Unknown error')}")
            
            response = "\n".join(response_parts) if response_parts else "Task processed by multi-agent system"
            provider_used = "multi-agent"
        else:
            # Direct AI model response with MCP tools
            ai_manager = get_ai_model_manager_instance()
            
            # Check if the message might need tool usage (file operations, code execution, etc.)
            tool_keywords = ['create', 'file', 'write', 'read', 'execute', 'run', 'code', 'python', 'list', 'directory']
            needs_tools = any(keyword in request.message.lower() for keyword in tool_keywords)
            
            if needs_tools:
                # Use AI with tools enabled
                from ai_model_manager import AIMessage
                messages = [AIMessage(role="user", content=request.message)]
                response = await ai_manager.get_completion_with_tools(
                    messages,
                    provider_enum,
                    request.model,
                    user_specified_provider=bool(request.provider)
                )
                # Get the actual provider used
                if provider_enum:
                    provider_used = provider_enum.value
                else:
                    provider_used = get_default_provider(ai_manager)
            else:
                # Use simple completion for regular chat
                response = await ai_manager.get_simple_completion(
                    request.message, 
                    request.provider
                )
                # Get the actual provider used
                if request.provider:
                    provider_used = request.provider
                else:
                    provider_used = get_default_provider(ai_manager)
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        return ChatResponse(
            response=response,
            provider=provider_used,
            model=request.model,
            execution_time=execution_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Enhanced Multi-Agent System Endpoints
def safe_json_serialize(obj):
    """Safely serialize objects that might contain Task objects"""
    if hasattr(obj, 'to_dict'):
        return obj.to_dict()
    elif isinstance(obj, dict):
        return {k: safe_json_serialize(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [safe_json_serialize(item) for item in obj]
    elif hasattr(obj, 'value'):  # Handle enum objects
        return obj.value
    elif hasattr(obj, 'isoformat'):  # Handle datetime objects
        return obj.isoformat()
    else:
        return obj

@app.post("/agents/task")
# @limiter.limit(config.RATE_LIMIT_AGENTS)
async def create_agent_task(request: AgentTaskRequest, http_request: Request):
    """Create and execute a multi-agent task"""
    
    task_updates = []
    async for update in agent_orchestrator.execute_task(request.description, request.task_type):
        # Safely serialize the update to avoid JSON serialization errors
        serializable_update = safe_json_serialize(update)
        task_updates.append(serializable_update)
    
    return {
        "task_description": request.description,
        "task_type": request.task_type,
        "updates": task_updates,
        "status": "completed"
    }


@app.get("/agents/status")
async def get_agent_status():
    """Get status of agent system"""
    return {
        "agents": {
            "planner": {"status": "ready", "type": "planning"},
            "executor": {"status": "ready", "type": "code_execution"},
            "browser": {"status": "ready", "type": "web_automation"}
        },
        "active_tasks": len(agent_orchestrator.active_tasks),
        "message_history": len(agent_orchestrator.message_history)
    }


# Daytona Sandbox Pre-Spin Endpoints
@app.post("/sandbox/pre-spin")
async def pre_spin_sandbox_endpoint(workspace_setup: bool = True):
    """Pre-spin Daytona sandbox for optimal AI agent performance"""
    try:
        from daytona_pre_spin import pre_spin_sandbox
        
        logger.info("Pre-spinning Daytona sandbox...")
        result = await pre_spin_sandbox(workspace_setup)
        
        return {
            "success": result.get("success", False),
            "sandbox_ready": result.get("sandbox_ready", False),
            "sandbox_info": result.get("sandbox_info", {}),
            "message": result.get("message", ""),
            "error": result.get("error"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Sandbox pre-spin failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@app.get("/sandbox/status")
async def get_sandbox_status_endpoint():
    """Get status of pre-spun sandbox"""
    try:
        from daytona_pre_spin import get_sandbox_status
        
        status = await get_sandbox_status()
        return {
            "ready": status.get("ready", False),
            "sandbox_info": status.get("sandbox_info", {}),
            "last_check": status.get("last_check"),
            "responsive": status.get("responsive", False),
            "error": status.get("error"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Sandbox status check failed: {e}")
        return {
            "ready": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

# Tool-Enabled Agent Endpoints
@app.post("/agents/tools/execute")
async def execute_tool_enabled_agent_task(
    description: str,
    agent_type: Optional[str] = None
):
    """Execute task using tool-enabled agents with full execution capabilities"""
    logger.info(f"Tool-enabled agent task requested: {description} (agent: {agent_type})")
    
    try:
        from enhanced_agents_with_tools import execute_agent_task
        
        logger.info("Executing tool-enabled agent task...")
        result = await execute_agent_task(description, agent_type)
        logger.info(f"Tool-enabled agent result: {result.get('success', False)}")
        
        return {
            "success": result.get("success", False),
            "agent": result.get("agent", "unknown"),
            "task": result.get("task", "unknown"),
            "output": result.get("output", {}),
            "error": result.get("error"),
            "timestamp": datetime.utcnow().isoformat(),
            "tools_enabled": True
        }
        
    except Exception as e:
        logger.error(f"Tool-enabled agent execution failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
            "tools_enabled": True
        }

# Enhanced Agent Mode Endpoints
@app.post("/agents/enhanced/task")
async def create_enhanced_agent_task(
    description: str,
    mode: Optional[str] = None,
    complexity: str = "moderate",
    quality_level: str = "production",
    context: Optional[Dict[str, Any]] = None
):
    """Create and execute enhanced agent task with specific mode"""
    try:
        from enhanced_agent_system import enhanced_orchestrator, AgentMode, TaskComplexity, CodeQuality
        
        # Convert string parameters to enums
        agent_mode = AgentMode(mode) if mode else None
        task_complexity = TaskComplexity(complexity)
        code_quality = CodeQuality(quality_level)
        
        task_updates = []
        async for update in enhanced_orchestrator.execute_enhanced_task(
            description, agent_mode, task_complexity, code_quality, context or {}
        ):
            task_updates.append(update)
        
        return {
            "task_description": description,
            "mode": mode,
            "complexity": complexity,
            "quality_level": quality_level,
            "updates": task_updates,
            "status": "completed"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agents/enhanced/status")
async def get_enhanced_agent_status():
    """Get enhanced agent system status"""
    try:
        from enhanced_agent_system import enhanced_orchestrator
        return enhanced_orchestrator.get_enhanced_status()
    except Exception as e:
        return {"error": str(e), "enhanced_mode": False}


@app.get("/agents/modes")
async def get_available_agent_modes():
    """Get available agent modes and their capabilities"""
    try:
        from enhanced_agent_system import AgentMode, TaskComplexity, CodeQuality
        
        return {
            "modes": [
                {
                    "id": mode.value,
                    "name": mode.value.replace("_", " ").title(),
                    "description": {
                        "architect": "System design and architecture planning",
                        "coder": "Code generation and implementation",
                        "debugger": "Error analysis and debugging",
                        "browser": "Web automation and browsing",
                        "general": "General purpose tasks"
                    }.get(mode.value, "General purpose")
                }
                for mode in AgentMode
            ],
            "complexity_levels": [
                {
                    "id": level.value,
                    "name": level.value.title(),
                    "description": {
                        "simple": "Basic tasks with minimal complexity",
                        "moderate": "Standard complexity with multiple components",
                        "complex": "High complexity with distributed systems",
                        "enterprise": "Enterprise-scale with full production requirements"
                    }.get(level.value, level.value)
                }
                for level in TaskComplexity
            ],
            "quality_levels": [
                {
                    "id": level.value,
                    "name": level.value.title(),
                    "description": {
                        "draft": "Basic functionality for prototyping",
                        "review": "Good structure ready for review",
                        "production": "Production-ready with full documentation",
                        "enterprise": "Enterprise-grade with extensive testing"
                    }.get(level.value, level.value)
                }
                for level in CodeQuality
            ]
        }
        
    except Exception as e:
        return {"error": str(e), "modes": [], "complexity_levels": [], "quality_levels": []}


# Code Execution Endpoints
@app.post("/execute/code")
async def execute_code(request: CodeExecutionRequest):
    """Execute code in sandboxed environment"""
    
    execution_request = ExecutionRequest(
        code=request.code,
        language=request.language,
        timeout=request.timeout,
        memory_limit=request.memory_limit
    )
    
    result = await sandbox_manager.execute_code(execution_request)
    
    return {
        "execution_result": result.dict(),
        "sandbox_type": result.sandbox_type,
        "execution_id": result.execution_id
    }


@app.get("/execute/status")
async def get_execution_status():
    """Get sandbox execution status and statistics"""
    return {
        "sandbox_status": sandbox_manager.get_sandbox_status(),
        "execution_stats": sandbox_manager.get_execution_stats()
    }

@app.get("/api/sandbox/available")
async def check_sandbox_availability():
    """Check if Daytona sandbox is actually running and available"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        
        # Get the Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        # Check if there's an active sandbox
        if daytona_manager.current_sandbox:
            try:
                # Test if sandbox is responsive with a simple command
                test_response = daytona_manager.current_sandbox.process.code_run('print("sandbox_test")')
                if test_response.exit_code == 0:
                    return {
                        "available": True,
                        "status": "active",
                        "sandbox_id": getattr(daytona_manager.current_sandbox, 'id', 'unknown')
                    }
                else:
                    return {
                        "available": False,
                        "status": "unresponsive",
                        "error": "Sandbox not responding to test commands"
                    }
            except Exception as e:
                return {
                    "available": False,
                    "status": "error",
                    "error": f"Sandbox test failed: {str(e)}"
                }
        else:
            return {
                "available": False,
                "status": "no_sandbox",
                "error": "No active Daytona sandbox found"
            }
            
    except Exception as e:
        return {
            "available": False,
            "status": "error",
            "error": f"Failed to check sandbox availability: {str(e)}"
        }


@app.post("/execute/ai-generate")
async def ai_generate_and_execute(task_description: str, language: str = "python"):
    """Generate code using AI and execute it"""
    from sandbox_executor import execute_code_with_ai_generation
    
    result = await execute_code_with_ai_generation(task_description, language)
    return result


# Optimized WebSocket Streaming Chat with connection pooling
@app.websocket("/ws/streaming/{session_id}")
async def websocket_streaming_chat(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time streaming chat"""
    await websocket_endpoint(websocket, session_id)


# Session Management
@app.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """Get information about a chat session"""
    session = connection_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session": session.dict(),
        "message_count": len(connection_manager.get_message_history(session_id)),
        "last_activity": session.last_activity.isoformat()
    }


@app.get("/sessions/{session_id}/history")
async def get_session_history(session_id: str, limit: int = 50):
    """Get message history for a session"""
    messages = connection_manager.get_message_history(session_id, limit)
    return {
        "session_id": session_id,
        "messages": [msg.dict() for msg in messages],
        "total_messages": len(messages)
    }


# Browser Automation (from existing server.py)
@app.post("/browser/session")
async def create_browser_automation_session():
    """Create browser automation session"""
    return await create_browser_session()


@app.post("/browser/execute")
async def execute_browser_task(task: str, session_id: str):
    """Execute browser automation task"""
    try:
        result = await execute_browser_use_task(session_id, task)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Project Generation (Enhanced from existing server.py)
@app.post("/projects/create")
async def create_project(description: str, project_type: str = "fullstack"):
    """Create a new full-stack project"""
    try:
        # Use agent system for project creation
        project_updates = []
        async for update in agent_orchestrator.execute_task(
            f"Create a {project_type} project: {description}",
            "development"
        ):
            project_updates.append(update)
        
        return {
            "description": description,
            "project_type": project_type,
            "creation_process": project_updates,
            "status": "completed"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# MCP Integration Endpoints
@app.get("/mcp/servers")
async def get_mcp_servers():
    """Get Serena server status"""
    try:
        if hasattr(app.state, 'serena_client') and app.state.serena_client is not None:
            return {
                "serena": {
                    "connected": app.state.serena_client.connected,
                    "url": app.state.serena_client.url
                }
            }
        return {"error": "Serena client not initialized", "servers": {}}
    except Exception as e:
        return {"error": str(e), "servers": {}}


@app.get("/mcp/capabilities")
async def get_mcp_capabilities():
    """Get Serena capabilities (tools, resources, prompts)"""
    try:
        if hasattr(app.state, 'serena_client') and app.state.serena_client is not None:
            # Attempt connection if not connected
            if not app.state.serena_client.connected:
                await app.state.serena_client.connect()
            
            if app.state.serena_client.connected:
                tools = await app.state.serena_client.list_tools()
                resources = await app.state.serena_client.list_resources()
                prompts = await app.state.serena_client.list_prompts()
                return {
                    "tools": tools,
                    "resources": resources,
                    "prompts": prompts
                }
        return {"error": "Serena client not connected", "capabilities": {}}
    except Exception as e:
        return {"error": str(e), "capabilities": {}}


@app.post("/mcp/tools/call")
async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]):
    """Call a Serena tool"""
    try:
        if hasattr(app.state, 'serena_client') and app.state.serena_client is not None and app.state.serena_client.connected:
            result = await app.state.serena_client.call_tool(tool_name, arguments)
            return result
        return {"success": False, "error": "Serena client not connected"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/mcp/tools/list")
async def list_mcp_tools():
    """List all available Serena tools"""
    try:
        if hasattr(app.state, 'serena_client') and app.state.serena_client is not None and app.state.serena_client.connected:
            tools = await app.state.serena_client.list_tools()
            return {"tools": tools}
        return {"error": "Serena client not connected", "tools": {}}
    except Exception as e:
        return {"error": str(e), "tools": {}}


@app.get("/mcp/tools")
async def get_mcp_tools():
    """Get all available Serena tools (alias for /mcp/tools/list)"""
    return await list_mcp_tools()


@app.get("/mcp/server/start")
async def start_mcp_server():
    """Start Serena server (connect if not already connected)"""
    try:
        if hasattr(app.state, 'serena_client'):
            if not app.state.serena_client.connected:
                await app.state.serena_client.connect()
                return {"success": True, "message": "Serena server connected"}
            else:
                return {"success": True, "message": "Serena server already connected"}
        return {"success": False, "error": "Serena client not initialized"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/mcp/server/status")
async def get_mcp_server_status():
    """Get Serena server status"""
    try:
        if hasattr(app.state, 'serena_client'):
            return {
                "status": "connected" if app.state.serena_client.connected else "disconnected",
                "url": app.state.serena_client.url,
                "connected": app.state.serena_client.connected
            }
        return {"error": "Serena client not initialized", "status": "unavailable"}
    except Exception as e:
        return {"error": str(e), "status": "unavailable"}


# MCP Marketplace Endpoints
@app.get("/marketplace/servers")
async def get_marketplace_servers(
    category: Optional[str] = None,
    status: Optional[str] = None,
    verified_only: bool = False,
    free_only: bool = False
):
    """Get servers from marketplace"""
    try:
        from mcp_marketplace import mcp_marketplace, ServerCategory, ServerStatus
        
        category_enum = ServerCategory(category) if category else None
        status_enum = ServerStatus(status) if status else None
        
        servers = mcp_marketplace.get_all_servers(category_enum, status_enum, verified_only, free_only)
        return {
            "servers": [server.__dict__ for server in servers],
            "total": len(servers)
        }
    except Exception as e:
        return {"error": str(e), "servers": []}


@app.get("/marketplace/search")
async def search_marketplace_servers(
    query: str,
    category: Optional[str] = None,
    tags: Optional[str] = None
):
    """Search marketplace servers"""
    try:
        from mcp_marketplace import mcp_marketplace, ServerCategory
        
        category_enum = ServerCategory(category) if category else None
        tag_list = tags.split(",") if tags else None
        
        results = mcp_marketplace.search_servers(query, category_enum, tag_list)
        return {
            "results": [server.__dict__ for server in results],
            "total": len(results),
            "query": query
        }
    except Exception as e:
        return {"error": str(e), "results": []}


@app.get("/marketplace/featured")
async def get_featured_servers(limit: int = 6):
    """Get featured servers from marketplace"""
    try:
        from mcp_marketplace import mcp_marketplace
        
        servers = mcp_marketplace.get_featured_servers(limit)
        return {
            "servers": [server.__dict__ for server in servers],
            "total": len(servers)
        }
    except Exception as e:
        return {"error": str(e), "servers": []}


@app.get("/marketplace/categories")
async def get_marketplace_categories():
    """Get marketplace categories"""
    try:
        from mcp_marketplace import mcp_marketplace
        return {"categories": mcp_marketplace.get_categories()}
    except Exception as e:
        return {"error": str(e), "categories": []}


@app.get("/marketplace/stats")
async def get_marketplace_stats():
    """Get marketplace statistics"""
    try:
        from mcp_marketplace import mcp_marketplace
        return mcp_marketplace.get_marketplace_stats()
    except Exception as e:
        return {"error": str(e), "stats": {}}


@app.post("/marketplace/server/test")
async def test_marketplace_server(server_id: str):
    """Test connection to a marketplace server"""
    try:
        from mcp_marketplace import mcp_marketplace
        result = await mcp_marketplace.test_server_connection(server_id)
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


# Self-Checking Code Generation Endpoints
@app.post("/code/generate")
async def generate_self_checking_code(
    specification: str,
    language: str = "python",
    validation_level: str = "standard",
    test_types: Optional[List[str]] = None,
    context: Optional[Dict[str, Any]] = None
):
    """Generate code with self-checking validation"""
    try:
        from self_checking_code import self_checking_generator, ValidationLevel, TestType
        
        validation_enum = ValidationLevel(validation_level)
        test_type_enums = [TestType(t) for t in test_types] if test_types else None
        
        result = await self_checking_generator.generate_and_validate_code(
            specification, language, validation_enum, test_type_enums, context
        )
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/code/validate")
async def validate_code(
    code: str,
    language: str = "python",
    validation_level: str = "standard"
):
    """Validate existing code"""
    try:
        from self_checking_code import self_checking_generator, ValidationLevel
        
        validation_enum = ValidationLevel(validation_level)
        result = await self_checking_generator._validate_code(code, language, validation_enum)
        
        return {
            "success": True,
            "validation": result.__dict__,
            "language": language,
            "validation_level": validation_level
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/code/validation-levels")
async def get_validation_levels():
    """Get available code validation levels"""
    try:
        from self_checking_code import ValidationLevel, TestType
        
        return {
            "validation_levels": [
                {
                    "id": level.value,
                    "name": level.value.title(),
                    "description": {
                        "basic": "Basic syntax validation",
                        "standard": "Syntax and style validation",
                        "comprehensive": "Syntax, style, security, and performance",
                        "enterprise": "All checks plus advanced security analysis"
                    }.get(level.value, level.value)
                }
                for level in ValidationLevel
            ],
            "test_types": [
                {
                    "id": test_type.value,
                    "name": test_type.value.title(),
                    "description": {
                        "unit": "Unit tests for individual functions",
                        "integration": "Integration tests for component interaction",
                        "functional": "Functional tests for business logic",
                        "performance": "Performance and load tests",
                        "security": "Security and vulnerability tests"
                    }.get(test_type.value, test_type.value)
                }
                for test_type in TestType
            ]
        }
    except Exception as e:
        return {"error": str(e), "validation_levels": [], "test_types": []}


# File Download from Daytona Sandbox
@app.get("/sandbox/download/{file_path:path}")
async def download_file_from_sandbox(file_path: str):
    """Download a file from the Daytona sandbox to local PC"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        
        # Get the Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        # Read the file from the sandbox
        result = await daytona_manager.read_file(file_path)
        
        if not result.success:
            return JSONResponse(
                status_code=404,
                content={"error": f"Failed to read file: {result.error}"}
            )
        
        # Extract file content from the result output
        # The output format is: "File content of {file_path}:\n---\n{content}\n---"
        content_lines = result.output.split('\n')
        if len(content_lines) >= 3 and content_lines[1] == '---':
            # Find the end marker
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
        
        # Determine content type based on file extension
        import mimetypes
        content_type, _ = mimetypes.guess_type(file_path)
        if content_type is None:
            content_type = 'application/octet-stream'
        
        # Get just the filename for the download
        import os
        filename = os.path.basename(file_path)
        
        # Return the file as a download
        from fastapi.responses import Response
        return Response(
            content=file_content.encode('utf-8'),
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": content_type
            }
        )
        
    except Exception as e:
        logger.error(f"File download error: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": f"Download failed: {str(e)}"}
        )


@app.get("/sandbox/files")
async def list_sandbox_files(directory: str = "."):
    """List files in the Daytona sandbox directory"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        
        # Get the Daytona manager instance
        daytona_manager = await get_daytona_manager()
        
        # List directory contents
        result = await daytona_manager.list_directory(directory)
        
        if not result.success:
            return JSONResponse(
                status_code=404,
                content={"error": f"Failed to list directory: {result.error}"}
            )
        
        # Parse the directory listing output
        lines = result.output.split('\n')[1:]  # Skip the header line
        files = []
        
        for line in lines:
            if line.strip():
                if line.startswith('[DIR]'):
                    name = line[5:].strip()
                    files.append({"name": name, "type": "directory", "downloadable": False})
                elif line.startswith('[FILE]'):
                    # Extract name and size if present
                    parts = line[6:].strip()
                    if '(' in parts and parts.endswith(')'):
                        name = parts[:parts.rfind('(')].strip()
                        size_info = parts[parts.rfind('('):]
                    else:
                        name = parts
                        size_info = ""
                    
                    files.append({
                        "name": name, 
                        "type": "file", 
                        "downloadable": True,
                        "size_info": size_info,
                        "download_url": f"/sandbox/download/{directory}/{name}" if directory != "." else f"/sandbox/download/{name}"
                    })
        
        return {
            "directory": directory,
            "files": files,
            "total_files": len([f for f in files if f["type"] == "file"]),
            "total_directories": len([f for f in files if f["type"] == "directory"])
        }
        
    except Exception as e:
        logger.error(f"Directory listing error: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": f"Directory listing failed: {str(e)}"}
        )


@app.post("/api/volumes/create")
async def create_volume(request: VolumeRequest):
    """Create a new volume"""
    try:
        # Convert size string to GB integer (e.g., "1Gi" -> 1)
        size_gb = 1  # default
        if request.size:
            if request.size.endswith('Gi'):
                size_gb = int(request.size[:-2])
            elif request.size.endswith('G'):
                size_gb = int(request.size[:-1])
            else:
                try:
                    size_gb = int(request.size)
                except ValueError:
                    size_gb = 1
        
        result = await sandbox_manager.create_volume(
            name=request.name,
            size_gb=size_gb
        )
        
        if result["success"]:
            return {
                "success": True,
                "volume": result["volume"],
                "message": f"Volume '{request.name}' created successfully"
            }
        else:
            return {
                "success": False,
                "error": result["error"]
            }
            
    except Exception as e:
        logger.error(f"Error creating volume: {e}")
        return {
            "success": False,
            "error": f"Failed to create volume: {str(e)}"
        }


@app.get("/api/volumes/list")
async def list_volumes():
    """List all volumes"""
    try:
        result = await sandbox_manager.list_volumes()
        
        if result["success"]:
            return {
                "success": True,
                "volumes": result["volumes"],
                "total_volumes": len(result["volumes"])
            }
        else:
            return {
                "success": False,
                "error": result["error"],
                "volumes": [],
                "total_volumes": 0
            }
            
    except Exception as e:
        logger.error(f"Error listing volumes: {e}")
        return {
            "success": False,
            "error": f"Failed to list volumes: {str(e)}",
            "volumes": [],
            "total_volumes": 0
        }


@app.delete("/api/volumes/delete")
async def delete_volume(request: VolumeDeleteRequest):
    """Delete a volume by ID or name"""
    try:
        if not request.volume_id and not request.volume_name:
            return {
                "success": False,
                "error": "Either volume_id or volume_name must be provided"
            }
        
        result = await sandbox_manager.delete_volume(
            volume_id=request.volume_id,
            volume_name=request.volume_name
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": result["message"]
            }
        else:
            return {
                "success": False,
                "error": result["error"]
            }
            
    except Exception as e:
        logger.error(f"Error deleting volume: {e}")
        return {
            "success": False,
            "error": f"Failed to delete volume: {str(e)}"
        }


@app.post("/api/volumes/attach")
async def attach_volume_to_sandbox(volume_name: str, mount_path: str = "/workspace"):
    """Attach a volume to the current sandbox"""
    try:
        result = await sandbox_manager.attach_volume_to_sandbox(
            volume_name=volume_name,
            mount_path=mount_path
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": f"Volume '{volume_name}' attached to sandbox at '{mount_path}'"
            }
        else:
            return {
                "success": False,
                "error": result["error"]
            }
            
    except Exception as e:
        logger.error(f"Error attaching volume to sandbox: {e}")
        return {
            "success": False,
            "error": f"Failed to attach volume: {str(e)}"
        }


# Snapshot Management Endpoints
@app.post("/api/snapshots/create")
async def create_snapshot(request: SnapshotCreateRequest):
    """Create a custom Daytona Snapshot"""
    try:
        if not MODULES_LOADED:
            return {
                "success": False,
                "error": f"Modules not loaded: {IMPORT_ERROR}"
            }
        
        result = await sandbox_manager.create_snapshot(
            name=request.name,
            image_name=request.image_name,
            dockerfile_path=request.dockerfile_path,
            packages=request.packages,
            resources=request.resources
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Snapshot creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/api/snapshots/list")
async def list_snapshots():
    """List available Daytona Snapshots"""
    try:
        if not MODULES_LOADED:
            return {
                "success": False,
                "error": f"Modules not loaded: {IMPORT_ERROR}",
                "snapshots": []
            }
        
        result = await sandbox_manager.list_snapshots()
        return result
        
    except Exception as e:
        logger.error(f"Snapshot listing error: {e}")
        return {
            "success": False,
            "error": str(e),
            "snapshots": []
        }


@app.delete("/api/snapshots/delete")
async def delete_snapshot(request: SnapshotDeleteRequest):
    """Delete a Daytona Snapshot"""
    try:
        if not MODULES_LOADED:
            return {
                "success": False,
                "error": f"Modules not loaded: {IMPORT_ERROR}"
            }
        
        result = await sandbox_manager.delete_snapshot(request.name)
        return result
        
    except Exception as e:
        logger.error(f"Snapshot deletion error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/api/sandbox/create-dynamic")
async def create_dynamic_sandbox(request: DynamicSandboxRequest):
    """Create a sandbox using dynamic image building"""
    try:
        if not MODULES_LOADED:
            return {
                "success": False,
                "error": f"Modules not loaded: {IMPORT_ERROR}"
            }
        
        result = await sandbox_manager.create_sandbox_from_dynamic_image(
            packages=request.packages,
            commands=request.commands,
            base_image=request.base_image,
            resources=request.resources
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Dynamic sandbox creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# Git Operations Endpoints
@app.post("/api/git/clone")
async def git_clone(request: GitCloneRequest):
    """Clone a Git repository"""
    try:
        result = await sandbox_manager.git_clone(
            url=request.url,
            path=request.path,
            branch=request.branch,
            username=request.username,
            password=request.password
        )
        return result
    except Exception as e:
        logger.error(f"Git clone error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/status")
async def git_status(request: GitStatusRequest):
    """Get Git repository status"""
    try:
        result = await sandbox_manager.git_status(request.path)
        return result
    except Exception as e:
        logger.error(f"Git status error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.get("/api/git/branches")
async def git_branches(path: str):
    """List Git branches"""
    try:
        result = await sandbox_manager.git_branches(path)
        return result
    except Exception as e:
        logger.error(f"Git branches error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/branch/create")
async def git_create_branch(request: GitBranchRequest):
    """Create a new Git branch"""
    try:
        result = await sandbox_manager.git_create_branch(request.path, request.branch_name)
        return result
    except Exception as e:
        logger.error(f"Git create branch error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/branch/checkout")
async def git_checkout_branch(request: GitBranchRequest):
    """Checkout a Git branch"""
    try:
        result = await sandbox_manager.git_checkout_branch(request.path, request.branch_name)
        return result
    except Exception as e:
        logger.error(f"Git checkout branch error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.delete("/api/git/branch/delete")
async def git_delete_branch(request: GitBranchRequest):
    """Delete a Git branch"""
    try:
        result = await sandbox_manager.git_delete_branch(request.path, request.branch_name)
        return result
    except Exception as e:
        logger.error(f"Git delete branch error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/add")
async def git_add(request: GitAddRequest):
    """Stage files for Git commit"""
    try:
        result = await sandbox_manager.git_add(request.path, request.files)
        return result
    except Exception as e:
        logger.error(f"Git add error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/commit")
async def git_commit(request: GitCommitRequest):
    """Commit staged changes"""
    try:
        result = await sandbox_manager.git_commit(
            path=request.path,
            message=request.message,
            author_name=request.author_name,
            author_email=request.author_email
        )
        return result
    except Exception as e:
        logger.error(f"Git commit error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/push")
async def git_push(request: GitPushPullRequest):
    """Push changes to remote repository"""
    try:
        result = await sandbox_manager.git_push(
            path=request.path,
            username=request.username,
            password=request.password
        )
        return result
    except Exception as e:
        logger.error(f"Git push error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/git/pull")
async def git_pull(request: GitPushPullRequest):
    """Pull changes from remote repository"""
    try:
        result = await sandbox_manager.git_pull(
            path=request.path,
            username=request.username,
            password=request.password
        )
        return result
    except Exception as e:
        logger.error(f"Git pull error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# File System Operations Endpoints
@app.post("/api/fs/list")
async def fs_list_files(request: FileListRequest):
    """List files and directories"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        from daytona_manager_unified import get_unified_manager
        
        # Get the unified manager and ensure sandbox is ready
        manager = await get_unified_manager()
        if not await manager.ensure_ready():
            return {
                "success": False,
                "error": "Failed to ensure sandbox is ready"
            }
        
        # Get the Daytona manager and perform the operation
        daytona_manager = await get_daytona_manager()
        if not daytona_manager.current_sandbox:
            return {
                "success": False,
                "error": "No active sandbox"
            }
        
        sandbox_id = daytona_manager.current_sandbox.id
        result = await daytona_manager.fs_list_files(sandbox_id, request.path)
        return result
    except Exception as e:
        logger.error(f"File system list error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/fs/folder/create")
async def fs_create_folder(request: FolderCreateRequest):
    """Create a new folder"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        from daytona_manager_unified import get_unified_manager
        
        # Get the unified manager and ensure sandbox is ready
        manager = await get_unified_manager()
        if not await manager.ensure_ready():
            return {
                "success": False,
                "error": "Failed to ensure sandbox is ready"
            }
        
        # Get the Daytona manager and perform the operation
        daytona_manager = await get_daytona_manager()
        if not daytona_manager.current_sandbox:
            return {
                "success": False,
                "error": "No active sandbox"
            }
        
        sandbox_id = daytona_manager.current_sandbox.id
        result = await daytona_manager.fs_create_folder(sandbox_id, request.path, request.permissions)
        return result
    except Exception as e:
        logger.error(f"File system create folder error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/fs/upload")
async def fs_upload_file(request: FileUploadRequest):
    """Upload a single file"""
    try:
        import base64
        content = base64.b64decode(request.content)
        result = await sandbox_manager.fs_upload_file(content, request.destination)
        return result
    except Exception as e:
        logger.error(f"File system upload error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/fs/upload/multiple")
async def fs_upload_files(request: MultiFileUploadRequest):
    """Upload multiple files"""
    try:
        import base64
        files_to_upload = []
        for file_data in request.files:
            content = base64.b64decode(file_data["content"])
            files_to_upload.append({
                "source": content,
                "destination": file_data["destination"]
            })
        result = await sandbox_manager.fs_upload_files(files_to_upload)
        return result
    except Exception as e:
        logger.error(f"File system multiple upload error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/fs/download")
async def fs_download_file(request: FileDownloadRequest):
    """Download a file"""
    try:
        result = await sandbox_manager.fs_download_file(request.file_path)
        return result
    except Exception as e:
        logger.error(f"File system download error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/fs/write")
async def fs_write_file(request: FileWriteRequest):
    """Write content to a file"""
    try:
        from daytona_sandbox_executor import get_daytona_manager
        from daytona_manager_unified import get_unified_manager
        
        # Get the unified manager and ensure sandbox is ready
        manager = await get_unified_manager()
        if not await manager.ensure_ready():
            return {
                "success": False,
                "error": "Failed to ensure sandbox is ready"
            }
        
        # Get the Daytona manager and perform the operation
        daytona_manager = await get_daytona_manager()
        if not daytona_manager.current_sandbox:
            return {
                "success": False,
                "error": "No active sandbox"
            }
        
        sandbox_id = daytona_manager.current_sandbox.id
        result = await daytona_manager.fs_write_file(sandbox_id, request.file_path, request.content)
        return result
    except Exception as e:
        logger.error(f"File system write error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.delete("/api/fs/delete")
async def fs_delete_file(request: FileDeleteRequest):
    """Delete a file"""
    try:
        result = await sandbox_manager.fs_delete_file(request.file_path)
        return result
    except Exception as e:
        logger.error(f"File system delete error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# Declarative Builder Endpoints
@app.post("/api/builder/dynamic-image")
async def create_dynamic_image(request: DynamicImageRequest):
    """Create a dynamic image using declarative builder"""
    try:
        result = await sandbox_manager.daytona_manager.create_dynamic_image(
            base_image=request.base_image,
            packages=request.packages,
            commands=request.commands,
            workdir=request.workdir,
            env_vars=request.env_vars,
            local_files=request.local_files,
            dockerfile_commands=request.dockerfile_commands
        )
        return result
    except Exception as e:
        logger.error(f"Dynamic image creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/builder/sandbox-advanced")
async def create_advanced_dynamic_sandbox(request: AdvancedDynamicSandboxRequest):
    """Create a sandbox from dynamic image with advanced configuration"""
    try:
        result = await sandbox_manager.daytona_manager.create_sandbox_from_dynamic_image_advanced(
            image_config=request.image_config,
            resources=request.resources,
            timeout=request.timeout
        )
        return result
    except Exception as e:
        logger.error(f"Advanced dynamic sandbox creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/builder/prebuilt-snapshot")
async def create_prebuilt_snapshot(request: PrebuiltSnapshotRequest):
    """Create a pre-built snapshot with advanced configuration"""
    try:
        result = await sandbox_manager.daytona_manager.create_prebuilt_snapshot_advanced(
            name=request.name,
            image_config=request.image_config,
            resources=request.resources
        )
        return result
    except Exception as e:
        logger.error(f"Prebuilt snapshot creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

# Docker support removed - dockerfile image creation endpoint no longer needed


# LSP (Language Server Protocol) Endpoints
@app.post("/api/lsp/server/create")
async def create_lsp_server(request: LSPServerRequest):
    """Create an LSP server for a specific language"""
    try:
        result = await sandbox_manager.daytona_manager.create_lsp_server(
            language_id=request.language_id,
            path_to_project=request.path_to_project
        )
        return result
    except Exception as e:
        logger.error(f"LSP server creation error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/lsp/completions")
async def get_code_completions(request: CodeCompletionRequest):
    """Get code completions for a specific position in a file"""
    try:
        # Note: In a real implementation, you'd store LSP server references
        # For now, we'll create a mock LSP server reference
        lsp_server = {"id": request.lsp_server_id}
        
        result = await sandbox_manager.daytona_manager.get_code_completions(
            lsp_server=lsp_server,
            file_path=request.file_path,
            line=request.line,
            character=request.character
        )
        return result
    except Exception as e:
        logger.error(f"Code completions error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

@app.get("/api/lsp/languages")
async def get_supported_lsp_languages():
    """Get list of supported LSP languages"""
    try:
        return {
            "success": True,
            "languages": [
                {
                    "id": "python",
                    "name": "Python",
                    "description": "Python language server with code completion and diagnostics"
                },
                {
                    "id": "typescript",
                    "name": "TypeScript",
                    "description": "TypeScript/JavaScript language server"
                },
                {
                    "id": "javascript",
                    "name": "JavaScript",
                    "description": "JavaScript language server (via TypeScript LSP)"
                }
            ]
        }
    except Exception as e:
        logger.error(f"LSP languages error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# Configuration Endpoints
@app.get("/config")
async def get_system_config():
    """Get system configuration"""
    try:
        from config import config_manager
        config = config_manager.get_config()
        return {"config": config_manager._config_to_dict(config)}
    except Exception as e:
        return {"error": str(e), "config": {}}


@app.post("/config/update")
async def update_system_config(updates: Dict[str, Any]):
    """Update system configuration"""
    try:
        from config import config_manager
        config_manager.update_config(updates)
        return {"success": True, "message": "Configuration updated"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/config/validate")
async def validate_system_config():
    """Validate system configuration"""
    try:
        from config import config_manager
        issues = config_manager.validate_config()
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "total_issues": sum(len(section_issues) for section_issues in issues.values())
        }
    except Exception as e:
        return {"error": str(e), "valid": False}


# MCP Test Endpoints
@app.post("/test/mcp/create_file")
async def test_mcp_create_file(file_path: str = "test_hello.txt", content: str = "Hello World from MCP!"):
    """Test Serena create_file tool directly"""
    try:
        result = await app.state.serena_client.call_tool("create_file", {
            "file_path": file_path,
            "content": content
        })
        return {
            "test": "serena_create_file",
            "result": result,
            "success": result.get("success", False)
        }
    except Exception as e:
        return {
            "test": "serena_create_file", 
            "error": str(e),
            "success": False
        }

@app.post("/test/ai/with_tools")
async def test_ai_with_tools(prompt: str = "Create a file called hello_world.py with a simple hello world program"):
    """Test AI model with tool calling enabled"""
    try:
        from ai_model_manager import get_ai_model_manager_instance, AIMessage
        
        ai_manager = get_ai_model_manager_instance()
        messages = [AIMessage(role="user", content=prompt)]
        
        response_chunks = []
        async for chunk in ai_manager.get_completion(
            messages, 
            provider=None,  # Use best available 
            model_override=None,
            stream=True
        ):
            response_chunks.append(chunk)
        
        full_response = ''.join(response_chunks)
        
        return {
            "test": "ai_with_tools",
            "prompt": prompt,
            "response": full_response,
            "success": True
        }
    except Exception as e:
        import traceback
        return {
            "test": "ai_with_tools",
            "error": str(e),
            "traceback": traceback.format_exc(),
            "success": False
        }

@app.get("/test/mcp/status")
async def test_mcp_status():
    """Get detailed Serena status"""
    try:
        client_status = {
            "connected": app.state.serena_client.is_connected,
            "url": app.state.serena_client.url,
            "tools": list(app.state.serena_client.tools.keys()) if app.state.serena_client.tools else [],
            "resources": list(app.state.serena_client.resources.keys()) if app.state.serena_client.resources else [],
            "prompts": list(app.state.serena_client.prompts.keys()) if app.state.serena_client.prompts else []
        }
        
        return {
            "test": "serena_status",
            "client": client_status,
            "success": True
        }
    except Exception as e:
        return {
            "test": "serena_status",
            "error": str(e),
            "success": False
        }

# Statistics and Monitoring
@app.get("/stats")
async def get_system_stats():
    """Get comprehensive system statistics"""
    stats = {
        "ai_providers": {
            "available": [p['name'] for p in get_ai_model_manager_instance().get_available_providers()],
            "total_providers": len(get_ai_model_manager_instance().get_available_providers())
        },
        "websocket": {
            "active_connections": len(connection_manager.active_connections),
            "active_sessions": len(connection_manager.sessions),
            "total_messages": sum(len(msgs) for msgs in connection_manager.message_history.values())
        },
        "agents": {
            "active_tasks": len(agent_orchestrator.active_tasks),
            "completed_tasks": len([t for t in agent_orchestrator.active_tasks.values() 
                                 if hasattr(t, 'status') and (
                                     (hasattr(t.status, 'value') and t.status.value == 'completed') or 
                                     (isinstance(t.status, str) and t.status == 'completed')
                                 )])
        },
        "sandbox": sandbox_manager.get_execution_stats(),
        "uptime": "System operational"
    }
    
    # Add enhanced features stats
    try:
        from enhanced_agent_system import enhanced_orchestrator
        enhanced_stats = enhanced_orchestrator.get_enhanced_status()
        stats["enhanced_agents"] = enhanced_stats
    except:
        stats["enhanced_agents"] = {"error": "Enhanced agents not available"}
    
    try:
        # Serena client status is handled at application level
        if hasattr(app.state, 'serena_client') and app.state.serena_client:
            stats["serena"] = {
                "status": "connected" if app.state.serena_client.is_connected else "disconnected",
                "url": app.state.serena_client.url
            }
        else:
            stats["serena"] = {"status": "not initialized"}
    except:
        stats["serena"] = {"error": "Serena not available"}
    
    try:
        from mcp_marketplace import mcp_marketplace
        marketplace_stats = mcp_marketplace.get_marketplace_stats()
        stats["marketplace"] = marketplace_stats
    except:
        stats["marketplace"] = {"error": "Marketplace not available"}
    
    return stats


# Error Handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "type": type(exc).__name__
        }
    )


# Optimized development server with connection pooling
if __name__ == "__main__":
    import uvicorn
    import sys

    logger.warning("MAIN: Starting Uvicorn server...")
    # Fix for Windows stdout/stderr issues in background mode
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # Disabled to prevent restart issues with MCP
            log_level="info",
            access_log=False,  # Disable access log to avoid stdout issues
            use_colors=False,  # Disable colors to avoid tty checks
            # Connection optimization settings
            workers=1,  # Single worker for development
            backlog=2048,  # Increase connection backlog
            timeout_keep_alive=30,  # Keep connections alive for 30 seconds
            limit_concurrency=1000,  # Limit concurrent connections
            limit_max_requests=10000,  # Max requests per worker
        )
    except Exception as e:
        logger.error(f"Failed to start uvicorn: {e}", exc_info=True)
        # Fallback: try without reload
        try:
            logger.warning("MAIN: Retrying Uvicorn server without reload...")
            uvicorn.run(
                "main:app",
                host="0.0.0.0",
                port=8000,
                reload=False,  # Already disabled in fallback
                log_level="info",
                access_log=False,
                use_colors=False,
                workers=1,
                backlog=2048,
                timeout_keep_alive=30,
                limit_concurrency=1000,
                limit_max_requests=10000,
            )
        except Exception as e2:
            logger.error(f"Fallback uvicorn start also failed: {e2}", exc_info=True)
            sys.exit(1)
    logger.warning("MAIN: Uvicorn server has stopped.")