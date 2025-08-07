"""
Unified AI Model Manager for Multiple Providers
Supports OpenAI, Claude, OpenRouter with streaming capabilities
"""

import os
import asyncio
import json
import logging
import time
from typing import Dict, Any, Optional, AsyncGenerator, List, Callable
from enum import Enum
from functools import wraps
from collections import defaultdict
from datetime import datetime
import httpx
from openai import AsyncOpenAI
from pydantic import BaseModel

# Import Daytona sandbox manager only
DAYTONA_AVAILABLE = False
get_daytona_sandbox_manager = None
ExecutionRequest = None

try:
    from daytona_sandbox_executor import get_daytona_sandbox_manager, ExecutionRequest as DaytonaExecutionRequest
    DAYTONA_AVAILABLE = True
    ExecutionRequest = DaytonaExecutionRequest
    print("[OK] Daytona sandbox manager imported successfully")
except ImportError as e:
    print(f"[ERROR] Warning: Daytona sandbox import failed: {e}")
    DAYTONA_AVAILABLE = False

if not DAYTONA_AVAILABLE:
    print("[WARNING] Daytona sandbox not available - using fallback implementations")
    # Create a dummy ExecutionRequest class to prevent import errors
    class ExecutionRequest:
        def __init__(self, code="", language="python", timeout=30):
            self.code = code
            self.language = language
            self.timeout = timeout

# Set up comprehensive logging for debugging
logger = logging.getLogger("ai_model_manager")
if not logger.hasHandlers():
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

# Response caching for improved performance
class ResponseCache:
    def __init__(self, max_size: int = 100, ttl_seconds: int = 300):
        self.cache = {}
        self.timestamps = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
    
    def _generate_key(self, messages: List[Dict], provider: str, model: str) -> str:
        """Generate cache key from messages and model info"""
        content = json.dumps([msg.get('content', '') for msg in messages], sort_keys=True)
        return f"{provider}:{model}:{hash(content)}"
    
    def get(self, key: str) -> Optional[str]:
        """Get cached response if valid"""
        if key in self.cache:
            if time.time() - self.timestamps[key] < self.ttl_seconds:
                return self.cache[key]
            else:
                # Remove expired entry
                del self.cache[key]
                del self.timestamps[key]
        return None
    
    def set(self, key: str, value: str):
        """Cache response with TTL"""
        # Remove oldest entries if cache is full
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.timestamps.keys(), key=lambda k: self.timestamps[k])
            del self.cache[oldest_key]
            del self.timestamps[oldest_key]
        
        self.cache[key] = value
        self.timestamps[key] = time.time()

# Global cache instance
response_cache = ResponseCache()

# Provider health monitoring
class ProviderHealthMonitor:
    def __init__(self):
        self.health_stats = defaultdict(lambda: {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_response_time': 0,
            'last_error': None,
            'last_success': None
        })
    
    def record_request(self, provider: str, success: bool, response_time: float, error: str = None):
        """Record request statistics"""
        stats = self.health_stats[provider]
        stats['total_requests'] += 1
        
        if success:
            stats['successful_requests'] += 1
            stats['last_success'] = time.time()
        else:
            stats['failed_requests'] += 1
            stats['last_error'] = error
        
        # Update average response time
        current_avg = stats['avg_response_time']
        total = stats['total_requests']
        stats['avg_response_time'] = ((current_avg * (total - 1)) + response_time) / total
    
    def get_health_score(self, provider: str) -> float:
        """Get health score (0-1) for a provider"""
        stats = self.health_stats[provider]
        if stats['total_requests'] == 0:
            return 1.0
        
        success_rate = stats['successful_requests'] / stats['total_requests']
        # Penalize slow responses (>5 seconds)
        speed_factor = max(0.1, min(1.0, 5.0 / max(0.1, stats['avg_response_time'])))
        
        return success_rate * speed_factor
    
    def get_best_provider(self, available_providers: List[str]) -> str:
        """Get the best performing provider"""
        if not available_providers:
            raise ValueError("No providers available")
        
        return max(available_providers, key=self.get_health_score)

# Global health monitor
health_monitor = ProviderHealthMonitor()

# Load environment variables
from dotenv import load_dotenv
# Load .env from parent directory (project root)
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))


class AIProvider(Enum):
    OPENAI = "openai"
    CLAUDE = "claude"
    OPENROUTER = "openrouter"
    GEMINI = "gemini"
    GLM = "glm"


class AIModelConfig(BaseModel):
    provider: AIProvider
    model_name: str
    api_key: str
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4000
    stream: bool = True
    enable_tools: bool = True


class AIMessage(BaseModel):
    role: str  # "system", "user", "assistant"
    content: str


# Import dynamic file tools
try:
    from dynamic_file_manager import DYNAMIC_FILE_TOOLS
except ImportError:
    DYNAMIC_FILE_TOOLS = []

# Define basic file system tools with proper OpenAI function calling schema
BASIC_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Create a new file with the specified content in the sandboxed workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path where the file should be created (relative to workspace)"
                    },
                    "content": {
                        "type": "string", 
                        "description": "The content to write to the file"
                    }
                },
                "required": ["file_path", "content"],
                "additionalProperties": False
            },
            "strict": True
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file from the sandboxed workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path of the file to read (relative to workspace)"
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
            "name": "list_directory",
            "description": "List the contents of a directory in the sandboxed workspace",
            "parameters": {
                "type": "object", 
                "properties": {
                    "directory_path": {
                        "type": "string",
                        "description": "The path of the directory to list (relative to workspace, use '.' for current)"
                    }
                },
                "required": ["directory_path"],
                "additionalProperties": False
            },
            "strict": True
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_python",
            "description": "Execute Python code and return the result in the sandboxed environment",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to execute"
                    }
                },
                "required": ["code"],
                "additionalProperties": False
            },
            "strict": True
        }
    }
]

# Combine basic tools with dynamic file tools
BASIC_TOOLS.extend(DYNAMIC_FILE_TOOLS)

# Dynamic tool registry
class ToolRegistry:
    def __init__(self):
        self.tools = []
        self.tool_handlers = {}
        self._register_basic_tools()
    
    def _register_basic_tools(self):
        """Register basic file system tools"""
        self.tools = BASIC_TOOLS.copy()
        # Tool handlers will be registered by the AIModelManager
    
    def register_tool(self, tool_definition: Dict, handler: Callable):
        """Register a new tool with its handler"""
        self.tools.append(tool_definition)
        tool_name = tool_definition.get('function', {}).get('name')
        if tool_name:
            self.tool_handlers[tool_name] = handler
            logger.info(f"Registered tool: {tool_name}")
    
    def get_tools(self) -> List[Dict]:
        """Get all registered tools"""
        return self.tools
    
    def get_handler(self, tool_name: str) -> Optional[Callable]:
        """Get handler for a specific tool"""
        return self.tool_handlers.get(tool_name)

