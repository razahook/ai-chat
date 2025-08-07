"""
MCP Server Marketplace
Provides marketplace functionality for discovering and managing MCP servers
"""

import asyncio
import json
import aiohttp
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timedelta
import logging
import hashlib
import os
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class ServerCategory(Enum):
    """MCP server categories"""
    CODE_ANALYSIS = "code_analysis"
    DEVELOPMENT_TOOLS = "development_tools"
    DATA_PROCESSING = "data_processing"
    WEB_AUTOMATION = "web_automation"
    AI_ENHANCEMENT = "ai_enhancement"
    SYSTEM_ADMINISTRATION = "system_administration"
    TESTING = "testing"
    SECURITY = "security"
    DOCUMENTATION = "documentation"
    UTILITY = "utility"


class ServerStatus(Enum):
    """Server status in marketplace"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    DEPRECATED = "deprecated"
    BETA = "beta"
    EXPERIMENTAL = "experimental"


@dataclass
class MCPServerInfo:
    """MCP server information"""
    id: str
    name: str
    description: str
    version: str
    author: str
    category: ServerCategory
    status: ServerStatus
    url: str
    websocket_url: str
    documentation_url: Optional[str] = None
    source_code_url: Optional[str] = None
    tags: List[str] = None
    rating: float = 0.0
    downloads: int = 0
    tools_count: int = 0
    resources_count: int = 0
    prompts_count: int = 0
    last_updated: datetime = None
    verified: bool = False
    free: bool = True
    requires_auth: bool = False
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.last_updated is None:
            self.last_updated = datetime.utcnow()


@dataclass 
class ServerCapabilities:
    """Server capabilities information"""
    tools: List[Dict[str, Any]]
    resources: List[Dict[str, Any]]
    prompts: List[Dict[str, Any]]
    features: List[str]
    requirements: List[str]
    limitations: List[str]


class MCPMarketplace:
    """MCP Server Marketplace"""
    
    def __init__(self):
        self.servers: Dict[str, MCPServerInfo] = {}
        self.server_capabilities: Dict[str, ServerCapabilities] = {}
        self.user_preferences: Dict[str, Any] = {}
        self.cache_ttl = timedelta(hours=1)
        self.last_cache_update = None
        
        # Initialize with built-in servers
        self._initialize_builtin_servers()
    
    def _initialize_builtin_servers(self):
        """Initialize marketplace with built-in MCP servers"""
        
        # Local enhanced server (our own implementation)
        local_server = MCPServerInfo(
            id="local_enhanced",
            name="Enhanced AI Agent MCP Server",
            description="Local MCP server with advanced code generation, architecture design, and debugging tools",
            version="1.0.0",
            author="Enhanced AI Agent System",
            category=ServerCategory.AI_ENHANCEMENT,
            status=ServerStatus.ACTIVE,
            url="ws://localhost:8001",
            websocket_url="ws://localhost:8001",
            documentation_url="http://localhost:8000/docs/mcp",
            tags=["code-generation", "architecture", "debugging", "local"],
            tools_count=4,
            resources_count=2,
            prompts_count=2,
            verified=True,
            free=True
        )
        
        self.servers[local_server.id] = local_server
        
        # Example community servers (these would be real in production)
        community_servers = [
            MCPServerInfo(
                id="code_analyzer_pro",
                name="Code Analyzer Pro",
                description="Advanced code analysis and quality assessment tools",
                version="2.1.0",
                author="DevTools Community",
                category=ServerCategory.CODE_ANALYSIS,
                status=ServerStatus.ACTIVE,
                url="wss://mcp-servers.example.com/code-analyzer",
                websocket_url="wss://mcp-servers.example.com/code-analyzer",
                documentation_url="https://docs.example.com/code-analyzer",
                source_code_url="https://github.com/example/code-analyzer-mcp",
                tags=["code-analysis", "quality", "metrics", "static-analysis"],
                rating=4.7,
                downloads=15420,
                tools_count=8,
                resources_count=3,
                prompts_count=5,
                verified=True,
                free=False,
                requires_auth=True
            ),
            
            MCPServerInfo(
                id="web_scraper_toolkit",
                name="Web Scraper Toolkit",
                description="Comprehensive web scraping and data extraction tools",
                version="1.5.2",
                author="WebTech Solutions",
                category=ServerCategory.WEB_AUTOMATION,
                status=ServerStatus.ACTIVE,
                url="wss://web-tools.example.com/scraper",
                websocket_url="wss://web-tools.example.com/scraper",
                documentation_url="https://web-tools.example.com/docs",
                tags=["web-scraping", "data-extraction", "automation"],
                rating=4.3,
                downloads=8950,
                tools_count=12,
                resources_count=5,
                prompts_count=7,
                verified=True,
                free=True
            ),
            
            MCPServerInfo(
                id="security_audit_suite",
                name="Security Audit Suite",
                description="Security analysis and vulnerability assessment tools",
                version="3.0.1",
                author="CyberSec Labs",
                category=ServerCategory.SECURITY,
                status=ServerStatus.ACTIVE,
                url="wss://security.example.com/audit-suite",
                websocket_url="wss://security.example.com/audit-suite",
                documentation_url="https://security.example.com/docs",
                tags=["security", "vulnerability", "audit", "compliance"],
                rating=4.9,
                downloads=5230,
                tools_count=15,
                resources_count=8,
                prompts_count=10,
                verified=True,
                free=False,
                requires_auth=True
            ),
            
            MCPServerInfo(
                id="data_processor_community",
                name="Data Processor Community Edition",
                description="Open-source data processing and transformation tools",
                version="1.2.0",
                author="Data Community",
                category=ServerCategory.DATA_PROCESSING,
                status=ServerStatus.ACTIVE,
                url="wss://community.dataproc.org/mcp",
                websocket_url="wss://community.dataproc.org/mcp",
                documentation_url="https://community.dataproc.org/docs",
                source_code_url="https://github.com/dataproc/community-mcp",
                tags=["data-processing", "etl", "transformation", "open-source"],
                rating=4.1,
                downloads=12750,
                tools_count=10,
                resources_count=4,
                prompts_count=6,
                verified=True,
                free=True
            ),
            
            MCPServerInfo(
                id="ai_model_enhancer",
                name="AI Model Enhancer",
                description="Tools for AI model optimization and enhancement",
                version="2.3.0",
                author="AITech Research",
                category=ServerCategory.AI_ENHANCEMENT,
                status=ServerStatus.BETA,
                url="wss://aitech.example.com/enhancer",
                websocket_url="wss://aitech.example.com/enhancer",
                documentation_url="https://aitech.example.com/docs",
                tags=["ai", "machine-learning", "optimization", "beta"],
                rating=4.5,
                downloads=3420,
                tools_count=6,
                resources_count=3,
                prompts_count=8,
                verified=False,
                free=True
            ),
            
            MCPServerInfo(
                id="documentation_generator",
                name="Documentation Generator",
                description="Automated documentation generation and maintenance tools",
                version="1.8.0",
                author="DocTech Solutions",
                category=ServerCategory.DOCUMENTATION,
                status=ServerStatus.ACTIVE,
                url="wss://docgen.example.com/mcp",
                websocket_url="wss://docgen.example.com/mcp",
                documentation_url="https://docgen.example.com/help",
                tags=["documentation", "generation", "automation", "markdown"],
                rating=4.2,
                downloads=7890,
                tools_count=7,
                resources_count=2,
                prompts_count=4,
                verified=True,
                free=True
            )
        ]
        
        for server in community_servers:
            self.servers[server.id] = server
    
    def get_all_servers(self, 
                       category: Optional[ServerCategory] = None,
                       status: Optional[ServerStatus] = None,
                       verified_only: bool = False,
                       free_only: bool = False) -> List[MCPServerInfo]:
        """Get all servers with optional filtering"""
        
        servers = list(self.servers.values())
        
        if category:
            servers = [s for s in servers if s.category == category]
        
        if status:
            servers = [s for s in servers if s.status == status]
        
        if verified_only:
            servers = [s for s in servers if s.verified]
        
        if free_only:
            servers = [s for s in servers if s.free]
        
        # Sort by rating and downloads
        servers.sort(key=lambda s: (s.rating, s.downloads), reverse=True)
        
        return servers
    
    def search_servers(self, 
                      query: str,
                      category: Optional[ServerCategory] = None,
                      tags: Optional[List[str]] = None) -> List[MCPServerInfo]:
        """Search servers by query, category, and tags"""
        
        query_lower = query.lower()
        results = []
        
        for server in self.servers.values():
            score = 0
            
            # Name and description matching
            if query_lower in server.name.lower():
                score += 10
            if query_lower in server.description.lower():
                score += 5
            
            # Tag matching
            if tags:
                matching_tags = set(tags) & set(server.tags)
                score += len(matching_tags) * 3
            
            # Category matching
            if category and server.category == category:
                score += 5
            
            # Author matching
            if query_lower in server.author.lower():
                score += 2
            
            if score > 0:
                results.append((server, score))
        
        # Sort by relevance score
        results.sort(key=lambda x: x[1], reverse=True)
        return [server for server, score in results]
    
    def get_server_by_id(self, server_id: str) -> Optional[MCPServerInfo]:
        """Get server by ID"""
        return self.servers.get(server_id)
    
    def get_servers_by_category(self, category: ServerCategory) -> List[MCPServerInfo]:
        """Get servers by category"""
        return [s for s in self.servers.values() if s.category == category]
    
    def get_featured_servers(self, limit: int = 6) -> List[MCPServerInfo]:
        """Get featured servers (highly rated and verified)"""
        featured = [
            s for s in self.servers.values() 
            if s.verified and s.rating >= 4.0 and s.status == ServerStatus.ACTIVE
        ]
        featured.sort(key=lambda s: (s.rating, s.downloads), reverse=True)
        return featured[:limit]
    
    def get_popular_servers(self, limit: int = 10) -> List[MCPServerInfo]:
        """Get popular servers by download count"""
        popular = list(self.servers.values())
        popular.sort(key=lambda s: s.downloads, reverse=True)
        return popular[:limit]
    
    def get_recent_servers(self, days: int = 30, limit: int = 10) -> List[MCPServerInfo]:
        """Get recently updated servers"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        recent = [
            s for s in self.servers.values() 
            if s.last_updated and s.last_updated > cutoff_date
        ]
        recent.sort(key=lambda s: s.last_updated, reverse=True)
        return recent[:limit]
    
    async def get_server_capabilities(self, server_id: str) -> Optional[ServerCapabilities]:
        """Get detailed server capabilities"""
        
        if server_id not in self.servers:
            return None
        
        # Check cache first
        if server_id in self.server_capabilities:
            return self.server_capabilities[server_id]
        
        server = self.servers[server_id]
        
        # For local server, we can get capabilities directly
        if server_id == "local_enhanced":
            from mcp_server import mcp_server
            status = mcp_server.get_status()
            
            capabilities = ServerCapabilities(
                tools=[
                    {"name": tool_name, "description": f"Tool: {tool_name}"} 
                    for tool_name in status.get("available_tools", [])
                ],
                resources=[
                    {"uri": resource_uri, "description": f"Resource: {resource_uri}"} 
                    for resource_uri in status.get("available_resources", [])
                ],
                prompts=[
                    {"name": prompt_name, "description": f"Prompt: {prompt_name}"} 
                    for prompt_name in status.get("available_prompts", [])
                ],
                features=["Code Generation", "Architecture Design", "Error Analysis", "Self-Checking"],
                requirements=["Python 3.8+", "FastAPI", "WebSocket support"],
                limitations=["Local execution only", "Limited to configured AI providers"]
            )
            
            self.server_capabilities[server_id] = capabilities
            return capabilities
        
        # For remote servers, we would need to fetch capabilities
        # This is a placeholder implementation
        capabilities = ServerCapabilities(
            tools=[],
            resources=[],
            prompts=[],
            features=["Remote execution", "Cloud-based"],
            requirements=["Internet connection", "API key (if required)"],
            limitations=["Network dependent", "May have usage limits"]
        )
        
        self.server_capabilities[server_id] = capabilities
        return capabilities
    
    def add_server(self, server_info: MCPServerInfo) -> bool:
        """Add a new server to the marketplace"""
        
        # Validate server info
        if not self._validate_server_info(server_info):
            return False
        
        # Generate ID if not provided
        if not server_info.id:
            server_info.id = self._generate_server_id(server_info.name, server_info.author)
        
        # Check for duplicates
        if server_info.id in self.servers:
            return False
        
        self.servers[server_info.id] = server_info
        logger.info(f"Added server to marketplace: {server_info.name}")
        return True
    
    def update_server(self, server_id: str, updates: Dict[str, Any]) -> bool:
        """Update server information"""
        
        if server_id not in self.servers:
            return False
        
        server = self.servers[server_id]
        
        # Update allowed fields
        allowed_fields = {
            'description', 'version', 'status', 'documentation_url', 
            'source_code_url', 'tags', 'last_updated'
        }
        
        for field, value in updates.items():
            if field in allowed_fields and hasattr(server, field):
                setattr(server, field, value)
        
        server.last_updated = datetime.utcnow()
        logger.info(f"Updated server: {server.name}")
        return True
    
    def remove_server(self, server_id: str) -> bool:
        """Remove server from marketplace"""
        
        if server_id not in self.servers:
            return False
        
        server_name = self.servers[server_id].name
        del self.servers[server_id]
        
        # Also remove cached capabilities
        if server_id in self.server_capabilities:
            del self.server_capabilities[server_id]
        
        logger.info(f"Removed server from marketplace: {server_name}")
        return True
    
    def _validate_server_info(self, server_info: MCPServerInfo) -> bool:
        """Validate server information"""
        
        # Required fields
        required_fields = ['name', 'description', 'version', 'author', 'url']
        for field in required_fields:
            if not getattr(server_info, field):
                logger.error(f"Missing required field: {field}")
                return False
        
        # Validate URL
        try:
            parsed_url = urlparse(server_info.url)
            if not parsed_url.scheme or not parsed_url.netloc:
                logger.error(f"Invalid URL: {server_info.url}")
                return False
        except Exception:
            logger.error(f"Invalid URL format: {server_info.url}")
            return False
        
        return True
    
    def _generate_server_id(self, name: str, author: str) -> str:
        """Generate unique server ID"""
        combined = f"{name}_{author}_{datetime.utcnow().isoformat()}"
        return hashlib.md5(combined.encode()).hexdigest()[:16]
    
    def get_categories(self) -> List[Dict[str, Any]]:
        """Get all available categories with counts"""
        category_counts = {}
        
        for server in self.servers.values():
            category = server.category
            if category not in category_counts:
                category_counts[category] = 0
            category_counts[category] += 1
        
        categories = []
        for category, count in category_counts.items():
            categories.append({
                "id": category.value,
                "name": category.value.replace("_", " ").title(),
                "count": count
            })
        
        categories.sort(key=lambda x: x["count"], reverse=True)
        return categories
    
    def get_tags(self) -> List[Dict[str, Any]]:
        """Get all available tags with counts"""
        tag_counts = {}
        
        for server in self.servers.values():
            for tag in server.tags:
                if tag not in tag_counts:
                    tag_counts[tag] = 0
                tag_counts[tag] += 1
        
        tags = []
        for tag, count in tag_counts.items():
            tags.append({
                "name": tag,
                "count": count
            })
        
        tags.sort(key=lambda x: x["count"], reverse=True)
        return tags
    
    def get_marketplace_stats(self) -> Dict[str, Any]:
        """Get marketplace statistics"""
        servers = list(self.servers.values())
        
        return {
            "total_servers": len(servers),
            "active_servers": len([s for s in servers if s.status == ServerStatus.ACTIVE]),
            "verified_servers": len([s for s in servers if s.verified]),
            "free_servers": len([s for s in servers if s.free]),
            "categories": len(set(s.category for s in servers)),
            "total_downloads": sum(s.downloads for s in servers),
            "average_rating": sum(s.rating for s in servers) / len(servers) if servers else 0,
            "total_tools": sum(s.tools_count for s in servers),
            "total_resources": sum(s.resources_count for s in servers),
            "total_prompts": sum(s.prompts_count for s in servers)
        }
    
    async def test_server_connection(self, server_id: str) -> Dict[str, Any]:
        """Test connection to a server"""
        
        if server_id not in self.servers:
            return {"success": False, "error": "Server not found"}
        
        server = self.servers[server_id]
        
        try:
            # For WebSocket servers, test WebSocket connection
            if server.websocket_url.startswith(('ws://', 'wss://')):
                import websockets
                
                async with websockets.connect(server.websocket_url, timeout=10) as websocket:
                    # Try to send an initialize message
                    init_message = {
                        "jsonrpc": "2.0",
                        "id": "test",
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "Marketplace Test", "version": "1.0.0"}
                        }
                    }
                    
                    await websocket.send(json.dumps(init_message))
                    response = await asyncio.wait_for(websocket.recv(), timeout=5)
                    
                    response_data = json.loads(response)
                    
                    return {
                        "success": True,
                        "server_id": server_id,
                        "server_name": server.name,
                        "response_time": "< 5s",
                        "server_info": response_data.get("result", {}).get("serverInfo", {}),
                        "capabilities": response_data.get("result", {}).get("capabilities", {})
                    }
            
            # For HTTP servers, test HTTP connection
            else:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(server.url) as response:
                        return {
                            "success": response.status == 200,
                            "server_id": server_id,
                            "server_name": server.name,
                            "status_code": response.status,
                            "response_time": "< 10s"
                        }
        
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "Connection timeout",
                "server_id": server_id,
                "server_name": server.name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "server_id": server_id,
                "server_name": server.name
            }
    
    def export_server_list(self, format: str = "json") -> str:
        """Export server list in specified format"""
        
        servers_data = [asdict(server) for server in self.servers.values()]
        
        if format == "json":
            return json.dumps(servers_data, indent=2, default=str)
        elif format == "csv":
            # Simple CSV export
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow(['ID', 'Name', 'Description', 'Version', 'Author', 'Category', 'Status', 'URL', 'Rating', 'Downloads'])
            
            # Data
            for server in self.servers.values():
                writer.writerow([
                    server.id, server.name, server.description, server.version,
                    server.author, server.category.value, server.status.value,
                    server.url, server.rating, server.downloads
                ])
            
            return output.getvalue()
        
        return json.dumps(servers_data, indent=2, default=str)


# Global marketplace instance
mcp_marketplace = MCPMarketplace()