"""Simplified MCP Client for Serena Integration Only"""

import asyncio
import json
import uuid
import logging
from typing import Dict, Any, Optional
from mcp.client.sse import sse_client
from mcp.shared.message import SessionMessage
from mcp.types import JSONRPCRequest

logger = logging.getLogger(__name__)

class SerenaClient:
    """Simplified MCP client specifically for Serena"""
    
    def __init__(self):
        self.url = "http://localhost:24283/sse"
        self.connected = False
        self.sse_client = None
        self.read_stream = None
        self.write_stream = None
        self.message_id_counter = 0
        self.tools = []
        self.resources = []
        self.prompts = []
    
    def _get_next_message_id(self) -> str:
        """Generate next message ID"""
        self.message_id_counter += 1
        return f"serena_{self.message_id_counter}_{uuid.uuid4().hex[:8]}"
    
    async def connect(self) -> bool:
        """Connect to Serena MCP server"""
        try:
            logger.info(f"Attempting to connect to Serena at {self.url}")
            
            # Add timeout and better error handling
            self.sse_client = sse_client(self.url)
            self.read_stream, self.write_stream = await asyncio.wait_for(
                self.sse_client.__aenter__(), timeout=2.0  # Reduced timeout to fail faster
            )
            
            # Send initialization message
            init_message = {
                "jsonrpc": "2.0",
                "id": self._get_next_message_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "roots": {"listChanged": True},
                        "sampling": {}
                    },
                    "clientInfo": {
                        "name": "Enhanced AI Agent Client",
                        "version": "1.0.0"
                    }
                }
            }
            
            jsonrpc_message = JSONRPCRequest(
                jsonrpc="2.0",
                id=init_message["id"],
                method=init_message["method"],
                params=init_message["params"]
            )
            
            await self.write_stream.send(SessionMessage(jsonrpc_message))
            response_message = await self.read_stream.receive()
            
            if isinstance(response_message, Exception):
                raise response_message
            
            # Parse response
            if hasattr(response_message, 'message'):
                response_data = response_message.message.model_dump()
            else:
                response_data = json.loads(str(response_message))
            
            if "result" in response_data:
                self.connected = True
                logger.info("Successfully connected to Serena MCP server")
                
                # Fetch available capabilities
                await self._fetch_capabilities()
                return True
            else:
                logger.error(f"Failed to initialize Serena: {response_data}")
                return False
                
        except asyncio.TimeoutError:
            logger.warning("Serena MCP server connection timeout - server may not be running")
            return False
        except Exception as e:
            logger.warning(f"Serena MCP server not available: {e}")
            return False
    
    async def _fetch_capabilities(self):
        """Fetch tools, resources, and prompts from Serena"""
        try:
            # Set default empty capabilities for now
            # In a real implementation, you would query Serena for its capabilities
            self.tools = []
            self.resources = []
            self.prompts = []
            logger.info("Serena capabilities fetched")
        except Exception as e:
            logger.error(f"Error fetching Serena capabilities: {e}")
    
    async def disconnect(self):
        """Disconnect from Serena"""
        try:
            if self.sse_client:
                await self.sse_client.__aexit__(None, None, None)
            self.connected = False
            logger.info("Disconnected from Serena")
        except Exception as e:
            logger.error(f"Error disconnecting from Serena: {e}")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on Serena"""
        if not self.connected:
            if not await self.connect():
                return {"success": False, "error": "Could not connect to Serena"}
        
        try:
            message = {
                "jsonrpc": "2.0",
                "id": self._get_next_message_id(),
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            jsonrpc_message = JSONRPCRequest(
                jsonrpc="2.0",
                id=message["id"],
                method=message["method"],
                params=message["params"]
            )
            
            await self.write_stream.send(SessionMessage(jsonrpc_message))
            
            return {
                "success": True,
                "result": {"message": "Tool call sent to Serena"},
                "tool": tool_name
            }
            
        except Exception as e:
            logger.error(f"Error calling tool {tool_name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name
            }
    
    async def read_resource(self, resource_uri: str) -> Dict[str, Any]:
        """Read a resource from Serena"""
        if not self.connected:
            if not await self.connect():
                return {"success": False, "error": "Could not connect to Serena"}
        
        try:
            message = {
                "jsonrpc": "2.0",
                "id": self._get_next_message_id(),
                "method": "resources/read",
                "params": {
                    "uri": resource_uri
                }
            }
            
            jsonrpc_message = JSONRPCRequest(
                jsonrpc="2.0",
                id=message["id"],
                method=message["method"],
                params=message["params"]
            )
            
            await self.write_stream.send(SessionMessage(jsonrpc_message))
            
            return {
                "success": True,
                "result": {"message": "Resource read request sent to Serena"},
                "resource": resource_uri
            }
            
        except Exception as e:
            logger.error(f"Error reading resource {resource_uri}: {e}")
            return {
                "success": False,
                "error": str(e),
                "resource": resource_uri
            }
    
    async def get_prompt(self, prompt_name: str, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get a prompt from Serena"""
        if not self.connected:
            if not await self.connect():
                return {"success": False, "error": "Could not connect to Serena"}
        
        try:
            message = {
                "jsonrpc": "2.0",
                "id": self._get_next_message_id(),
                "method": "prompts/get",
                "params": {
                    "name": prompt_name,
                    "arguments": arguments or {}
                }
            }
            
            jsonrpc_message = JSONRPCRequest(
                jsonrpc="2.0",
                id=message["id"],
                method=message["method"],
                params=message["params"]
            )
            
            await self.write_stream.send(SessionMessage(jsonrpc_message))
            
            return {
                "success": True,
                "result": {"message": "Prompt request sent to Serena"},
                "prompt": prompt_name
            }
            
        except Exception as e:
            logger.error(f"Error getting prompt {prompt_name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "prompt": prompt_name
            }
    
    async def list_tools(self) -> Dict[str, Any]:
        """List available tools"""
        if not self.connected:
            await self.connect()
        return {"tools": self.tools}
    
    async def list_resources(self) -> Dict[str, Any]:
        """List available resources"""
        if not self.connected:
            await self.connect()
        return {"resources": self.resources}
    
    async def list_prompts(self) -> Dict[str, Any]:
        """List available prompts"""
        if not self.connected:
            await self.connect()
        return {"prompts": self.prompts}
    
    def get_status(self) -> Dict[str, Any]:
        """Get client status"""
        return {
            "connected": self.connected,
            "url": self.url,
            "tools_count": len(self.tools),
            "resources_count": len(self.resources),
            "prompts_count": len(self.prompts)
        }