# Global tool registry
tool_registry = ToolRegistry()


class AIResponse(BaseModel):
    content: str
    provider: AIProvider
    model: str
    usage: Optional[Dict[str, Any]] = None
    finish_reason: Optional[str] = None


class AIModelManager:
    """Unified interface for multiple AI providers with streaming support"""
    
    def __init__(self):
        self.clients = {}
        self.configs = {}
        self.fallback_chains = {
            AIProvider.OPENAI: [AIProvider.CLAUDE, AIProvider.GEMINI],
            AIProvider.CLAUDE: [AIProvider.OPENAI, AIProvider.GEMINI],
            AIProvider.OPENROUTER: [AIProvider.OPENAI, AIProvider.CLAUDE],
            AIProvider.GEMINI: [AIProvider.OPENAI, AIProvider.CLAUDE],
            AIProvider.GLM: [AIProvider.OPENAI, AIProvider.CLAUDE]
        }
        self._initialize_providers()
        self._register_tool_handlers()
        self.integrate_mcp_tools()
    
    def _initialize_providers(self):
        """Initialize all available AI providers"""
        # OpenAI
        if os.getenv("OPENAI_API_KEY"):
            self.add_provider(
                AIProvider.OPENAI,
                AIModelConfig(
                    provider=AIProvider.OPENAI,
                    model_name="gpt-4o",
                    api_key=os.getenv("OPENAI_API_KEY"),
                    base_url="https://api.openai.com/v1"
                )
            )
        
        # Claude (Anthropic)
        if os.getenv("ANTHROPIC_API_KEY"):
            self.add_provider(
                AIProvider.CLAUDE,
                AIModelConfig(
                    provider=AIProvider.CLAUDE,
                    model_name="claude-3-5-sonnet-20241022",
                    api_key=os.getenv("ANTHROPIC_API_KEY"),
                    base_url="https://api.anthropic.com"
                )
            )
        
        # OpenRouter
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        logger.info(f"[INFO] AI Model Manager - OpenRouter key check: {'SET' if openrouter_key else 'NOT SET'}")
        if openrouter_key:
            logger.info(f"[OK] Adding OpenRouter provider with key: {openrouter_key[:20]}...{openrouter_key[-20:]}")
            self.add_provider(
                AIProvider.OPENROUTER,
                AIModelConfig(
                    provider=AIProvider.OPENROUTER,
                    model_name="openrouter/horizon-beta",  # Free Horizon Beta model
                    api_key=openrouter_key,
                    base_url="https://openrouter.ai/api/v1"
                )
            )
        else:
            logger.error("[ERROR] OpenRouter API key not found in environment")
        
        # Google Gemini
        if os.getenv("GOOGLE_API_KEY"):
            self.add_provider(
                AIProvider.GEMINI,
                AIModelConfig(
                    provider=AIProvider.GEMINI,
                    model_name="gemini-2.5-flash",
                    api_key=os.getenv("GOOGLE_API_KEY"),
                    base_url="https://generativelanguage.googleapis.com/v1beta"
                )
            )
        
        # GLM (ZhipuAI)
        glm_api_key = os.getenv("GLM_API_KEY") or "d19a7e6dfa8449deb00e6385ef83e961.8CUw7FYZuRLO1QHk"
        if glm_api_key:
            self.add_provider(
                AIProvider.GLM,
                AIModelConfig(
                    provider=AIProvider.GLM,
                    model_name="glm-4-plus",
                    api_key=glm_api_key,
                    base_url="https://open.bigmodel.cn/api/paas/v4"
                )
            )
            logger.info(f"[OK] GLM provider enabled with API key: {glm_api_key[:20]}...")
        else:
            logger.error("[ERROR] GLM API key not found")
    
    def _register_tool_handlers(self):
        """Register handlers for basic tools"""
        tool_registry.tool_handlers.update({
            'create_file': self._handle_create_file,
            'read_file': self._handle_read_file,
            'list_directory': self._handle_list_directory,
            'execute_python': self._handle_execute_python
        })
    
    def add_provider(self, provider: AIProvider, config: AIModelConfig):
        """Add or update a provider configuration"""
        self.configs[provider] = config
        
        if provider == AIProvider.OPENROUTER:
            # OpenRouter requires specific headers
            self.clients[provider] = AsyncOpenAI(
                api_key=config.api_key,
                base_url=config.base_url,
                default_headers={
                    "HTTP-Referer": "https://localhost:8000",
                    "X-Title": "Enhanced AI Agent System"
                }
            )
        elif provider in [AIProvider.OPENAI, AIProvider.GLM]:
            self.clients[provider] = AsyncOpenAI(
                api_key=config.api_key,
                base_url=config.base_url
            )
        elif provider == AIProvider.CLAUDE:
            # Claude client will be handled separately
            self.clients[provider] = None
        elif provider == AIProvider.GEMINI:
            # For Gemini, use OpenAI-compatible interface via base_url
            self.clients[provider] = AsyncOpenAI(
                api_key=config.api_key,
                base_url=config.base_url
            )
        
        logger.info(f"Added provider: {provider.value}")
    
    def register_custom_tool(self, tool_definition: Dict, handler: Callable):
        """Register a custom tool with the AI model manager"""
        tool_registry.register_tool(tool_definition, handler)
    
    def integrate_mcp_tools(self):
        """Integrate Serena tools into the AI model manager's tool registry"""
        try:
            # Serena tool integration is now handled at the application level
            # Tools are available through the main application state
            logger.info("Serena tool integration handled at application level")
                    
        except Exception as e:
            logger.error(f"Failed to integrate Serena tools: {e}")
    
    async def get_completion_with_fallback(
        self, 
        messages: List[AIMessage], 
        provider: Optional[AIProvider] = None,
        model_override: Optional[str] = None,
        stream: bool = True,
        use_cache: bool = True,
        user_specified_provider: bool = False
    ) -> AsyncGenerator[str, None]:
        """Get completion with automatic fallback to other providers"""
        start_time = time.time()
        
        # Determine provider order
        if provider is None:
            available_providers = [p.value for p in self.configs.keys()]
            provider_name = health_monitor.get_best_provider(available_providers)
            provider = AIProvider(provider_name)
        
        # If user specified a provider, only use that provider (no fallbacks)
        if user_specified_provider:
            providers_to_try = [provider] if provider in self.configs else []
        else:
            providers_to_try = [provider] + self.fallback_chains.get(provider, [])
            providers_to_try = [p for p in providers_to_try if p in self.configs]
        
        last_error = None
        
        for current_provider in providers_to_try:
            try:
                # Check cache first
                if use_cache and not stream:
                    config = self.configs[current_provider]
                    model = model_override or config.model_name
                    formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
                    cache_key = response_cache._generate_key(formatted_messages, current_provider.value, model)
                    cached_response = response_cache.get(cache_key)
                    
                    if cached_response:
                        health_monitor.record_request(current_provider.value, True, 0.1)  # Cache hit is fast
                        yield cached_response
                        return
                
                # Try the provider
                response_chunks = []
                async for chunk in self.get_completion(messages, current_provider, model_override, stream):
                    response_chunks.append(chunk)
                    yield chunk
                
                # Cache non-streaming responses
                if use_cache and not stream and response_chunks:
                    full_response = ''.join(response_chunks)
                    response_cache.set(cache_key, full_response)
                
                # Record success
                response_time = time.time() - start_time
                health_monitor.record_request(current_provider.value, True, response_time)
                return
                
            except Exception as e:
                last_error = str(e)
                response_time = time.time() - start_time
                health_monitor.record_request(current_provider.value, False, response_time, last_error)
                logger.warning(f"Provider {current_provider.value} failed: {last_error}")
                continue
        
        # All providers failed
        raise Exception(f"All providers failed. Last error: {last_error}")
    
    async def get_completion(
        self, 
        messages: List[AIMessage], 
        provider: Optional[AIProvider] = None,
        model_override: Optional[str] = None,
        stream: bool = True
    ) -> AsyncGenerator[str, None]:
        """Get completion from specified provider with streaming"""
        
        # Use first available provider if none specified, but prioritize working providers
        if provider is None:
            available_providers = list(self.configs.keys())
            if not available_providers:
                raise ValueError("No AI providers configured")
            
            # Prioritize providers in order: OpenRouter (working), GLM, Gemini, then others
            priority_order = [AIProvider.OPENROUTER, AIProvider.GLM, AIProvider.GEMINI]
            provider = None
            
            for preferred in priority_order:
                if preferred in available_providers:
                    provider = preferred
                    break
            
            # If none of the priority providers are available, use the first available
            if provider is None:
                provider = available_providers[0]
        
        if provider not in self.configs:
            raise ValueError(f"Provider {provider.value} not configured")
        
        config = self.configs[provider]
        model = model_override or config.model_name
        
        # Convert messages to provider format
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        if provider == AIProvider.OPENAI:
            async for chunk in self._stream_openai_responses_api(provider, formatted_messages, model, config):
                yield chunk
        elif provider == AIProvider.OPENROUTER:
            async for chunk in self._stream_openai_completion(provider, formatted_messages, model, config):
                yield chunk
        elif provider == AIProvider.GLM:
            async for chunk in self._stream_openai_completion(provider, formatted_messages, model, config):
                yield chunk
        elif provider == AIProvider.CLAUDE:
            async for chunk in self._stream_claude_completion(formatted_messages, model, config):
                yield chunk
        elif provider == AIProvider.GEMINI:
            async for chunk in self._stream_gemini_completion(formatted_messages, model, config):
                yield chunk
        elif provider == AIProvider.OPENROUTER:
            async for chunk in self._stream_openai_completion(provider, formatted_messages, model, config):
                yield chunk
    
    async def get_completion_without_tools(
        self, 
        messages: List[AIMessage], 
        provider: Optional[AIProvider] = None,
        model_override: Optional[str] = None,
        stream: bool = True
    ) -> AsyncGenerator[str, None]:
        """Get completion from AI model without tools for simple conversations"""
        logger.info(f"🚀 NO-TOOLS AI CALL - Provider: {provider}, Model Override: {model_override}, Stream: {stream}")
        logger.debug(f"📝 Input Messages Count: {len(messages)}")
        for i, msg in enumerate(messages):
            logger.debug(f"📝 Message {i+1}: Role={msg.role}, Content Length={len(msg.content)}")
        
        # Use first available provider if none specified, but prioritize working providers
        if provider is None:
            available_providers = list(self.configs.keys())
            logger.debug(f"🔍 Available providers: {[p.value for p in available_providers]}")
            if not available_providers:
                error_msg = "No AI providers configured"
                logger.error(f"❌ {error_msg}")
                raise ValueError(error_msg)
            
            # Prioritize providers in order: OpenRouter (working), Claude, Gemini, then others
            priority_order = [AIProvider.OPENROUTER, AIProvider.CLAUDE, AIProvider.GEMINI]
            provider = None
            
            for preferred in priority_order:
                if preferred in available_providers:
                    provider = preferred
                    logger.info(f"🎯 Auto-selected priority provider: {provider.value}")
                    break
            
            # If none of the priority providers are available, use the first available
            if provider is None:
                provider = available_providers[0]
                logger.info(f"🎯 Auto-selected fallback provider: {provider.value}")
        else:
            logger.info(f"🎯 Using specified provider: {provider.value}")
        
        if provider not in self.configs:
            error_msg = f"Provider {provider.value} not configured"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        
        config = self.configs[provider]
        logger.debug(f"⚙️ Original config: temp={config.temperature}, max_tokens={config.max_tokens}, tools={config.enable_tools}")
        
        # Create a copy of config with tools disabled
        config_no_tools = AIModelConfig(
            provider=config.provider,
            model_name=config.model_name,
            api_key=config.api_key,
            base_url=config.base_url,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            stream=config.stream,
            enable_tools=False  # Disable tools for simple conversations
        )
        logger.debug(f"⚙️ No-tools config created: tools={config_no_tools.enable_tools}")
        
        model = model_override or config.model_name
        logger.info(f"🤖 Final model selection: {model} for provider {provider.value}")
        
        # Convert messages to provider format
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        logger.debug(f"🔄 Converted {len(formatted_messages)} messages to provider format")
        
        try:
            logger.info(f"🔥 Starting NO-TOOLS streaming for provider: {provider.value}")
            if provider == AIProvider.OPENAI:
                logger.debug(f"🟢 Routing to OpenAI Responses API (no tools)")
                async for chunk in self._stream_openai_responses_api(provider, formatted_messages, model, config_no_tools):
                    yield chunk
            elif provider == AIProvider.GLM:
                logger.debug(f"🟡 Routing to GLM via OpenAI completion (no tools)")
                async for chunk in self._stream_openai_completion(provider, formatted_messages, model, config_no_tools):
                    yield chunk
            elif provider == AIProvider.CLAUDE:
                logger.debug(f"🔵 Routing to Claude completion (no tools)")
                async for chunk in self._stream_claude_completion(formatted_messages, model, config_no_tools):
                    yield chunk
            elif provider == AIProvider.GEMINI:
                logger.debug(f"🟠 Routing to Gemini completion (no tools)")
                async for chunk in self._stream_gemini_completion(formatted_messages, model, config_no_tools):
                    yield chunk
            elif provider == AIProvider.OPENROUTER:
                logger.debug(f"🟣 Routing to OpenRouter via OpenAI completion (no tools)")
                async for chunk in self._stream_openai_completion(provider, formatted_messages, model, config_no_tools):
                    yield chunk
            
            logger.info(f"✅ NO-TOOLS streaming completed successfully for provider: {provider.value}")
        
        except Exception as e:
            logger.error(f"💥 CRITICAL ERROR in NO-TOOLS call with provider {provider.value}: {type(e).__name__}: {e}")
            logger.error(f"💥 Error details - Model: {model}, Messages: {len(formatted_messages)}")
            raise
    
    async def get_completion_with_tools(
        self, 
        messages: List[AIMessage], 
        provider: Optional[AIProvider] = None,
        model_override: Optional[str] = None,
        user_specified_provider: bool = False
    ) -> str:
        """Get completion with tools enabled (non-streaming)"""
        start_time = time.time()
        
        if provider is None:
            available_providers = [p.value for p in self.configs.keys()]
            provider_name = health_monitor.get_best_provider(available_providers)
            provider = AIProvider(provider_name)
        
        if provider not in self.configs:
            raise ValueError(f"Provider {provider.value} not configured")
        
        config = self.configs[provider]
        model = model_override or config.model_name
        
        # Format messages for the API
        formatted_messages = [{"role": msg.role, "content": msg.content} for msg in messages]
        
        try:
            if provider in [AIProvider.OPENAI, AIProvider.OPENROUTER]:
                client = self.clients[provider]
                
                # Prepare the request parameters
                request_params = {
                    "model": model,
                    "messages": formatted_messages,
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens,
                    "stream": False
                }
                
                # Add tools if enabled
                if config.enable_tools:
                    available_tools = tool_registry.get_tools()
                    if available_tools:
                        request_params["tools"] = available_tools
                        request_params["tool_choice"] = "auto"
                
                # Create the completion
                response = await client.chat.completions.create(**request_params)
                
                message = response.choices[0].message
                content_parts = []
                
                # Add text content if present
                if message.content:
                    content_parts.append(message.content)
                
                # Execute tool calls if present
                if message.tool_calls:
                    for tool_call in message.tool_calls:
                        try:
                            result = await self._execute_tool_call_with_registry(tool_call)
                            content_parts.append(f"\n\n**Tool Result:**\n{result}\n")
                        except Exception as e:
                            content_parts.append(f"\n\n**Tool Error:** {str(e)}\n")
                
                # Record successful request
                execution_time = time.time() - start_time
                health_monitor.record_request(provider.value, True, execution_time)
                
                return ''.join(content_parts)
            else:
                # For other providers, fall back to simple completion
                response_chunks = []
                async for chunk in self.get_completion(messages, provider, model_override, stream=False):
                    response_chunks.append(chunk)
                return ''.join(response_chunks)
                
        except Exception as e:
            execution_time = time.time() - start_time
            health_monitor.record_request(provider.value, False, execution_time, str(e))
            logger.error(f"Error with provider {provider.value}: {e}")
            raise
    
    async def _stream_openai_completion(
        self, 
        provider: AIProvider, 
        messages: List[Dict], 
        model: str, 
        config: AIModelConfig
    ) -> AsyncGenerator[str, None]:
        """Stream completion from OpenAI-compatible APIs"""
        logger.info(f"🔥 OPENAI-COMPATIBLE STREAMING - Provider: {provider.value}, Model: {model}")
        logger.debug(f"📊 Request params: temp={config.temperature}, max_tokens={config.max_tokens}, tools={config.enable_tools}")
        logger.debug(f"📝 Messages count: {len(messages)}")
        
        client = self.clients[provider]
        if client is None:
            error_msg = f"Client for {provider.value} is None"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        
        logger.debug(f"✅ Client found for {provider.value}: {type(client).__name__}")
        
        try:
            # Prepare the request parameters
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
                "stream": True
            }
            logger.debug(f"📋 Base request params prepared for {provider.value}")
            
            # Add tools if enabled
            if config.enable_tools:
                available_tools = tool_registry.get_tools()
                logger.debug(f"🔧 Tools enabled, found {len(available_tools)} tools")
                if available_tools:
                    request_params["tools"] = available_tools
                    request_params["tool_choice"] = "auto"
                    logger.debug(f"🔧 Added {len(available_tools)} tools to request")
                else:
                    logger.debug(f"🔧 No tools available despite tools being enabled")
            else:
                logger.debug(f"🔧 Tools disabled for this request")
            
            # Create the completion stream
            logger.debug(f"🌊 Creating completion stream for {provider.value}")
            stream = await client.chat.completions.create(**request_params)
            logger.debug(f"✅ Stream created successfully for {provider.value}")
            
            # Accumulate tool calls across streaming chunks
            accumulated_tool_calls = {}
            chunk_count = 0
            content_chunks = 0
            
            async for chunk in stream:
                chunk_count += 1
                logger.debug(f"📦 Chunk {chunk_count} received from {provider.value}")
                
                if chunk.choices and len(chunk.choices) > 0:
                    choice = chunk.choices[0]
                    
                    # Handle regular content
                    if choice.delta and choice.delta.content:
                        content_chunks += 1
                        logger.debug(f"📝 Content chunk {content_chunks}: '{choice.delta.content[:50]}{'...' if len(choice.delta.content) > 50 else ''}'")
                        yield choice.delta.content
                    
                    # Handle tool calls - accumulate streaming chunks
                    if choice.delta and choice.delta.tool_calls:
                        logger.debug(f"🔧 Tool call chunk received in chunk {chunk_count}")
                        for tool_call_chunk in choice.delta.tool_calls:
                            # Use index as the primary key for tool calls
                            tool_call_index = getattr(tool_call_chunk, 'index', 0)
                            logger.debug(f"🔧 Processing tool call index {tool_call_index}")
                            
                            if tool_call_index not in accumulated_tool_calls:
                                accumulated_tool_calls[tool_call_index] = {
                                    'function': {'name': '', 'arguments': ''},
                                    'id': getattr(tool_call_chunk, 'id', None),
                                    'index': tool_call_index
                                }
                                logger.debug(f"🔧 Initialized tool call {tool_call_index}")
                            
                            # Update ID if provided
                            if hasattr(tool_call_chunk, 'id') and tool_call_chunk.id:
                                accumulated_tool_calls[tool_call_index]['id'] = tool_call_chunk.id
                                logger.debug(f"🔧 Updated tool call {tool_call_index} ID: {tool_call_chunk.id}")
                            
                            # Accumulate function name and arguments
                            if tool_call_chunk.function:
                                if tool_call_chunk.function.name:
                                    accumulated_tool_calls[tool_call_index]['function']['name'] += tool_call_chunk.function.name
                                    logger.debug(f"🔧 Added to function name: {tool_call_chunk.function.name}")
                                if tool_call_chunk.function.arguments:
                                    accumulated_tool_calls[tool_call_index]['function']['arguments'] += tool_call_chunk.function.arguments
                                    logger.debug(f"🔧 Added to function args: {tool_call_chunk.function.arguments[:100]}{'...' if len(tool_call_chunk.function.arguments) > 100 else ''}")
                    
                    # Check if we're done and execute accumulated tool calls
                    if choice.finish_reason:
                        logger.debug(f"🏁 Stream finished with reason: {choice.finish_reason}")
                        logger.info(f"📊 Stream stats for {provider.value}: {chunk_count} total chunks, {content_chunks} content chunks")
                        
                        # Execute all accumulated tool calls
                        if accumulated_tool_calls:
                            logger.info(f"🔧 Executing {len(accumulated_tool_calls)} accumulated tool calls")
                            for tool_call_index, tool_call_data in accumulated_tool_calls.items():
                                if tool_call_data['function']['name'] and tool_call_data['function']['arguments']:
                                    logger.debug(f"🔧 Executing tool {tool_call_index}: {tool_call_data['function']['name']}")
                                    try:
                                        # Create a mock tool call object for compatibility
                                        class MockToolCall:
                                            def __init__(self, function_name, function_arguments):
                                                self.function = type('obj', (object,), {
                                                    'name': function_name,
                                                    'arguments': function_arguments
                                                })()
                                        
                                        mock_tool_call = MockToolCall(
                                            tool_call_data['function']['name'],
                                            tool_call_data['function']['arguments']
                                        )
                                        
                                        result = await self._execute_tool_call_with_registry(mock_tool_call)
                                        logger.debug(f"✅ Tool {tool_call_index} executed successfully")
                                        yield f"\n\n**Tool Result:**\n{result}\n\n"
                                    except Exception as e:
                                        logger.error(f"💥 Tool {tool_call_index} execution failed: {type(e).__name__}: {e}")
                                        yield f"\n\n**Tool Error:** {str(e)}\n\n"
                                else:
                                    logger.warning(f"⚠️ Tool {tool_call_index} incomplete: name='{tool_call_data['function']['name']}', args='{tool_call_data['function']['arguments'][:50]}...'")
                        else:
                            logger.debug(f"🔧 No tool calls to execute")
                        break
                else:
                    logger.debug(f"📦 Chunk {chunk_count} processed, continuing stream...")
            
            logger.info(f"✅ OpenAI-compatible streaming completed for {provider.value}")
        
        except Exception as e:
            logger.error(f"💥 CRITICAL OpenAI streaming error for {provider.value}: {type(e).__name__}: {e}")
            logger.error(f"💥 Error context - Model: {model}, Messages: {len(messages)}, Tools: {config.enable_tools}")
            raise
    
    async def _stream_openai_responses_api(
        self, 
        provider: AIProvider, 
        messages: List[Dict], 
        model: str, 
        config: AIModelConfig
    ) -> AsyncGenerator[str, None]:
        """Stream completion using OpenAI's new Responses API"""
        logger.info(f"🔥 OPENAI RESPONSES API STREAMING - Provider: {provider.value}, Model: {model}")
        logger.debug(f"📊 Request params: temp={config.temperature}, max_tokens={config.max_tokens}, tools={config.enable_tools}")
        logger.debug(f"📝 Messages count: {len(messages)}")
        
        try:
            # Convert messages to input format for Responses API
            input_content = ""
            instructions = None
            
            logger.debug(f"🔄 Converting {len(messages)} messages to Responses API format")
            for i, msg in enumerate(messages):
                logger.debug(f"📝 Processing message {i+1}: role={msg['role']}, length={len(msg['content'])}")
                if msg["role"] == "system":
                    instructions = msg["content"]
                    logger.debug(f"📋 Set instructions from system message")
                elif msg["role"] == "user":
                    input_content += msg["content"] + "\n"
                elif msg["role"] == "assistant":
                    input_content += "Assistant: " + msg["content"] + "\n"
            
            logger.debug(f"📋 Final input content length: {len(input_content.strip())}")
            logger.debug(f"📋 Instructions: {'Set' if instructions else 'None'}")
            
            # Prepare the request parameters for Responses API
            request_params = {
                "model": model,
                "input": input_content.strip(),
                "stream": True,
                "temperature": config.temperature,
                "max_output_tokens": config.max_tokens
            }
            
            if instructions:
                request_params["instructions"] = instructions
                logger.debug(f"📋 Added instructions to request")
            
            # Add tools if enabled
            if config.enable_tools:
                available_tools = tool_registry.get_tools()
                logger.debug(f"🔧 Tools enabled, found {len(available_tools)} tools")
                if available_tools:
                    # Convert tools format for Responses API
                    responses_tools = []
                    for tool in available_tools:
                        if tool["type"] == "function":
                            responses_tools.append({
                                "type": "function",
                                "function": tool["function"]
                            })
                    request_params["tools"] = responses_tools
                    request_params["tool_choice"] = "auto"
                    logger.debug(f"🔧 Added {len(responses_tools)} tools to Responses API request")
                else:
                    logger.debug(f"🔧 No tools available despite tools being enabled")
            else:
                logger.debug(f"🔧 Tools disabled for this request")
            
            # Make HTTP request to Responses API
            logger.debug(f"🌐 Making HTTP request to {provider.value} Responses API")
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {config.api_key}",
                    "Content-Type": "application/json"
                }
                
                # Add provider-specific headers
                if provider == AIProvider.OPENROUTER:
                    headers["HTTP-Referer"] = "https://localhost:8000"
                    headers["X-Title"] = "Enhanced AI Agent System"
                
                logger.debug(f"🔑 Request headers prepared for {provider.value}")
                
                # Use provider's base_url instead of hardcoded OpenAI URL
                api_url = f"{config.base_url}/responses"
                logger.debug(f"🌐 API URL: {api_url}")
                
                async with client.stream(
                    "POST",
                    api_url,
                    headers=headers,
                    json=request_params
                ) as response:
                    logger.debug(f"📡 HTTP response status: {response.status_code}")
                    response.raise_for_status()
                    logger.debug(f"✅ HTTP response status OK, starting to process stream")
                    
                    line_count = 0
                    text_chunks = 0
                    tool_calls = 0
                    
                    async for line in response.aiter_lines():
                        line_count += 1
                        logger.debug(f"📦 Processing line {line_count}: {line[:100]}{'...' if len(line) > 100 else ''}")
                        
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str.strip() == "[DONE]":
                                logger.debug(f"🏁 Received [DONE] signal, ending stream")
                                break
                            
                            try:
                                data = json.loads(data_str)
                                logger.debug(f"📋 Parsed JSON data: {list(data.keys())}")
                                
                                # Handle different response types
                                if "output" in data:
                                    logger.debug(f"📤 Processing {len(data['output'])} output items")
                                    for i, output_item in enumerate(data["output"]):
                                        output_type = output_item.get("type")
                                        logger.debug(f"📤 Output item {i+1}: type={output_type}")
                                        
                                        if output_type == "message":
                                            content = output_item.get("content", [])
                                            logger.debug(f"📝 Message with {len(content)} content items")
                                            for j, content_item in enumerate(content):
                                                content_type = content_item.get("type")
                                                logger.debug(f"📝 Content item {j+1}: type={content_type}")
                                                if content_type == "output_text":
                                                    text = content_item.get("text", "")
                                                    if text:
                                                        text_chunks += 1
                                                        logger.debug(f"📝 Text chunk {text_chunks}: '{text[:50]}{'...' if len(text) > 50 else ''}'")
                                                        yield text
                                                        
                                        elif output_type == "tool_call":
                                            tool_calls += 1
                                            logger.debug(f"🔧 Tool call {tool_calls} received")
                                            # Handle tool calls in Responses API format
                                            tool_call = output_item.get("tool_call", {})
                                            if tool_call.get("function"):
                                                function_name = tool_call["function"]["name"]
                                                logger.debug(f"🔧 Executing tool: {function_name}")
                                                try:
                                                    # Create a mock tool call object for compatibility
                                                    class MockToolCall:
                                                        def __init__(self, function_name, function_arguments):
                                                            self.function = type('obj', (object,), {
                                                                'name': function_name,
                                                                'arguments': function_arguments
                                                            })()
                                                    
                                                    mock_tool_call = MockToolCall(
                                                        tool_call["function"]["name"],
                                                        tool_call["function"]["arguments"]
                                                    )
                                                    
                                                    result = await self._execute_tool_call_with_registry(mock_tool_call)
                                                    logger.debug(f"✅ Tool {function_name} executed successfully")
                                                    yield f"\n\n**Tool Result:**\n{result}\n\n"
                                                except Exception as e:
                                                    logger.error(f"💥 Tool {function_name} execution failed: {type(e).__name__}: {e}")
                                                    yield f"\n\n**Tool Error:** {str(e)}\n\n"
                                            else:
                                                logger.warning(f"⚠️ Tool call missing function data")
                                            
                            except json.JSONDecodeError as e:
                                logger.warning(f"⚠️ Failed to parse JSON on line {line_count}: {e}")
                                continue
                    
                    logger.info(f"📊 Responses API stream stats: {line_count} lines, {text_chunks} text chunks, {tool_calls} tool calls")
                    logger.info(f"✅ OpenAI Responses API streaming completed for {provider.value}")
                                
        except Exception as e:
            logger.error(f"OpenAI Responses API streaming error: {e}")
            # Fallback to regular chat completions API
            async for chunk in self._stream_openai_completion(provider, messages, model, config):
                yield chunk
    
    async def _stream_claude_completion(
        self, 
        messages: List[Dict], 
        model: str, 
        config: AIModelConfig
    ) -> AsyncGenerator[str, None]:
        """Stream completion from Claude API"""
        logger.debug(f"🤖 Starting Claude streaming completion")
        logger.debug(f"📋 Claude model: {model}")
        logger.debug(f"📝 Message count: {len(messages)}")
        logger.debug(f"🌡️ Temperature: {config.temperature}, Max tokens: {config.max_tokens}")
        
        client = self.clients[AIProvider.CLAUDE]
        logger.debug(f"🔌 Claude client available: {client is not None}")
        
        try:
            # Prepare the request parameters
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
                "stream": True
            }
            logger.debug(f"📦 Claude request params prepared: {list(request_params.keys())}")
            
            # Create the completion stream
            logger.debug(f"🚀 Creating Claude completion stream")
            stream = await client.chat.completions.create(**request_params)
            logger.debug(f"✅ Claude stream created successfully")
            
            chunk_count = 0
            content_chunks = 0
            
            async for chunk in stream:
                chunk_count += 1
                logger.debug(f"📦 Claude chunk {chunk_count} received")
                
                if chunk.choices and len(chunk.choices) > 0:
                    choice = chunk.choices[0]
                    logger.debug(f"📋 Choice available with delta: {choice.delta is not None}")
                    
                    if choice.delta and choice.delta.content:
                        content = choice.delta.content
                        content_chunks += 1
                        logger.debug(f"📝 Content chunk {content_chunks}: '{content[:50]}{'...' if len(content) > 50 else ''}'")
                        yield content
                else:
                    logger.debug(f"⚠️ Chunk {chunk_count} has no choices")
            
            logger.info(f"📊 Claude stream stats: {chunk_count} chunks, {content_chunks} content chunks")
            logger.info(f"✅ Claude streaming completed successfully")
        
        except Exception as e:
            logger.error(f"💥 Claude streaming error: {type(e).__name__}: {e}")
            logger.debug(f"🔄 Attempting Claude fallback to non-streaming")
            
            # Fallback to non-streaming for Claude
            try:
                logger.debug(f"🚀 Creating Claude non-streaming completion")
                response = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=config.temperature,
                    max_tokens=config.max_tokens,
                    stream=False
                )
                logger.debug(f"✅ Claude non-streaming response received")
                
                if response.choices and len(response.choices) > 0:
                    content = response.choices[0].message.content or ""
                    logger.debug(f"📝 Claude fallback content length: {len(content)}")
                    logger.info(f"✅ Claude fallback completed successfully")
                    yield content
                else:
                    logger.warning(f"⚠️ Claude fallback response has no choices")
                    
            except Exception as fallback_e:
                logger.error(f"💥 Claude fallback error: {type(fallback_e).__name__}: {fallback_e}")
                raise
    
    async def _stream_gemini_completion(
        self, 
        messages: List[Dict], 
        model: str, 
        config: AIModelConfig
    ) -> AsyncGenerator[str, None]:
        """Stream completion from Gemini API"""
        logger.debug(f"💎 Starting Gemini streaming completion")
        logger.debug(f"📋 Gemini model: {model}")
        logger.debug(f"📝 Message count: {len(messages)}")
        logger.debug(f"🌡️ Temperature: {config.temperature}, Max tokens: {config.max_tokens}")
        
        client = self.clients[AIProvider.GEMINI]
        logger.debug(f"🔌 Gemini client available: {client is not None}")
        
        try:
            # Prepare the request parameters
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
                "stream": True
            }
            logger.debug(f"📦 Gemini request params prepared: {list(request_params.keys())}")
            
            # Create the completion stream
            logger.debug(f"🚀 Creating Gemini completion stream")
            stream = await client.chat.completions.create(**request_params)
            logger.debug(f"✅ Gemini stream created successfully")
            
            chunk_count = 0
            content_chunks = 0
            
            async for chunk in stream:
                chunk_count += 1
                logger.debug(f"📦 Gemini chunk {chunk_count} received")
                
                if chunk.choices and len(chunk.choices) > 0:
                    choice = chunk.choices[0]
                    logger.debug(f"📋 Choice available with delta: {choice.delta is not None}")
                    
                    if choice.delta and choice.delta.content:
                        content = choice.delta.content
                        content_chunks += 1
                        logger.debug(f"📝 Content chunk {content_chunks}: '{content[:50]}{'...' if len(content) > 50 else ''}'")
                        yield content
                else:
                    logger.debug(f"⚠️ Chunk {chunk_count} has no choices")
            
            logger.info(f"📊 Gemini stream stats: {chunk_count} chunks, {content_chunks} content chunks")
            logger.info(f"✅ Gemini streaming completed successfully")
        
        except Exception as e:
            logger.error(f"💥 Gemini streaming error: {type(e).__name__}: {e}")
            logger.debug(f"🔄 Attempting Gemini fallback to non-streaming")
            
            # Fallback to non-streaming for Gemini
            try:
                logger.debug(f"🚀 Creating Gemini non-streaming completion")
                response = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=config.temperature,
                    max_tokens=config.max_tokens,
                    stream=False
                )
                logger.debug(f"✅ Gemini non-streaming response received")
                
                if response.choices and len(response.choices) > 0:
                    content = response.choices[0].message.content or ""
                    logger.debug(f"📝 Gemini fallback content length: {len(content)}")
                    logger.info(f"✅ Gemini fallback completed successfully")
                    yield content
                else:
                    logger.warning(f"⚠️ Gemini fallback response has no choices")
                    
            except Exception as fallback_e:
                logger.error(f"💥 Gemini fallback error: {type(fallback_e).__name__}: {fallback_e}")
                raise
    
    async def _execute_tool_call_with_registry(self, function_call) -> str:
        """Execute tool call using the registry"""
        logger.debug(f"🔧 Starting tool execution with registry")
        
        function_name = getattr(function_call.function, 'name', None)
        logger.debug(f"🔧 Function name: {function_name}")
        
        if not function_name:
            logger.error(f"💥 No function name provided in tool call")
            return "ERROR: No function name provided"
        
        handler = tool_registry.get_handler(function_name)
        logger.debug(f"🔧 Handler found: {handler is not None}")
        
        if handler:
            try:
                arguments_str = function_call.function.arguments
                logger.debug(f"🔧 Raw arguments: {arguments_str[:200]}{'...' if len(arguments_str) > 200 else ''}")
                
                arguments = json.loads(arguments_str)
                logger.debug(f"🔧 Parsed arguments: {list(arguments.keys())}")
                logger.info(f"🚀 Executing tool: {function_name} with {len(arguments)} arguments")
                
                result = await handler(**arguments)
                logger.debug(f"✅ Tool {function_name} executed successfully, result length: {len(str(result))}")
                return result
                
            except json.JSONDecodeError as e:
                logger.error(f"💥 JSON decode error for tool {function_name}: {e}")
                return f"ERROR: Invalid JSON arguments: {str(e)}"
            except Exception as e:
                logger.error(f"💥 Tool {function_name} execution failed: {type(e).__name__}: {e}")
                return f"ERROR: Tool execution failed: {str(e)}"
        else:
            logger.error(f"💥 Unknown tool: {function_name}")
            return f"ERROR: Unknown tool: {function_name}"
    
    async def _handle_create_file(self, file_path: str, content: str) -> str:
        """Handle create_file tool calls directly via Daytona Sandbox.

        This simplified implementation bypasses the MCP client for reliability.
        """
        logger.info(f"[DIRECT] Handling create_file for '{file_path}'")
        logger.debug(f"File content length: {len(content)}")

        if not DAYTONA_AVAILABLE:
            logger.error("Daytona is not available. Cannot create file.")
            return "ERROR: Daytona sandbox environment is not available."

        try:
            logger.debug("Acquiring Daytona sandbox manager instance.")
            daytona_manager = await get_daytona_sandbox_manager()
            if not daytona_manager:
                logger.error("Failed to get Daytona sandbox manager.")
                return "ERROR: Could not initialize Daytona sandbox manager."
            
            logger.info(f"Calling Daytona's create_file method for '{file_path}'")
            
            # Direct call to Daytona's create_file method
            result = await daytona_manager.create_file(file_path, content)
            
            if result and result.success:
                logger.info(f"Successfully created file '{file_path}' via Daytona.")
                return result.output or f"File '{file_path}' created successfully."
            else:
                error_message = result.error if result else "Unknown error during file creation."
                logger.error(f"Daytona create_file failed: {error_message}")
                return f"ERROR: Failed to create file in Daytona sandbox: {error_message}"

        except Exception as e:
            logger.exception(f"An unexpected error occurred in _handle_create_file: {e}")
            return f"ERROR: An unexpected exception occurred while creating file: {e}"
    
    async def _handle_read_file(self, file_path: str) -> str:
        """Handle read_file tool calls via MCP"""
        logger.debug(f"📖 Starting MCP read_file operation")
        logger.debug(f"📖 File path: {file_path}")
        
        try:
            # Use MCP client to call read_file tool
            # Direct file reading implementation (Serena tools handled at application level)
            logger.info(f"🚀 Reading file directly: {file_path}")
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                logger.debug(f"📋 File read successfully, length: {len(content)}")
                
                result = {"success": True, "result": content}
                
            except Exception as e:
                logger.error(f"❌ File read error: {e}")
                result = {"success": False, "error": str(e)}
            
            if result.get("success"):
                output = result.get("output", f"File '{file_path}' content retrieved.")
                content_length = len(output) if isinstance(output, str) else 0
                logger.info(f"✅ MCP read_file completed successfully: {file_path} ({content_length} chars)")
                return output
            else:
                error_msg = result.get('error', 'Failed to read file')
                logger.error(f"💥 MCP read_file failed: {error_msg}")
                return f"ERROR: {error_msg}"
                
        except Exception as e:
            logger.error(f"💥 MCP read_file error: {type(e).__name__}: {e}")
            logger.debug(f"🔄 Attempting Daytona fallback for read_file")
            
            # If MCP fails, try direct Daytona call
            if DAYTONA_AVAILABLE:
                try:
                    logger.debug(f"🚀 Getting Daytona sandbox manager")
                    daytona_manager = await get_daytona_sandbox_manager()
                    logger.debug(f"✅ Daytona manager obtained")
                    
                    logger.info(f"🚀 Calling Daytona read_file for: {file_path}")
                    result = await daytona_manager.read_file(file_path)
                    logger.debug(f"📋 Daytona read_file result: success={result.success}")
                    
                    if result.success:
                        content_length = len(result.output) if isinstance(result.output, str) else 0
                        logger.info(f"✅ Daytona read_file completed successfully: {file_path} ({content_length} chars)")
                        return result.output
                    else:
                        logger.error(f"💥 Daytona read_file failed: {result.error}")
                        return f"ERROR: {result.error}"
                        
                except Exception as daytona_e:
                    logger.error(f"💥 Daytona read_file error: {type(daytona_e).__name__}: {daytona_e}")
                    return f"ERROR: Both MCP and Daytona failed - MCP: {e}, Daytona: {daytona_e}"
            else:
                return f"ERROR: MCP failed and Daytona not available: {e}"
    
    async def _handle_list_directory(self, directory_path: str) -> str:
        """Handle list_directory tool calls with direct implementation"""
        try:
            # Direct directory listing implementation (Serena tools handled at application level)
            import os
            
            if not os.path.exists(directory_path):
                return f"ERROR: Directory '{directory_path}' does not exist"
            
            if not os.path.isdir(directory_path):
                return f"ERROR: '{directory_path}' is not a directory"
            
            try:
                items = os.listdir(directory_path)
                if not items:
                    return f"Directory '{directory_path}' is empty"
                
                # Format the listing
                formatted_items = []
                for item in sorted(items):
                    item_path = os.path.join(directory_path, item)
                    if os.path.isdir(item_path):
                        formatted_items.append(f"{item}/")
                    else:
                        formatted_items.append(item)
                
                return "\n".join(formatted_items)
            except PermissionError:
                return f"ERROR: Permission denied accessing directory '{directory_path}'"
                
        except Exception as e:
            logger.error(f"Directory listing error: {e}")
            # If direct listing fails, try Daytona fallback
            if DAYTONA_AVAILABLE:
                try:
                    daytona_manager = await get_daytona_sandbox_manager()
                    result = await daytona_manager.list_directory(directory_path)
                    return result.output if result.success else f"ERROR: {result.error}"
                except Exception as daytona_e:
                    return f"ERROR: Both direct listing and Daytona failed - Direct: {e}, Daytona: {daytona_e}"
            else:
                return f"ERROR: Directory listing failed and Daytona not available: {e}"
    
    async def _handle_execute_python(self, code: str) -> str:
        """Handle execute_python tool calls with direct implementation"""
        try:
            # Direct Python execution implementation (Serena tools handled at application level)
            import subprocess
            import tempfile
            import os
            
            # Create a temporary file for the Python code
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as temp_file:
                temp_file.write(code)
                temp_file_path = temp_file.name
            
            try:
                # Execute the Python code
                result = subprocess.run(
                    ['python', temp_file_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                # Clean up the temporary file
                os.unlink(temp_file_path)
                
                if result.returncode == 0:
                    output = result.stdout.strip() if result.stdout else "Python code executed successfully."
                    return f"Python execution successful:\n---\n{output}\n---"
                else:
                    error_output = result.stderr.strip() if result.stderr else "Unknown error"
                    return f"ERROR: Python execution failed:\n{error_output}"
                    
            except subprocess.TimeoutExpired:
                os.unlink(temp_file_path)
                return "ERROR: Python execution timed out (30 seconds)"
            except Exception as exec_e:
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                raise exec_e
                
        except Exception as e:
            logger.error(f"Python execution error: {e}")
            # If direct execution fails, try Daytona fallback
            if DAYTONA_AVAILABLE:
                try:
                    daytona_manager = await get_daytona_sandbox_manager()
                    request = ExecutionRequest(code=code, language="python", timeout=30)
                    result = await daytona_manager.execute_code(request)
                    return f"Python execution successful:\n---\n{result.output}\n---" if result.success else f"ERROR: {result.error}"
                except Exception as daytona_e:
                    return f"ERROR: Both direct execution and Daytona failed - Direct: {e}, Daytona: {daytona_e}"
            else:
                return f"ERROR: Python execution failed and Daytona not available: {e}"
    
    def get_health_stats(self) -> Dict[str, Any]:
        """Get health statistics for all providers"""
        return dict(health_monitor.health_stats)
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'cache_size': len(response_cache.cache),
            'max_size': response_cache.max_size,
            'ttl_seconds': response_cache.ttl_seconds,
            'hit_rate': len([k for k, v in response_cache.timestamps.items() if time.time() - v < response_cache.ttl_seconds]) / max(1, len(response_cache.cache))
        }

    def get_available_providers(self) -> List[Dict[str, Any]]:
        """Get list of available AI providers with their status"""
        providers = []
        for provider, config in self.configs.items():
            health_score = health_monitor.get_health_score(provider.value)
            providers.append({
                'name': provider.value,
                'model': config.model_name,
                'status': 'available',
                'health_score': health_score,
                'base_url': config.base_url
            })
        return providers

    def clear_cache(self):
        """Clear the response cache"""
        response_cache.cache.clear()
        response_cache.timestamps.clear()
        logger.info("Response cache cleared")
    
    async def get_simple_completion(self, prompt: str, provider: Optional[str] = None) -> str:
        """Simple completion function for basic use cases"""
        # Convert provider string to enum if provided
        provider_enum = None
        if provider:
            try:
                if isinstance(provider, str):
                    provider_enum = AIProvider(provider.lower())
                elif isinstance(provider, AIProvider):
                    provider_enum = provider
                else:
                    provider_enum = AIProvider(str(provider).lower())
            except (ValueError, AttributeError):
                logger.warning(f"Unknown provider: {provider}, using default")
        
        messages = [AIMessage(role="user", content=prompt)]
        
        response_chunks = []
        async for chunk in self.get_completion_with_fallback(messages, provider_enum, stream=False):
            response_chunks.append(chunk)
        
        return ''.join(response_chunks)


# Global instance
manager = None

def get_ai_model_manager_instance() -> AIModelManager:
    """Get the global AI model manager instance"""
    global manager
    if manager is None:
        manager = AIModelManager()
    return manager


async def get_simple_completion(prompt: str, provider: Optional[str] = None) -> str:
    """Simple completion function for basic use cases"""
    manager = get_ai_model_manager_instance()
    
    # Convert provider string to enum if provided
    provider_enum = None
    user_specified = False
    if provider:
        try:
            provider_enum = AIProvider(provider.lower())
            user_specified = True
        except ValueError:
            logger.warning(f"Unknown provider: {provider}, using default")
    
    messages = [AIMessage(role="user", content=prompt)]
    
    response_chunks = []
    async for chunk in manager.get_completion_with_fallback(
        messages, 
        provider_enum, 
        stream=False, 
        user_specified_provider=user_specified
    ):
        response_chunks.append(chunk)
    
    return ''.join(response_chunks)