"""
Real-time WebSocket Streaming Chat Implementation
Supports token-by-token streaming from multiple AI providers
"""

import asyncio
import json
import logging
import uuid
from typing import Dict, Any, List, Optional, Set
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel

# Set up logger with debug level
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from ai_model_manager import get_ai_model_manager_instance, AIProvider, AIMessage
from agent_system import agent_orchestrator
from sequential_thinking import sequential_thinking, TaskComplexity
# Import new agentic orchestrator
try:
    from agentic_orchestrator import agentic_orchestrator
    AGENTIC_ORCHESTRATOR_AVAILABLE = True
    logger.info("[OK] Agentic orchestrator imported successfully")
except ImportError as e:
    logger.warning(f"[WARNING] Could not import agentic orchestrator: {e}")
    AGENTIC_ORCHESTRATOR_AVAILABLE = False

# Model to provider mapping
def get_provider_for_model(model_name: str) -> str:
    """Map model names to their appropriate providers"""
    if not model_name:
        return 'openrouter'  # default
    
    model_name = model_name.lower()
    
    # OpenAI models
    if any(openai_model in model_name for openai_model in [
        'gpt-4o', 'gpt-4', 'gpt-3.5', 'o1-preview', 'o1-mini'
    ]):
        return 'openai'
    
    # Claude models
    if any(claude_model in model_name for claude_model in [
        'claude-3', 'claude-2', 'anthropic'
    ]):
        return 'claude'
    
    # Gemini models
    if any(gemini_model in model_name for gemini_model in [
        'gemini', 'google'
    ]):
        return 'gemini'
    
    # GLM models
    if any(glm_model in model_name for glm_model in [
        'glm', 'chatglm'
    ]):
        return 'glm'
    
    # OpenRouter models (default for everything else)
    return 'openrouter'
try:
    from browser_integration import browser_router, is_browser_command, BrowserCommandDetector
    BROWSER_INTEGRATION_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Could not import browser_integration: {e}")
    BROWSER_INTEGRATION_AVAILABLE = False
    # Create placeholder functions
    def is_browser_command(message: str) -> bool:
        return False
    
    class BrowserCommandDetector:
        @classmethod
        def get_command_type(cls, message: str) -> str:
            return "unknown"
        
        @classmethod
        def extract_url(cls, message: str):
            return None
        
        @classmethod
        def extract_search_query(cls, message: str):
            return None
    
    class BrowserRouter:
        async def handle_message(self, message: str, session_id: str = None, model: str = "gpt-4o-mini"):
            return {"is_browser_task": False, "success": False, "error": "Browser integration not available"}
    
    browser_router = BrowserRouter()