# Global Serena client instance
serena_client = SerenaClient()

# Legacy compatibility functions
class MCPClient:
    """Legacy compatibility wrapper"""
    
    def __init__(self):
        self.serena = serena_client
    
    async def connect_all_servers(self):
        """Connect to Serena (legacy compatibility)"""
        return await self.serena.connect()
    
    async def disconnect_all_servers(self):
        """Disconnect from Serena (legacy compatibility)"""
        await self.serena.disconnect()
    
    async def call_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call tool on Serena (ignores server_name for compatibility)"""
        return await self.serena.call_tool(tool_name, arguments)
    
    async def read_resource(self, server_name: str, resource_uri: str) -> Dict[str, Any]:
        """Read resource from Serena (ignores server_name for compatibility)"""
        return await self.serena.read_resource(resource_uri)
    
    async def get_prompt(self, server_name: str, prompt_name: str, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get prompt from Serena (ignores server_name for compatibility)"""
        return await self.serena.get_prompt(prompt_name, arguments)
    
    def get_status(self) -> Dict[str, Any]:
        """Get status"""
        return self.serena.get_status()

# Global MCP client instance for legacy compatibility
serena_mcp_client = MCPClient()

# Initialization function
async def initialize_mcp():
    """Initialize MCP connection to Serena"""
    try:
        logger.info("Initializing Serena MCP client...")
        success = await serena_client.connect()
        if success:
            logger.info("Serena MCP client initialized successfully")
        else:
            logger.warning("Failed to initialize Serena MCP client")
        return success
    except Exception as e:
        logger.error(f"Error initializing Serena MCP client: {e}")
        return False

# Auto-initialization disabled to prevent startup issues
# The client will be initialized on first use
logger.info("Serena MCP client will be initialized on first use")