class DateTimeEncoder(json.JSONEncoder):
    """Enhanced JSON encoder for datetime objects, Pydantic models, and Enums"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        # Handle Pydantic BaseModel objects
        if hasattr(obj, 'model_dump'):
            return obj.model_dump()
        elif hasattr(obj, 'dict'):
            return obj.dict()
        # Handle Enum objects
        if hasattr(obj, 'value'):
            return obj.value
        # Handle UUID objects
        if hasattr(obj, 'hex'):
            return str(obj)
        return super().default(obj)


class ChatSession(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    created_at: datetime
    last_activity: datetime
    message_count: int = 0
    active_provider: Optional[AIProvider] = None
    preferences: Dict[str, Any] = {}


class StreamingMessage(BaseModel):
    id: str
    session_id: str
    type: str  # "user", "assistant", "system", "agent", "error"
    content: str
    provider: Optional[str] = None
    agent_type: Optional[str] = None
    metadata: Dict[str, Any] = {}
    timestamp: datetime
    is_complete: bool = False


class ConnectionManager:
    """Manages WebSocket connections and message routing with cleanup for inactive sessions"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.session_connections: Dict[str, Set[str]] = {}
        self.sessions: Dict[str, ChatSession] = {}
        self.message_history: Dict[str, List[StreamingMessage]] = {}
        self.session_last_activity: Dict[str, datetime] = {}
        self.cleanup_task: Optional[asyncio.Task] = None
        self.inactive_timeout = 300  # 5 minutes of inactivity
        self._cleanup_started = False
    
    def start_cleanup_monitor(self):
        """Start the background task for cleaning up inactive sessions"""
        if self.cleanup_task is None or self.cleanup_task.done():
            self.cleanup_task = asyncio.create_task(self._cleanup_monitor())
    
    async def _cleanup_monitor(self):
        """Background task to monitor and cleanup inactive sessions"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                await self._cleanup_inactive_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup monitor: {e}")
    
    async def _cleanup_inactive_sessions(self):
        """Clean up sessions that have been inactive for too long"""
        current_time = datetime.now()
        inactive_sessions = []
        
        for session_id, last_activity in self.session_last_activity.items():
            if (current_time - last_activity).total_seconds() > self.inactive_timeout:
                inactive_sessions.append(session_id)
        
        for session_id in inactive_sessions:
            await self._cleanup_session(session_id)
    
    async def _cleanup_session(self, session_id: str):
        """Clean up a specific session and its resources"""
        try:
            # Close WebSocket connections for this session
            if session_id in self.session_connections:
                for connection_id in list(self.session_connections[session_id]):
                    if connection_id in self.active_connections:
                        try:
                            websocket = self.active_connections[connection_id]
                            await websocket.send_text(json.dumps({
                                "type": "session_cleanup",
                                "message": "Session closed due to inactivity"
                            }, cls=DateTimeEncoder))
                            await websocket.close()
                        except Exception as e:
                            logger.warning(f"Error closing WebSocket {connection_id}: {e}")
                        finally:
                            del self.active_connections[connection_id]
                del self.session_connections[session_id]
            
            # Clean up session data
            if session_id in self.sessions:
                del self.sessions[session_id]
            if session_id in self.session_last_activity:
                del self.session_last_activity[session_id]
            
            # Keep message history but limit it
            if session_id in self.message_history:
                # Keep only last 50 messages
                self.message_history[session_id] = self.message_history[session_id][-50:]
            
            # Clean up Daytona sandbox for this session
            await self._cleanup_session_sandbox(session_id)
            
            logger.info(f"Cleaned up inactive session: {session_id}")
            
        except Exception as e:
            logger.error(f"Error cleaning up session {session_id}: {e}")
    
    async def _cleanup_session_sandbox(self, session_id: str):
        """Clean up Daytona sandbox resources for a session"""
        try:
            from daytona_sandbox_executor import get_daytona_manager
            daytona_manager = await get_daytona_manager()
            
            # Always cleanup the sandbox when a session ends
            # This ensures immediate cleanup on disconnect or inactivity
            await daytona_manager.cleanup()
            logger.info(f"✅ Cleaned up Daytona sandbox for session {session_id}")
        except Exception as e:
            logger.warning(f"⚠️ Error cleaning up Daytona sandbox for session {session_id}: {e}")
    
    async def connect(self, websocket: WebSocket, session_id: str, connection_id: str):
        """Accept WebSocket connection and register it"""
        logger.debug(f"[CM] Starting connection process for session {session_id}, connection {connection_id}")
        logger.debug(f"[CM] WebSocket state before accept: {websocket.client_state}")
        logger.info(f"[CM] Accepting WebSocket connection for {session_id}")
        
        try:
            await websocket.accept()
            logger.info(f"[CM] WebSocket accepted for {session_id}")
            logger.debug(f"[CM] WebSocket state after accept: {websocket.client_state}")
        except Exception as e:
            logger.error(f"[CM] Failed to accept WebSocket for {session_id}: {e}")
            raise

        # Start cleanup monitor if not already started
        logger.debug(f"[CM] Cleanup monitor started: {self._cleanup_started}")
        if not self._cleanup_started:
            logger.debug(f"[CM] Starting cleanup monitor for first time")
            self.start_cleanup_monitor()
            self._cleanup_started = True

        logger.debug(f"[CM] Registering connection {connection_id} for session {session_id}")
        self.active_connections[connection_id] = websocket
        logger.debug(f"[CM] Total active connections: {len(self.active_connections)}")

        if session_id not in self.session_connections:
            logger.debug(f"[CM] Creating new session connection set for {session_id}")
            self.session_connections[session_id] = set()
        self.session_connections[session_id].add(connection_id)
        logger.debug(f"[CM] Session {session_id} now has {len(self.session_connections[session_id])} connections")

        # Update activity tracking
        current_time = datetime.now()
        self.session_last_activity[session_id] = current_time
        logger.debug(f"[CM] Updated activity time for session {session_id}: {current_time}")

        # Create or update session
        if session_id not in self.sessions:
            logger.debug(f"[CM] Creating new session {session_id}")
            self.sessions[session_id] = ChatSession(
                session_id=session_id,
                created_at=current_time,
                last_activity=current_time
            )
            self.message_history[session_id] = []
            logger.debug(f"[CM] New session created with empty message history")
        else:
            logger.debug(f"[CM] Updating existing session {session_id} activity time")
            self.sessions[session_id].last_activity = current_time
            logger.debug(f"[CM] Session has {len(self.message_history.get(session_id, []))} messages in history")

        # Send welcome message only for new sessions
        if len(self.session_connections[session_id]) == 1:  # First connection for this session
            logger.info(f"[CM] Sending welcome message to {session_id}")
            logger.debug(f"[CM] Getting available providers from AI model manager")
            try:
                available_providers = get_ai_model_manager_instance().get_available_providers()
                logger.debug(f"[CM] Available providers: {available_providers}")
                
                welcome_message = {
                    "type": "system",
                    "message": "Connected to AI Multi-Model Chat System",
                    "session_id": session_id,
                    "available_providers": available_providers,
                    "timestamp": current_time
                }
                logger.debug(f"[CM] Welcome message payload: {welcome_message}")
                
                await self.send_to_connection(connection_id, welcome_message)
                logger.info(f"[CM] Welcome message sent successfully to {session_id}")
            except Exception as e:
                logger.error(f"[CM] Failed to send welcome message to {session_id}: {e}")
                import traceback
                logger.debug(f"[CM] Welcome message error traceback: {traceback.format_exc()}")
                traceback.print_exc()
        else:
            logger.debug(f"[CM] Skipping welcome message - session {session_id} already has connections")
    
    async def disconnect(self, connection_id: str, session_id: str):
        """Remove WebSocket connection and cleanup session if no more connections"""
        logger.info(f"[CM] Disconnecting connection {connection_id} from session {session_id}")
        logger.debug(f"[CM] Active connections before disconnect: {len(self.active_connections)}")
        
        if connection_id in self.active_connections:
            logger.debug(f"[CM] Removing connection {connection_id} from active connections")
            del self.active_connections[connection_id]
            logger.debug(f"[CM] Active connections after disconnect: {len(self.active_connections)}")
        else:
            logger.warning(f"[CM] Connection {connection_id} not found in active connections")
        
        if session_id in self.session_connections:
            logger.debug(f"[CM] Session {session_id} had {len(self.session_connections[session_id])} connections before disconnect")
            self.session_connections[session_id].discard(connection_id)
            logger.debug(f"[CM] Session {session_id} now has {len(self.session_connections[session_id])} connections")
        else:
            logger.warning(f"[CM] Session {session_id} not found in session connections")
            # If no more connections for this session, clean it up immediately
            if not self.session_connections[session_id]:
                del self.session_connections[session_id]
                logger.info(f"No more connections for session {session_id}, initiating immediate cleanup")
                await self._cleanup_session(session_id)
    
    async def send_to_connection(self, connection_id: str, message: Dict[str, Any]):
        """Send message to specific connection"""
        logger.debug(f"[CM] Attempting to send message to connection {connection_id}")
        logger.debug(f"[CM] Message type: {message.get('type', 'unknown')}")
        logger.debug(f"[CM] Message keys: {list(message.keys())}")
        
        if connection_id in self.active_connections:
            logger.debug(f"[CM] Connection {connection_id} found in active connections")
            try:
                message_json = json.dumps(message, cls=DateTimeEncoder)
                logger.debug(f"[CM] Message serialized to JSON, length: {len(message_json)}")
                
                websocket = self.active_connections[connection_id]
                logger.debug(f"[CM] WebSocket state: {websocket.client_state}")
                
                await websocket.send_text(message_json)
                logger.debug(f"[CM] Message sent successfully to connection {connection_id}")
            except Exception as e:
                logger.error(f"[CM] Failed to send to connection {connection_id}: {e}")
                logger.debug(f"[CM] Send error type: {type(e).__name__}")
                import traceback
                logger.debug(f"[CM] Send error traceback: {traceback.format_exc()}")
                traceback.print_exc()
                # Remove failed connection
                if connection_id in self.active_connections:
                    logger.debug(f"[CM] Removing failed connection {connection_id}")
                    del self.active_connections[connection_id]
        else:
            logger.warning(f"[CM] Connection {connection_id} not found in active connections")
            logger.debug(f"[CM] Available connections: {list(self.active_connections.keys())}")
    
    async def send_to_session(self, session_id: str, message: Dict[str, Any]):
        """Send message to all connections in a session"""
        logger.debug(f"[CM] Sending message to all connections in session {session_id}")
        logger.debug(f"[CM] Message type: {message.get('type', 'unknown')}")
        
        if session_id in self.session_connections:
            connections = list(self.session_connections[session_id])
            logger.debug(f"[CM] Session {session_id} has {len(connections)} connections: {connections}")
            
            for connection_id in connections:
                logger.debug(f"[CM] Sending to connection {connection_id} in session {session_id}")
                await self.send_to_connection(connection_id, message)
        else:
            logger.warning(f"[CM] Session {session_id} not found in session connections")
            logger.debug(f"[CM] Available sessions: {list(self.session_connections.keys())}")
    
    async def broadcast_to_all(self, message: Dict[str, Any]):
        """Broadcast message to all active connections"""
        for connection_id in list(self.active_connections.keys()):
            await self.send_to_connection(connection_id, message)
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Get session by ID"""
        return self.sessions.get(session_id)
    
    def get_message_history(self, session_id: str, limit: int = 50) -> List[StreamingMessage]:
        """Get message history for session"""
        history = self.message_history.get(session_id, [])
        return history[-limit:] if limit > 0 else history
    
    def add_message(self, session_id: str, message: StreamingMessage):
        """Add message to session history"""
        logger.debug(f"[CM] Adding message to session {session_id} history")
        logger.debug(f"[CM] Message type: {message.type}, content length: {len(message.content)}")
        logger.debug(f"[CM] Message ID: {message.id}, timestamp: {message.timestamp}")
        
        if session_id not in self.message_history:
            logger.debug(f"[CM] Creating new message history for session {session_id}")
            self.message_history[session_id] = []
        
        self.message_history[session_id].append(message)
        logger.debug(f"[CM] Session {session_id} now has {len(self.message_history[session_id])} messages in history")
        
        # Update session activity
        current_time = datetime.now()
        self.session_last_activity[session_id] = current_time
        if session_id in self.sessions:
            self.sessions[session_id].last_activity = current_time
            self.sessions[session_id].message_count += 1


class StreamingChatHandler:
    """Handles streaming chat interactions with AI models and agents"""
    
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
    
    async def handle_user_message(
        self, 
        session_id: str, 
        user_message: str, 
        provider: Optional[str] = None,
        use_agents: bool = False,
        model_override: Optional[str] = None,
        agent_mode: Optional[str] = None,
        quality_level: Optional[str] = None,
        use_enhanced_agentic: bool = False
    ):
        """Process user message and stream AI response"""
        logger.info(f"[SCH] Handling user message for session {session_id}")
        logger.debug(f"[SCH] Message length: {len(user_message)}")
        logger.debug(f"[SCH] Provider: {provider}, Use agents: {use_agents}, Model override: {model_override}")
        logger.debug(f"[SCH] Agent mode: {agent_mode}, Quality level: {quality_level}, Enhanced agentic: {use_enhanced_agentic}")
        logger.debug(f"[SCH] Message preview: {user_message[:100]}..." if len(user_message) > 100 else f"[SCH] Full message: {user_message}")
        
        try:
            # Create user message
            message_id = str(uuid.uuid4())
            logger.debug(f"[SCH] Generated message ID: {message_id}")
            
            user_msg = StreamingMessage(
                id=message_id,
                session_id=session_id,
                type="user",
                content=user_message,
                timestamp=datetime.now(),
                is_complete=True
            )
            logger.debug(f"[SCH] Created user message object")
            
            # Add to history and broadcast
            logger.debug(f"[SCH] Adding user message to history")
            self.connection_manager.add_message(session_id, user_msg)
            
            logger.debug(f"[SCH] Broadcasting user message to session")
            await self.connection_manager.send_to_session(session_id, {
                "type": "message",
                "data": user_msg.dict()
            })
            
            # Determine processing type
            logger.debug(f"[SCH] Determining processing type for message")
            processing_type = self._determine_processing_type(user_message)
            logger.info(f"[SCH] Processing type determined: {processing_type}")
            
            # Enhanced routing logic with intelligent agentic detection
            if processing_type == "browser_automation":
                logger.info(f"[SCH] Routing to browser automation handler")
                await self._handle_with_browser_automation(session_id, user_message, provider, model_override)
            elif self._should_use_enhanced_agentic(user_message, use_enhanced_agentic, use_agents) and AGENTIC_ORCHESTRATOR_AVAILABLE:
                logger.info(f"[SCH] Auto-routing to enhanced agentic orchestrator (intelligent detection)")
                # Use new fully agentic system for complex tasks (auto-detected or explicitly requested)
                await self._handle_with_enhanced_agentic(session_id, user_message, agent_mode, quality_level)
            elif use_agents and processing_type == "multi_agent":
                logger.info(f"[SCH] Routing to multi-agent system handler")
                # Handle with multi-agent system (non-browser tasks)
                await self._handle_with_agents(session_id, user_message)
            else:
                logger.info(f"[SCH] Routing to direct AI model handler")
                # Handle with direct AI model
                await self._handle_with_ai_model(session_id, user_message, provider, model_override)
                
            logger.info(f"[SCH] Successfully completed handling user message for session {session_id}")
            
        except Exception as e:
            logger.error(f"[SCH] Error handling user message for session {session_id}: {e}")
            logger.debug(f"[SCH] Error type: {type(e).__name__}")
            import traceback
            logger.debug(f"[SCH] Error traceback: {traceback.format_exc()}")
            
            # Send error message to user
            error_msg = StreamingMessage(
                id=str(uuid.uuid4()),
                session_id=session_id,
                type="error",
                content=f"Error processing message: {str(e)}",
                timestamp=datetime.now(),
                is_complete=True
            )
            
            self.connection_manager.add_message(session_id, error_msg)
            await self.connection_manager.send_to_session(session_id, {
                "type": "message",
                "data": error_msg.dict()
            })
            raise
    
    def _requires_agent_processing(self, message: str) -> bool:
        """Determine if message requires multi-agent processing (non-browser tasks)"""
        # Check for agent keywords (browser commands are handled separately)
        agent_keywords = [
            "create", "build", "develop", "code", "program", "website", "app",
            "analyze", "extract", "plan", "strategy", "execute", "implement", "deploy"
        ]
        return any(keyword in message.lower() for keyword in agent_keywords)
    
    def _determine_processing_type(self, message: str) -> str:
        """Determine how to process the message"""
        if is_browser_command(message):
            return "browser_automation"
        elif self._requires_agent_processing(message):
            return "multi_agent"
        else:
            return "direct_ai"
    
    async def _handle_with_ai_model(
        self, 
        session_id: str, 
        user_message: str,
        provider: Optional[str] = None,
        model_override: Optional[str] = None
    ):
        """Handle message with direct AI model response (without tools for simple conversations)"""
        logger.info(f"[SCH] Starting AI model handling for session {session_id}")
        logger.debug(f"[SCH] Provider: {provider}, Model override: {model_override}")
        logger.debug(f"[SCH] User message length: {len(user_message)}")
        
        try:
            # Create assistant message
            assistant_id = str(uuid.uuid4())
            logger.debug(f"[SCH] Generated assistant message ID: {assistant_id}")
            
            assistant_msg = StreamingMessage(
                id=assistant_id,
                session_id=session_id,
                type="assistant",
                content="",
                provider=provider,
                timestamp=datetime.now(),
                is_complete=False
            )
            logger.debug(f"[SCH] Created assistant message object")
            
            # Send start message
            logger.debug(f"[SCH] Sending message start notification")
            await self.connection_manager.send_to_session(session_id, {
                "type": "message_start",
                "data": assistant_msg.dict()
            })
            logger.debug(f"[SCH] Message start notification sent")
        
        except Exception as e:
            logger.error(f"[SCH] Error in AI model handler setup for session {session_id}: {e}")
            import traceback
            logger.debug(f"[SCH] Setup error traceback: {traceback.format_exc()}")
            raise
        
        try:
            # Get conversation history for context with intelligent context management
            logger.debug(f"[SCH] Getting conversation history for session {session_id}")
            history = self.connection_manager.get_message_history(session_id, limit=50)
            logger.debug(f"[SCH] Retrieved {len(history)} messages from history")
            
            conversation_messages = []
            
            # Enhanced context building with rolling memory
            context_limit = 15  # Increased context window
            important_messages = []
            recent_messages = []
            
            logger.debug(f"[SCH] Separating important and recent messages")
            # Separate important messages (browser results, errors, system info) from recent chat
            for msg in history:
                if msg.type in ["browser_automation", "agent_response"] or \
                   (msg.type == "assistant" and any(keyword in msg.content.lower() for keyword in 
                    ["browser automation", "extracted", "scraped", "found on", "website shows"])):
                    important_messages.append(msg)
                elif msg.type in ["user", "assistant"]:
                    recent_messages.append(msg)
            
            logger.debug(f"[SCH] Found {len(important_messages)} important messages and {len(recent_messages)} recent messages")
            
            # Build conversation context
            # 1. Add system message
            logger.debug(f"[SCH] Adding system message to conversation")
            system_message = """You are an AI assistant powered by Horizon Beta. You are helpful, creative, and accurate. 
            
Key capabilities:
- Web browsing and content extraction via browser automation
- Remember and reference previous browser results and conversations
- Provide detailed analysis of scraped content
- Help with research, data analysis, and information gathering

When referencing browser automation results, always acknowledge what was found and provide helpful analysis."""
            
            conversation_messages.append(AIMessage(role="system", content=system_message))
            logger.debug(f"[SCH] System message added")
            
            # 2. Add important context (browser results, etc.) - keep all important messages
            logger.debug(f"[SCH] Adding important context messages (last 8 of {len(important_messages)})")
            for msg in important_messages[-8:]:  # Last 8 important results
                if msg.type == "browser_automation":
                    # Extract meaningful content from browser results
                    browser_context = f"[BROWSER RESULT] Previous automation: {msg.content}"
                    if hasattr(msg, 'metadata') and msg.metadata:
                        if 'extracted_content' in msg.metadata:
                            browser_context += f"\nExtracted content: {msg.metadata['extracted_content']}"
                    conversation_messages.append(AIMessage(role="system", content=browser_context))
                    logger.debug(f"[SCH] Added browser automation context")
                elif msg.type == "assistant" and msg.content:
                    conversation_messages.append(AIMessage(role="assistant", content=msg.content))
                    logger.debug(f"[SCH] Added assistant context message")
            
            # 3. Add recent conversation context
            logger.debug(f"[SCH] Adding recent conversation context (last {context_limit} of {len(recent_messages)})")
            for msg in recent_messages[-context_limit:]:  # Recent conversation
                if msg.type == "user":
                    conversation_messages.append(AIMessage(role="user", content=msg.content))
                    logger.debug(f"[SCH] Added user message to context")
                elif msg.type == "assistant" and msg.content:
                    conversation_messages.append(AIMessage(role="assistant", content=msg.content))
                    logger.debug(f"[SCH] Added assistant message to context")
            
            # 4. Add current message
            logger.debug(f"[SCH] Adding current user message to conversation")
            conversation_messages.append(AIMessage(role="user", content=user_message))
            logger.debug(f"[SCH] Total conversation messages: {len(conversation_messages)}")
            
            # Determine provider based on model selection
            logger.debug(f"[SCH] Determining provider for AI call")
            if model_override:
                logger.debug(f"[SCH] Using model override: {model_override}")
                determined_provider = get_provider_for_model(model_override)
            else:
                determined_provider = provider or 'openrouter'
                logger.debug(f"[SCH] Using provider: {determined_provider} (fallback: openrouter)")
            
            logger.debug(f"[SCH] Final determined provider: {determined_provider}")
            provider_enum = AIProvider(determined_provider)
            logger.debug(f"[SCH] Provider enum created: {provider_enum}")
            
            logger.info(f"[SCH] Starting AI completion stream for session {session_id} with provider {determined_provider}")
            
            chunk_count = 0
            total_content_length = 0
            
            async for chunk in get_ai_model_manager_instance().get_completion(
                conversation_messages, 
                provider_enum, 
                model_override,
                stream=True
            ):
                chunk_count += 1
                assistant_msg.content += chunk
                total_content_length = len(assistant_msg.content)
                
                logger.debug(f"[SCH] Received chunk {chunk_count}, length: {len(chunk)}, total content: {total_content_length}")
                
                # Send chunk
                await self.connection_manager.send_to_session(session_id, {
                    "type": "message_chunk",
                    "data": {
                        "id": assistant_msg.id,
                        "chunk": chunk,
                        "content": assistant_msg.content
                    }
                })
                
                # Small delay to make streaming visible
                await asyncio.sleep(0.01)
            
            logger.info(f"[SCH] AI streaming completed for session {session_id}. Total chunks: {chunk_count}, final content length: {total_content_length}")
            
            # Mark as complete
            assistant_msg.is_complete = True
            logger.debug(f"[SCH] Adding completed assistant message to history")
            self.connection_manager.add_message(session_id, assistant_msg)
            
            logger.debug(f"[SCH] Sending message complete notification")
            await self.connection_manager.send_to_session(session_id, {
                "type": "message_complete",
                "data": assistant_msg.dict()
            })
            logger.info(f"[SCH] AI model handling completed successfully for session {session_id}")
            
        except Exception as e:
            logger.error(f"[SCH] Error in AI model handling for session {session_id}: {e}")
            logger.debug(f"[SCH] Error type: {type(e).__name__}")
            import traceback
            logger.debug(f"[SCH] Error traceback: {traceback.format_exc()}")
            
            # Handle error
            error_id = str(uuid.uuid4())
            logger.debug(f"[SCH] Creating error message with ID: {error_id}")
            
            error_msg = StreamingMessage(
                id=error_id,
                session_id=session_id,
                type="error",
                content=f"AI processing error: {str(e)}",
                timestamp=datetime.now(),
                is_complete=True
            )
            
            logger.debug(f"[SCH] Adding error message to history")
            self.connection_manager.add_message(session_id, error_msg)
            
            logger.debug(f"[SCH] Sending error message to session")
            await self.connection_manager.send_to_session(session_id, {
                "type": "error",
                "data": error_msg.dict()
            })
            logger.error(f"[SCH] Error handling completed for session {session_id}")
    
    async def _handle_with_browser_automation(self, session_id: str, user_message: str, provider: Optional[str] = None, model_override: Optional[str] = None):
        """Handle message with direct browser automation"""
        logger.info(f"[SCH] Starting browser automation for session {session_id}")
        logger.debug(f"[SCH] User message length: {len(user_message)}")
        logger.debug(f"[SCH] Provider: {provider}, Model override: {model_override}")
        
        # Determine which model to use for browser automation
        if model_override:
            browser_model = model_override
            determined_provider = get_provider_for_model(model_override)
            logger.debug(f"[SCH] Using model override: {browser_model}, provider: {determined_provider}")
        else:
            determined_provider = provider or 'openrouter'
            # Set default models based on provider
            if determined_provider == 'gemini':
                browser_model = "gemini-2.5-flash"
            elif determined_provider == 'openai':
                browser_model = "gpt-4o-mini"
            else:
                browser_model = "openrouter/horizon-beta"
            logger.debug(f"[SCH] Using default model for provider {determined_provider}: {browser_model}")
        
        # Send browser automation start
        command_type = BrowserCommandDetector.get_command_type(user_message)
        detected_url = BrowserCommandDetector.extract_url(user_message)
        search_query = BrowserCommandDetector.extract_search_query(user_message)
        
        logger.debug(f"[SCH] Browser command detection - Type: {command_type}, URL: {detected_url}, Query: {search_query}")
        
        start_message = {
            "type": "browser_automation_start",
            "message": f"Initializing browser automation: {user_message}",
            "command_type": command_type,
            "detected_url": detected_url,
            "search_query": search_query,
            "model": browser_model,
            "timestamp": datetime.now()
        }
        
        logger.debug(f"[SCH] Sending browser automation start message")
        await self.connection_manager.send_to_session(session_id, start_message)
        
        try:
            logger.debug(f"[SCH] Executing browser automation task")
            # Execute browser automation task with session context
            result = await browser_router.handle_message(user_message, session_id, browser_model)
            
            logger.debug(f"[SCH] Browser automation result received: {type(result)}")
            logger.debug(f"[SCH] Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            
            if result["is_browser_task"]:
                logger.info(f"[SCH] Confirmed browser task, creating browser message")
                
                # Create browser automation message with enhanced metadata
                browser_msg_id = str(uuid.uuid4())
                logger.debug(f"[SCH] Creating browser message with ID: {browser_msg_id}")
                
                browser_msg = StreamingMessage(
                    id=browser_msg_id,
                    session_id=session_id,
                    type="browser_automation",
                    content=json.dumps(result),
                    agent_type="browser",
                    metadata={
                        **result,
                        "extracted_content": result.get("result", {}).get("extracted_content", ""),
                        "browser_task": user_message,
                        "timestamp": datetime.now().isoformat()
                    },
                    timestamp=datetime.now(),
                    is_complete=True
                )
                
                logger.debug(f"[SCH] Adding browser message to history")
                self.connection_manager.add_message(session_id, browser_msg)
                
                # Debug: Log the actual result structure
                logger.info(f"[SCH] Browser result structure: {type(result)} - {result}")
                
                # Check for success with safer access
                success = result.get("success", False)
                logger.info(f"[SCH] Browser automation success status: {success}")
                
                if success:
                    logger.debug(f"[SCH] Browser automation successful, extracting content")
                    # Extract content from browser automation result
                    browser_data = result.get("result", {})
                    logger.debug(f"[SCH] Browser data type: {type(browser_data)}")
                    logger.debug(f"[SCH] Browser data keys: {list(browser_data.keys()) if isinstance(browser_data, dict) else 'Not a dict'}")
                    
                    extracted_content = ""
                    
                    # Try to extract meaningful content from the browser result
                    if isinstance(browser_data, dict):
                        logger.debug(f"[SCH] Processing browser data as dict")
                        # Priority order: extracted_content, results, then general content
                        if "extracted_content" in browser_data and browser_data["extracted_content"]:
                            logger.debug(f"[SCH] Found extracted_content field")
                            if isinstance(browser_data["extracted_content"], list):
                                logger.debug(f"[SCH] Extracted content is list with {len(browser_data['extracted_content'])} items")
                                extracted_content = "\n".join(str(item) for item in browser_data["extracted_content"])
                            else:
                                content = str(browser_data["extracted_content"])
                                logger.debug(f"[SCH] Extracted content length: {len(content)}")
                                # If it's an ActionResult string, try to extract the actual content
                                if "extracted_content=" in content:
                                    logger.debug(f"[SCH] Parsing ActionResult string")
                                    import re
                                    match = re.search(r"extracted_content='([^']*)'"  , content)
                                    if match:
                                        extracted_content = match.group(1).replace("\\n", "\n")
                                        logger.debug(f"[SCH] Parsed content length: {len(extracted_content)}")
                                    else:
                                        extracted_content = content
                                        logger.debug(f"[SCH] Failed to parse ActionResult, using raw content")
                                else:
                                    extracted_content = content
                        elif "results" in browser_data and browser_data["results"]:
                            logger.debug(f"[SCH] Found results field with {len(browser_data['results'])} items")
                            results_content = []
                            for i, r in enumerate(browser_data["results"]):
                                r_str = str(r)
                                logger.debug(f"[SCH] Processing result {i}, length: {len(r_str)}")
                                # Try to extract content from ActionResult strings
                                if "extracted_content=" in r_str:
                                    import re
                                    match = re.search(r"extracted_content='([^']*)'"  , r_str)
                                    if match:
                                        results_content.append(match.group(1).replace("\\n", "\n"))
                                    else:
                                        results_content.append(r_str)
                                else:
                                    results_content.append(r_str)
                            extracted_content = "\n".join(results_content)
                            logger.debug(f"[SCH] Combined results content length: {len(extracted_content)}")
                        elif "error" not in browser_data:
                            logger.debug(f"[SCH] No specific content fields, using whole result")
                            # If no specific content field, use the whole result
                            extracted_content = str(browser_data)
                    elif isinstance(browser_data, str):
                        logger.debug(f"[SCH] Browser data is string, length: {len(browser_data)}")
                        extracted_content = browser_data
                    else:
                        logger.debug(f"[SCH] Browser data is other type, converting to string")
                        extracted_content = str(browser_data)
                    
                    logger.info(f"[SCH] Final extracted content length: {len(extracted_content)}")
                    
                    # Send browser completion notification
                    logger.debug(f"[SCH] Sending browser completion notification")
                    await self.connection_manager.send_to_session(session_id, {
                        "type": "browser_automation_completed",
                        "data": browser_data,
                        "message": "Browser automation completed successfully",
                        "timestamp": datetime.now()
                    })
                    
                    # Now process the extracted content with AI if there's meaningful content
                    content_check = extracted_content and extracted_content.strip() and len(extracted_content.strip()) > 10
                    logger.debug(f"[SCH] Content check result: {content_check}")
                    logger.debug(f"[SCH] Stripped content length: {len(extracted_content.strip()) if extracted_content else 0}")
                    
                    if content_check:
                        logger.info(f"[SCH] Processing extracted content with AI model")
                        # Create an enhanced message that includes both the original request and the browser results
                        enhanced_message = f"""User request: {user_message}

Browser automation completed successfully. Here's what was found:

{extracted_content}

Based on the above information from the website, please provide a helpful and detailed response to the user's request."""
                        
                        logger.debug(f"[SCH] Enhanced message length: {len(enhanced_message)}")
                        # Process with AI model
                        await self._handle_with_ai_model(session_id, enhanced_message)
                    else:
                        logger.info(f"[SCH] No meaningful content extracted, sending simple completion")
                        # If no meaningful content extracted, just send a simple completion message
                        await self.connection_manager.send_to_session(session_id, {
                            "type": "ai_response",
                            "content": "Browser automation completed successfully, but no specific content was extracted from the page. The browser task was executed as requested.",
                            "timestamp": datetime.now()
                        })
                else:
                    error_msg = result.get("error", "Browser task completed but success status unclear")
                    logger.error(f"[SCH] Browser automation failed: {error_msg}")
                    await self.connection_manager.send_to_session(session_id, {
                        "type": "browser_automation_failed",
                        "error": error_msg,
                        "message": f"Browser automation failed: {error_msg}",
                        "timestamp": datetime.now()
                    })
            else:
                logger.info(f"[SCH] Not a browser task, falling back to regular AI processing")
                # Fallback to regular AI processing
                await self._handle_with_ai_model(session_id, user_message)
                
        except Exception as e:
            logger.error(f"[SCH] Exception in browser automation for session {session_id}: {e}")
            logger.debug(f"[SCH] Exception type: {type(e).__name__}")
            import traceback
            logger.debug(f"[SCH] Exception traceback: {traceback.format_exc()}")
            
            await self.connection_manager.send_to_session(session_id, {
                "type": "browser_automation_error",
                "error": str(e),
                "message": f"Browser automation error: {str(e)}",
                "timestamp": datetime.now()
            })
            logger.error(f"[SCH] Browser automation error handling completed for session {session_id}")

    async def _handle_with_agents(self, session_id: str, user_message: str):
        """Handle message with multi-agent system (non-browser tasks)"""
        
        # Send regular agent processing start
        await self.connection_manager.send_to_session(session_id, {
            "type": "agent_processing_start",
            "message": "Initializing multi-agent task execution...",
            "timestamp": datetime.now()
        })
        
        try:
            # Check if this is actually a task request or just conversation
            if self._is_task_request(user_message):
                print(f"DEBUG: Processing as task request")
                
                # Use Sequential Thinking to create detailed task plan
                task_plan = await sequential_thinking.analyze_and_plan_task(user_message)
                
                # Send task plan to frontend for visibility
                await self.connection_manager.send_to_session(session_id, {
                    "type": "task_plan_created",
                    "task_plan": {
                        "id": task_plan.id,
                        "title": task_plan.title, 
                        "description": task_plan.description,
                        "total_steps": task_plan.total_steps,
                        "complexity": task_plan.complexity.value,
                        "estimated_duration": task_plan.estimated_duration,
                        "steps": [
                            {
                                "id": step.id,
                                "title": step.title,
                                "description": step.description,
                                "status": step.status.value if hasattr(step.status, 'value') else str(step.status),
                                "agent_type": step.agent_type,
                                "estimated_time": step.estimated_time
                            } 
                            for step in task_plan.steps
                        ]
                    },
                    "timestamp": datetime.now()
                })
                
                # Execute task plan step by step
                await self._execute_task_plan(session_id, task_plan)
                
                # Send completion
                await self.connection_manager.send_to_session(session_id, {
                    "type": "agent_processing_complete",
                    "message": "Sequential task execution completed",
                    "timestamp": datetime.now()
                })
            else:
                # It's just conversation, skip agent system and send completion
                await self.connection_manager.send_to_session(session_id, {
                    "type": "agent_processing_complete", 
                    "message": "Message processed as conversation",
                    "timestamp": datetime.now()
                })
            
        except Exception as e:
            await self.connection_manager.send_to_session(session_id, {
                "type": "agent_error",
                "error": str(e),
                "timestamp": datetime.now()
            })
    
    async def _handle_with_enhanced_agentic(self, session_id: str, user_message: str, agent_mode: Optional[str] = None, quality_level: Optional[str] = None):
        """Handle message with enhanced agentic orchestrator - fully autonomous task execution"""
        logger.info(f"[SCH] Starting enhanced agentic processing for session {session_id}")
        
        # Send initial notification
        await self.connection_manager.send_to_session(session_id, {
            "type": "enhanced_agentic_start",
            "message": "🧠 Enhanced Agentic System Activated - Autonomous task decomposition and execution starting...",
            "agent_mode": agent_mode,
            "quality_level": quality_level,
            "timestamp": datetime.now()
        })
        
        try:
            # Create streaming message for AI response
            message_id = str(uuid.uuid4())
            ai_msg = StreamingMessage(
                id=message_id,
                session_id=session_id,
                type="assistant",
                content="",
                timestamp=datetime.now(),
                is_complete=False,
                streaming=True,
                metadata={
                    "processing_type": "enhanced_agentic",
                    "agent_mode": agent_mode,
                    "quality_level": quality_level
                }
            )
            
            # Add to history
            self.connection_manager.add_message(session_id, ai_msg)
            
            # Send message start event
            await self.connection_manager.send_to_session(session_id, {
                "type": "message_start",
                "data": ai_msg.dict(),
                "timestamp": datetime.now()
            })
            
            # Use the enhanced agentic orchestrator
            accumulated_content = []
            workflow_updates = []
            
            async for update in agentic_orchestrator.orchestrate_workflow(user_message, session_id):
                logger.debug(f"[SCH] Enhanced agentic update: {update.get('type')}")
                
                # Store workflow updates for context
                workflow_updates.append(update)
                
                # Convert orchestrator updates to streaming format
                update_type = update.get("type", "unknown")
                
                if update_type == "workflow_started":
                    content_chunk = f"🚀 **Workflow Started**\n"
                    content_chunk += f"Task: {update.get('task', '')}\n"
                    content_chunk += f"Workflow ID: {update.get('workflow_id', '')}\n\n"
                    
                elif update_type == "phase_started":
                    phase = update.get('phase', 'unknown')
                    content_chunk = f"📋 **Phase: {phase.title()}**\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                elif update_type == "phase_completed":
                    phase = update.get('phase', 'unknown')
                    content_chunk = f"✅ **{phase.title()} Completed**\n"
                    if update.get('subtasks_count'):
                        content_chunk += f"Subtasks created: {update.get('subtasks_count')}\n"
                        content_chunk += f"Strategy: {update.get('strategy', 'sequential')}\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                elif update_type == "subtask_started":
                    agent = update.get('agent', 'unknown')
                    model = update.get('model', 'unknown')
                    content_chunk = f"🔧 **Starting Subtask** ({agent} with {model})\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                elif update_type == "tool_execution":
                    tool = update.get('tool', 'unknown')
                    result = update.get('result', {})
                    content_chunk = f"⚙️ **Tool Executed**: {tool}\n"
                    if result.get('success'):
                        content_chunk += f"✓ {str(result.get('result', ''))[:200]}...\n\n"
                    else:
                        content_chunk += f"✗ Error: {result.get('error', 'Unknown error')}\n\n"
                        
                elif update_type == "subtask_completed":
                    agent = update.get('agent', 'unknown')
                    content_chunk = f"✅ **Subtask Completed** ({agent})\n"
                    content_chunk += f"{update.get('message', '')}\n"
                    # Add a preview of the response
                    response_preview = update.get('response', '')[:300] + "..." if len(update.get('response', '')) > 300 else update.get('response', '')
                    if response_preview:
                        content_chunk += f"Result: {response_preview}\n\n"
                    
                elif update_type == "subtask_failed":
                    agent = update.get('agent', 'unknown')
                    content_chunk = f"❌ **Subtask Failed** ({agent})\n"
                    content_chunk += f"Error: {update.get('error', 'Unknown error')}\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                elif update_type == "workflow_completed":
                    completed = update.get('completed_subtasks', 0)
                    failed = update.get('failed_subtasks', 0)
                    success_rate = update.get('success_rate', 0)
                    content_chunk = f"🎉 **Workflow Completed**\n"
                    content_chunk += f"Success Rate: {success_rate:.1%} ({completed} completed, {failed} failed)\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                elif update_type == "workflow_failed":
                    content_chunk = f"💥 **Workflow Failed**\n"
                    content_chunk += f"Error: {update.get('error', 'Unknown error')}\n"
                    content_chunk += f"{update.get('message', '')}\n\n"
                    
                else:
                    # Generic update handling
                    content_chunk = f"📢 **{update_type.replace('_', ' ').title()}**\n"
                    content_chunk += f"{update.get('message', str(update))}\n\n"
                
                # Accumulate content
                accumulated_content.append(content_chunk)
                full_content = "".join(accumulated_content)
                
                # Send streaming update
                await self.connection_manager.send_to_session(session_id, {
                    "type": "message_chunk",
                    "data": {
                        "id": message_id,
                        "content": full_content,
                        "streaming": True
                    },
                    "timestamp": datetime.now()
                })
                
                # Also send the raw orchestrator update for the UI
                await self.connection_manager.send_to_session(session_id, {
                    "type": "agentic_update",
                    "data": update,
                    "timestamp": datetime.now()
                })
                
                # Small delay to prevent overwhelming the client
                await asyncio.sleep(0.1)
            
            # Mark message as complete
            final_content = "".join(accumulated_content)
            
            # Add summary
            if workflow_updates:
                final_content += "\n---\n**📊 Workflow Summary**\n"
                completed_subtasks = len([u for u in workflow_updates if u.get('type') == 'subtask_completed'])
                failed_subtasks = len([u for u in workflow_updates if u.get('type') == 'subtask_failed'])
                total_subtasks = completed_subtasks + failed_subtasks
                
                if total_subtasks > 0:
                    final_content += f"Completed: {completed_subtasks}/{total_subtasks} subtasks\n"
                    final_content += f"Success Rate: {completed_subtasks/total_subtasks:.1%}\n"
                
                # Add context window info
                if session_id in agentic_orchestrator.context_windows:
                    context = agentic_orchestrator.context_windows[session_id]
                    final_content += f"Context: {len(context.messages)} interactions, {len(context.tool_outputs)} tool executions\n"
            
            final_content += "\n🔄 **Enhanced Agentic Processing Complete** - All autonomous agents have finished their work."
            
            # Update the message as complete
            ai_msg.content = final_content
            ai_msg.is_complete = True
            
            # Send completion event
            await self.connection_manager.send_to_session(session_id, {
                "type": "message_complete",
                "data": ai_msg.dict(),
                "timestamp": datetime.now()
            })
            
            logger.info(f"[SCH] Enhanced agentic processing completed for session {session_id}")
            
        except Exception as e:
            logger.error(f"[SCH] Enhanced agentic processing failed for session {session_id}: {str(e)}")
            
            # Send error message
            error_content = f"❌ **Enhanced Agentic Processing Failed**\n\nError: {str(e)}\n\nFalling back to standard processing..."
            
            ai_msg.content = error_content
            ai_msg.is_complete = True
            
            await self.connection_manager.send_to_session(session_id, {
                "type": "message_complete",
                "data": ai_msg.dict(),
                "timestamp": datetime.now()
            })
            
            # Fallback to regular AI processing
            await self._handle_with_ai_model(session_id, user_message, None, None)
    
    def _should_use_enhanced_agentic(self, user_message: str, use_enhanced_agentic: bool = False, use_agents: bool = False) -> bool:
        """Intelligently determine if enhanced agentic mode should be used"""
        
        # If explicitly requested, always use it
        if use_enhanced_agentic:
            logger.info("[SCH] Enhanced agentic mode explicitly requested")
            return True
        
        # Analyze message complexity and content
        message_lower = user_message.lower().strip()
        
        # Strong indicators for enhanced agentic mode (multi-step, complex tasks)
        agentic_triggers = [
            # Application building
            "build", "create", "develop", "make", "generate", 
            "implement", "design", "setup", "configure",
            
            # Full-stack indicators  
            "frontend", "backend", "full-stack", "fullstack", "full stack",
            "api", "database", "server", "client", "app", "application",
            "website", "web app", "dashboard", "platform",
            
            # Multi-component projects
            "blog", "ecommerce", "e-commerce", "shop", "store", "cart",
            "chat", "messaging", "social", "forum", "cms",
            "todo", "task manager", "project management", "crm",
            "booking", "reservation", "calendar", "scheduler",
            
            # Technology combinations (indicates full-stack work)
            "react", "vue", "angular", "next", "nuxt",
            "fastapi", "django", "flask", "express", "node",
            "mongodb", "postgres", "mysql", "sqlite", "redis",
            
            # Complex features
            "authentication", "auth", "login", "register", "user management",
            "payment", "checkout", "stripe", "paypal", "billing",
            "real-time", "websocket", "notifications", "email",
            "search", "filtering", "pagination", "admin panel",
            "testing", "deployment", "docker", "ci/cd",
            
            # Multi-step processes
            "with", "including", "also", "plus", "and", "integrate",
            "complete", "comprehensive", "full", "entire"
        ]
        
        # Complexity indicators (more points = more complex)
        complexity_score = 0
        
        # Count trigger words
        trigger_count = sum(1 for trigger in agentic_triggers if trigger in message_lower)
        complexity_score += trigger_count * 2
        
        # Multi-technology indicators
        technologies = ["react", "vue", "angular", "fastapi", "django", "flask", "express", "node", "mongodb", "postgres", "mysql"]
        tech_count = sum(1 for tech in technologies if tech in message_lower)
        if tech_count >= 2:  # Multiple technologies = full-stack
            complexity_score += 10
        
        # Length-based complexity (longer descriptions usually indicate complex tasks)
        word_count = len(message_lower.split())
        if word_count > 15:
            complexity_score += 5
        if word_count > 30:
            complexity_score += 5
        
        # Multi-sentence requests (indicates multi-step)
        sentence_count = len([s for s in user_message.split('.') if s.strip()])
        if sentence_count >= 3:
            complexity_score += 5
        
        # Lists or numbered items (indicates multiple requirements)
        if any(indicator in message_lower for indicator in ['1.', '2.', '•', '-', 'first', 'second', 'then', 'also', 'additionally']):
            complexity_score += 8
        
        # File/project structure mentions
        structure_words = ['file', 'folder', 'directory', 'component', 'module', 'package', 'structure', 'organize']
        if sum(1 for word in structure_words if word in message_lower) >= 2:
            complexity_score += 5
        
        # Specific feature requests
        feature_words = ['feature', 'functionality', 'capability', 'option', 'setting', 'configuration']
        feature_count = sum(1 for word in feature_words if word in message_lower)
        complexity_score += feature_count * 3
        
        # Quality/testing indicators
        quality_words = ['test', 'testing', 'quality', 'production', 'deploy', 'deployment', 'documentation', 'readme']
        if any(word in message_lower for word in quality_words):
            complexity_score += 5
        
        # Determine threshold
        agentic_threshold = 15  # Adjust this based on testing
        
        should_use = complexity_score >= agentic_threshold
        
        logger.info(f"[SCH] Task complexity analysis: score={complexity_score}, threshold={agentic_threshold}, use_agentic={should_use}")
        logger.debug(f"[SCH] Analysis details: triggers={trigger_count}, tech_count={tech_count}, words={word_count}, sentences={sentence_count}")
        
        # If regular agents are requested but complexity is high, upgrade to enhanced agentic
        if not should_use and use_agents and complexity_score >= 8:
            logger.info("[SCH] Upgrading from regular agents to enhanced agentic due to complexity")
            should_use = True
        
        # Special case: if someone explicitly asks for agents or complex functionality, lean towards agentic
        explicit_agent_request = any(word in message_lower for word in ['agent', 'autonomous', 'automatically', 'smart', 'intelligent'])
        if explicit_agent_request and complexity_score >= 5:
            logger.info("[SCH] Explicit agent/autonomous request detected - using enhanced agentic")
            should_use = True
        
        return should_use
    
    def _is_task_request(self, message: str) -> bool:
        """Determine if message is a task request or just conversation"""
        message_lower = message.lower().strip()
        
        print(f"DEBUG: _is_task_request called with: '{message}'")
        print(f"DEBUG: message_lower: '{message_lower}'")
        
        # Direct task indicators (high confidence)
        task_keywords = [
            "create", "build", "develop", "make", "generate", "write", "code", "program",
            "implement", "design", "setup", "configure", "install", "deploy", "run",
            "execute", "analyze", "examine", "study", "research", "investigate", "debug",
            "fix", "solve", "help me", "can you", "please", "i need", "i want"
        ]
        
        # Conversation indicators (likely not tasks)
        conversation_keywords = [
            "hello", "hi", "hey", "thanks", "thank you", "good", "nice", "cool",
            "interesting", "i see", "ok", "okay", "yes", "no", "maybe", "probably",
            "i think", "in my opinion", "what do you think", "how are you", "what's up"
        ]
        
        # Check for explicit task commands
        if message_lower.startswith(("/task", "/agent", "/do", "/execute")):
            return True
            
        # Check for question marks (often tasks)
        if "?" in message and any(word in message_lower for word in ["how", "what", "why", "when", "where", "can", "should"]):
            return True
            
        # Count task vs conversation indicators
        task_score = sum(1 for keyword in task_keywords if keyword in message_lower)
        conversation_score = sum(1 for keyword in conversation_keywords if keyword in message_lower)
        
        print(f"DEBUG: task_score: {task_score}, conversation_score: {conversation_score}")
        print(f"DEBUG: message word count: {len(message.split())}")
        
        # If it's a short response (likely conversation) AND has conversation keywords
        if len(message.split()) <= 3 and conversation_score > 0:
            print(f"DEBUG: Returning False - short response with conversation keywords")
            return False
            
        # If it has strong task indicators (task score greater than conversation)
        if task_score > conversation_score and task_score > 0:
            print(f"DEBUG: Returning True - strong task indicators")
            return True
            
        # If it has any task keywords and no conversation keywords, it's likely a task
        if task_score > 0 and conversation_score == 0:
            print(f"DEBUG: Returning True - has task keywords, no conversation keywords")
            return True
            
        # If task and conversation scores are equal but we have task keywords, check for strong task verbs
        if task_score > 0 and task_score == conversation_score:
            strong_task_verbs = ["create", "build", "develop", "make", "generate", "write", "implement", "setup", "configure"]
            if any(verb in message_lower for verb in strong_task_verbs):
                print(f"DEBUG: Returning True - equal scores but strong task verb present")
                return True
            
        # Default to conversation for ambiguous cases
        print(f"DEBUG: Returning False - default to conversation")
        return False
    
    async def _execute_task_plan(self, session_id: str, task_plan):
        """Execute task plan step by step"""
        from sequential_thinking import StepStatus
        
        for step in task_plan.steps:
            # Check if dependencies are met
            if not sequential_thinking._dependencies_completed(task_plan, step):
                continue
                
            # Update step to in progress
            sequential_thinking.update_step_status(task_plan.id, step.id, StepStatus.IN_PROGRESS)
            
            # Send step start notification
            await self.connection_manager.send_to_session(session_id, {
                "type": "step_started",
                "step": {
                    "id": step.id,
                    "title": step.title,
                    "description": step.description,
                    "agent_type": step.agent_type
                },
                "timestamp": datetime.now()
            })
            
            try:
                # Execute step with appropriate agent
                if step.agent_type and step.agent_type != "general-purpose":
                    # Use specialized agent
                    task_type = self._determine_task_type(step.description)
                    
                    # Execute with agent orchestrator
                    async for update in agent_orchestrator.execute_task(step.description, task_type):
                        # Send agent update
                        await self.connection_manager.send_to_session(session_id, {
                            "type": "step_update",
                            "step_id": step.id,
                            "data": update,
                            "timestamp": datetime.now()
                        })
                        await asyncio.sleep(0.01)
                else:
                    # Execute with general purpose logic
                    await self._execute_general_step(session_id, step)
                
                # Mark step as completed
                sequential_thinking.update_step_status(task_plan.id, step.id, StepStatus.COMPLETED)
                
                # Send step completion
                await self.connection_manager.send_to_session(session_id, {
                    "type": "step_completed",
                    "step": {
                        "id": step.id,
                        "title": step.title,
                        "status": "completed"
                    },
                    "timestamp": datetime.now()
                })
                
            except Exception as e:
                # Mark step as failed
                sequential_thinking.update_step_status(task_plan.id, step.id, StepStatus.FAILED, error=str(e))
                
                # Send step failure
                await self.connection_manager.send_to_session(session_id, {
                    "type": "step_failed",
                    "step": {
                        "id": step.id,
                        "title": step.title,
                        "error": str(e)
                    },
                    "timestamp": datetime.now()
                })
                break
    
    async def _execute_general_step(self, session_id: str, step):
        """Execute a general purpose step"""
        if "create" in step.description.lower() and "file" in step.description.lower():
            # Handle file creation
            await self._create_file_step(session_id, step)
        else:
            # Generic step execution
            await self.connection_manager.send_to_session(session_id, {
                "type": "step_update", 
                "step_id": step.id,
                "data": {"message": f"Executing: {step.description}"},
                "timestamp": datetime.now()
            })
    
    async def _create_file_step(self, session_id: str, step):
        """Handle file creation steps"""
        try:
            from daytona_sandbox_executor import get_daytona_manager
            
            daytona_manager = await get_daytona_manager()
            
            # Extract filename from step description
            description_lower = step.description.lower()
            if "hello world" in description_lower:
                filename = "hello_world.txt"
                content = "Hello World!"
            else:
                filename = "new_file.txt"
                content = "File created by AI assistant"
            
            # Create file using Daytona
            result = await daytona_manager.create_file(filename, content)
            
            if result.success:
                await self.connection_manager.send_to_session(session_id, {
                    "type": "step_update",
                    "step_id": step.id, 
                    "data": {"message": f"✅ File created: {filename}"},
                    "timestamp": datetime.now()
                })
            else:
                raise Exception(f"Failed to create file: {result.error}")
                
        except Exception as e:
            raise Exception(f"File creation failed: {str(e)}")
    
    def _determine_task_type(self, message: str) -> str:
        """Determine appropriate task type based on message content (non-browser tasks)"""
        message_lower = message.lower()
        
        # Check for other task types (browser tasks are handled separately)
        if any(word in message_lower for word in ["create", "build", "develop", "code", "program"]):
            return "development"
        elif any(word in message_lower for word in ["analyze", "examine", "study", "research"]):
            return "analysis"
        else:
            return "general"
    
    async def handle_provider_switch(self, session_id: str, new_provider: str):
        """Switch AI provider for session"""
        session = self.connection_manager.get_session(session_id)
        if session:
            try:
                provider_enum = AIProvider(new_provider)
                session.active_provider = provider_enum
                
                await self.connection_manager.send_to_session(session_id, {
                    "type": "provider_switched",
                    "provider": new_provider,
                    "available_models": get_ai_model_manager_instance().get_provider_models(provider_enum),
                    "timestamp": datetime.now()
                })
            except ValueError:
                await self.connection_manager.send_to_session(session_id, {
                    "type": "error",
                    "message": f"Invalid provider: {new_provider}",
                    "timestamp": datetime.now()
                })
    
    async def handle_model_switch(self, session_id: str, model_name: str):
        """Switch model for current provider"""
        session = self.connection_manager.get_session(session_id)
        if session and session.active_provider:
            # Get available models from provider info
            providers = get_ai_model_manager_instance().get_available_providers()
            provider_info = next((p for p in providers if p['name'] == session.active_provider.value), None)
            available_models = [provider_info['model']] if provider_info else []
            if model_name in available_models:
                session.preferences["model"] = model_name
                
                await self.connection_manager.send_to_session(session_id, {
                    "type": "model_switched",
                    "model": model_name,
                    "provider": session.active_provider.value if hasattr(session.active_provider, 'value') else str(session.active_provider),
                    "timestamp": datetime.now()
                })
            else:
                await self.connection_manager.send_to_session(session_id, {
                    "type": "error",
                    "message": f"Model {model_name} not available for {session.active_provider.value if hasattr(session.active_provider, 'value') else str(session.active_provider)}",
                    "timestamp": datetime.now()
                })


# Global instances
connection_manager = ConnectionManager()
streaming_chat_handler = StreamingChatHandler(connection_manager)


async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """Main WebSocket endpoint for streaming chat"""
    connection_id = str(uuid.uuid4())
    logger.info(f"[WS] New connection attempt for session {session_id}, connection {connection_id}")

    try:
        await connection_manager.connect(websocket, session_id, connection_id)
        logger.info(f"[WS] Connection established successfully for {session_id}")

        while True:
            # Receive message from client
            data = await websocket.receive_text()
            logger.info(f"[WS] Received message: {data}")
            message = json.loads(data)

            # Update activity tracking for inactivity timeout
            connection_manager.session_last_activity[session_id] = datetime.now()
            if session_id in connection_manager.sessions:
                connection_manager.sessions[session_id].last_activity = datetime.now()

            message_type = message.get("type")
            logger.info(f"[WS] Message type: {message_type}")

            if message_type == "chat_message":
                await streaming_chat_handler.handle_user_message(
                    session_id=session_id,
                    user_message=message.get("content", ""),
                    provider=message.get("provider"),
                    use_agents=message.get("use_agents", False),
                    model_override=message.get("model"),
                    agent_mode=message.get("agent_mode"),
                    quality_level=message.get("quality_level"),
                    use_enhanced_agentic=message.get("use_enhanced_agentic", False)
                )

            elif message_type == "switch_provider":
                await streaming_chat_handler.handle_provider_switch(
                    session_id, message.get("provider")
                )

            elif message_type == "switch_model":
                await streaming_chat_handler.handle_model_switch(
                    session_id, message.get("model")
                )

            elif message_type == "get_history":
                history = connection_manager.get_message_history(
                    session_id, message.get("limit", 50)
                )
                await connection_manager.send_to_connection(connection_id, {
                    "type": "history",
                    "data": [msg.dict() for msg in history]
                })

            elif message_type == "ping":
                logger.debug(f"[WS] Responding to ping")
                await connection_manager.send_to_connection(connection_id, {
                    "type": "pong",
                    "timestamp": datetime.now()
                })

    except WebSocketDisconnect:
        logger.info(f"[WS] WebSocket disconnected for {session_id}")
        await connection_manager.disconnect(connection_id, session_id)
    except Exception as e:
        logger.error(f"[WS] WebSocket error for {session_id}: {e}")
        import traceback
        traceback.print_exc()
        await connection_manager.disconnect(connection_id, session_id)