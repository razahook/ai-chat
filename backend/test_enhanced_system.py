"""
Comprehensive Test Suite for Enhanced AI Agent System
Tests MCP integration, enhanced agents, self-checking code, and marketplace
"""

import pytest
import asyncio
import json
from typing import Dict, Any
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock

# Test the MCP Server
class TestMCPServer:
    """Test MCP server functionality"""
    
    @pytest.fixture
    async def mcp_server(self):
        """Create MCP server for testing"""
        from mcp_server import MCPServer
        server = MCPServer("Test MCP Server", "1.0.0")
        yield server
        # Cleanup
        if server.server:
            await server.stop_server()
    
    @pytest.mark.asyncio
    async def test_server_initialization(self, mcp_server):
        """Test MCP server initialization"""
        assert mcp_server.name == "Test MCP Server"
        assert mcp_server.version == "1.0.0"
        assert len(mcp_server.tools) > 0
        assert len(mcp_server.resources) > 0
        assert len(mcp_server.prompts) > 0
    
    @pytest.mark.asyncio
    async def test_code_generation_tool(self, mcp_server):
        """Test code generation tool"""
        params = {
            "language": "python",
            "specification": "Create a simple calculator function",
            "style": "clean"
        }
        
        with patch('mcp_server.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value="def calculator(a, b, op):\n    if op == '+':\n        return a + b"
            )
            
            result = await mcp_server._handle_code_generation(params)
            
            assert result["success"] is True
            assert "def calculator" in result["code"]
            assert result["language"] == "python"
    
    @pytest.mark.asyncio
    async def test_code_validation_tool(self, mcp_server):
        """Test code validation tool"""
        params = {
            "code": "def test():\n    return 'hello'",
            "language": "python",
            "checks": ["syntax", "style"]
        }
        
        result = await mcp_server._handle_code_validation(params)
        
        assert result["success"] is True
        assert result["language"] == "python"
        assert "issues" in result
        assert "score" in result
    
    @pytest.mark.asyncio
    async def test_architecture_design_tool(self, mcp_server):
        """Test architecture design tool"""
        params = {
            "requirements": "Build a web application with user authentication",
            "constraints": ["budget-friendly", "scalable"],
            "scale": "medium"
        }
        
        with patch('mcp_server.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value="Architecture design for web app with auth..."
            )
            
            result = await mcp_server._handle_architecture_design(params)
            
            assert result["success"] is True
            assert result["requirements"] == params["requirements"]
            assert "design" in result
    
    @pytest.mark.asyncio
    async def test_error_analysis_tool(self, mcp_server):
        """Test error analysis tool"""
        params = {
            "error_message": "AttributeError: 'NoneType' object has no attribute 'method'",
            "code_context": "result = obj.method()",
            "stack_trace": "Traceback..."
        }
        
        with patch('mcp_server.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value="Root cause: obj is None. Solution: Add null check."
            )
            
            result = await mcp_server._handle_error_analysis(params)
            
            assert result["success"] is True
            assert result["error_message"] == params["error_message"]
            assert "analysis" in result


class TestMCPClient:
    """Test MCP client functionality"""
    
    @pytest.fixture
    def serena_client(self):
        """Create Serena client for testing"""
        from serena_client import MCPClient
        client = MCPClient()
        return client
    
    def test_client_initialization(self, serena_client):
        """Test Serena client initialization"""
        assert len(serena_client.connections) > 0
        assert "local_enhanced" in serena_client.connections
    
    def test_add_server(self, serena_client):
        """Test adding a server to client"""
        serena_client.add_server(
            "test_server",
            "ws://localhost:8002",
            "Test server",
            enabled=True
        )
        
        assert "test_server" in serena_client.connections
        assert serena_client.connections["test_server"].url == "ws://localhost:8002"
    
    def test_remove_server(self, serena_client):
        """Test removing a server from client"""
        serena_client.add_server("temp_server", "ws://localhost:8003", "Temp server")
        assert "temp_server" in serena_client.connections
        
        serena_client.remove_server("temp_server")
        assert "temp_server" not in serena_client.connections
    
    def test_get_status(self, serena_client):
        """Test getting client status"""
        status = serena_client.get_status()
        
        assert "total_servers" in status
        assert "connected_servers" in status
        assert "servers" in status
        assert status["total_servers"] >= 1


class TestEnhancedAgentSystem:
    """Test enhanced agent system"""
    
    @pytest.fixture
    def enhanced_orchestrator(self):
        """Create enhanced orchestrator for testing"""
        from enhanced_agent_system import EnhancedAgentOrchestrator
        return EnhancedAgentOrchestrator()
    
    def test_orchestrator_initialization(self, enhanced_orchestrator):
        """Test enhanced orchestrator initialization"""
        assert enhanced_orchestrator.architect is not None
        assert enhanced_orchestrator.coder is not None
        assert enhanced_orchestrator.debugger is not None
        assert enhanced_orchestrator.browser is not None
    
    def test_mode_detection(self, enhanced_orchestrator):
        """Test automatic mode detection"""
        from enhanced_agent_system import AgentMode
        
        # Test architecture detection
        arch_description = "design a system architecture for microservices"
        mode = enhanced_orchestrator.detect_agent_mode(arch_description)
        assert mode == AgentMode.ARCHITECT
        
        # Test coding detection
        code_description = "implement a function to calculate fibonacci"
        mode = enhanced_orchestrator.detect_agent_mode(code_description)
        assert mode == AgentMode.CODER
        
        # Test debugging detection
        debug_description = "fix this error: AttributeError in my code"
        mode = enhanced_orchestrator.detect_agent_mode(debug_description)
        assert mode == AgentMode.DEBUGGER
        
        # Test browser detection
        browser_description = "navigate to google.com and search for python"
        mode = enhanced_orchestrator.detect_agent_mode(browser_description)
        assert mode == AgentMode.BROWSER
    
    @pytest.mark.asyncio
    async def test_architect_agent(self, enhanced_orchestrator):
        """Test architect agent functionality"""
        from enhanced_agent_system import EnhancedTask, AgentMode, TaskComplexity, CodeQuality
        
        task = EnhancedTask(
            id="test_arch",
            description="Design a REST API for user management",
            mode=AgentMode.ARCHITECT,
            complexity=TaskComplexity.MODERATE,
            quality_level=CodeQuality.PRODUCTION
        )
        
        with patch('enhanced_agent_system.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value='{"analysis": "API design", "components": ["auth", "users"]}'
            )
            
            result = await enhanced_orchestrator.architect.process_task(task)
            
            assert result["success"] is True
            assert result["mode"] == "architect"
            assert "deliverables" in result
    
    @pytest.mark.asyncio
    async def test_coder_agent(self, enhanced_orchestrator):
        """Test coder agent functionality"""
        from enhanced_agent_system import EnhancedTask, AgentMode, TaskComplexity, CodeQuality
        
        task = EnhancedTask(
            id="test_code",
            description="Create a Python function to validate email addresses",
            mode=AgentMode.CODER,
            complexity=TaskComplexity.SIMPLE,
            quality_level=CodeQuality.PRODUCTION
        )
        
        with patch('enhanced_agent_system.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value="import re\n\ndef validate_email(email):\n    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'\n    return re.match(pattern, email) is not None"
            )
            
            result = await enhanced_orchestrator.coder.process_task(task)
            
            assert result["success"] is True
            assert result["mode"] == "coder"
            assert "code" in result
            assert result["language"] == "python"
    
    @pytest.mark.asyncio
    async def test_debugger_agent(self, enhanced_orchestrator):
        """Test debugger agent functionality"""
        from enhanced_agent_system import EnhancedTask, AgentMode, TaskComplexity, CodeQuality
        
        task = EnhancedTask(
            id="test_debug",
            description="IndexError: list index out of range",
            mode=AgentMode.DEBUGGER,
            complexity=TaskComplexity.SIMPLE,
            quality_level=CodeQuality.PRODUCTION,
            context={"code": "items[5]", "list_length": 3}
        )
        
        with patch('enhanced_agent_system.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value="Root cause: Accessing index 5 in list of length 3. Add bounds checking."
            )
            
            result = await enhanced_orchestrator.debugger.process_task(task)
            
            assert result["success"] is True
            assert result["mode"] == "debugger"
            assert "analysis" in result


class TestSelfCheckingCode:
    """Test self-checking code generation"""
    
    @pytest.fixture
    def code_generator(self):
        """Create self-checking code generator for testing"""
        from self_checking_code import SelfCheckingCodeGenerator
        return SelfCheckingCodeGenerator()
    
    @pytest.mark.asyncio
    async def test_python_syntax_validation(self, code_generator):
        """Test Python syntax validation"""
        # Valid Python code
        valid_code = "def hello():\n    return 'Hello, World!'"
        errors = await code_generator._validate_python_syntax(valid_code)
        assert len(errors) == 0
        
        # Invalid Python code
        invalid_code = "def hello(\n    return 'Hello'"
        errors = await code_generator._validate_python_syntax(invalid_code)
        assert len(errors) > 0
        assert errors[0]["type"] == "syntax_error"
    
    @pytest.mark.asyncio
    async def test_python_style_validation(self, code_generator):
        """Test Python style validation"""
        # Code with style issues
        bad_style_code = "def hello():    \n" + "    " + "x" * 100 + "\n    return x"
        issues = await code_generator._validate_python_style(bad_style_code)
        
        # Should find line too long and trailing whitespace
        assert len(issues) >= 1
        assert any(issue["type"] == "line_too_long" for issue in issues)
    
    @pytest.mark.asyncio
    async def test_python_security_validation(self, code_generator):
        """Test Python security validation"""
        # Code with security issues
        unsafe_code = "import os\nresult = eval(user_input)\nos.system('rm -rf /')"
        issues = await code_generator._validate_python_security(unsafe_code)
        
        assert len(issues) >= 2  # eval and os.system
        assert any("eval" in issue["message"] for issue in issues)
        assert any("os.system" in issue["message"] for issue in issues)
    
    @pytest.mark.asyncio
    async def test_code_quality_metrics(self, code_generator):
        """Test code quality metrics calculation"""
        code = '''
def fibonacci(n):
    """Calculate fibonacci number recursively."""
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
'''
        
        metrics = code_generator._calculate_quality_metrics(code, [], [], [], [])
        
        assert metrics.complexity_score > 0
        assert metrics.maintainability_score > 0
        assert metrics.documentation_score > 0
        assert metrics.overall_score > 0
    
    @pytest.mark.asyncio
    async def test_generate_and_validate_code(self, code_generator):
        """Test complete code generation and validation process"""
        with patch('self_checking_code.get_ai_model_manager_instance') as mock_ai:
            mock_ai.return_value.get_simple_completion = AsyncMock(
                return_value='def add(a, b):\n    """Add two numbers."""\n    return a + b'
            )
            
            from self_checking_code import ValidationLevel, TestType
            
            result = await code_generator.generate_and_validate_code(
                "Create a function to add two numbers",
                "python",
                ValidationLevel.STANDARD,
                [TestType.UNIT],
                {"requirements": ["must handle integers"]}
            )
            
            assert result["success"] is True
            assert result["language"] == "python"
            assert "code" in result
            assert "validation" in result


class TestMCPMarketplace:
    """Test MCP marketplace functionality"""
    
    @pytest.fixture
    def marketplace(self):
        """Create marketplace for testing"""
        from mcp_marketplace import MCPMarketplace
        return MCPMarketplace()
    
    def test_marketplace_initialization(self, marketplace):
        """Test marketplace initialization with built-in servers"""
        assert len(marketplace.servers) > 0
        assert "local_enhanced" in marketplace.servers
    
    def test_get_all_servers(self, marketplace):
        """Test getting all servers"""
        servers = marketplace.get_all_servers()
        assert len(servers) > 0
        
        # Test with filters
        from mcp_marketplace import ServerCategory, ServerStatus
        
        active_servers = marketplace.get_all_servers(status=ServerStatus.ACTIVE)
        assert all(s.status == ServerStatus.ACTIVE for s in active_servers)
        
        verified_servers = marketplace.get_all_servers(verified_only=True)
        assert all(s.verified for s in verified_servers)
    
    def test_search_servers(self, marketplace):
        """Test server search functionality"""
        # Search by name
        results = marketplace.search_servers("Enhanced")
        assert len(results) > 0
        assert any("Enhanced" in server.name for server in results)
        
        # Search by description
        results = marketplace.search_servers("code")
        assert len(results) > 0
    
    def test_add_remove_server(self, marketplace):
        """Test adding and removing servers"""
        from mcp_marketplace import MCPServerInfo, ServerCategory, ServerStatus
        from datetime import datetime
        
        new_server = MCPServerInfo(
            id="test_server",
            name="Test Server",
            description="A test server",
            version="1.0.0",
            author="Test Author",
            category=ServerCategory.UTILITY,
            status=ServerStatus.ACTIVE,
            url="ws://localhost:8002",
            websocket_url="ws://localhost:8002"
        )
        
        # Add server
        success = marketplace.add_server(new_server)
        assert success is True
        assert "test_server" in marketplace.servers
        
        # Remove server
        success = marketplace.remove_server("test_server")
        assert success is True
        assert "test_server" not in marketplace.servers
    
    def test_get_marketplace_stats(self, marketplace):
        """Test marketplace statistics"""
        stats = marketplace.get_marketplace_stats()
        
        assert "total_servers" in stats
        assert "active_servers" in stats
        assert "verified_servers" in stats
        assert "categories" in stats
        assert stats["total_servers"] > 0
    
    def test_get_categories(self, marketplace):
        """Test getting categories"""
        categories = marketplace.get_categories()
        
        assert len(categories) > 0
        assert all("id" in cat for cat in categories)
        assert all("name" in cat for cat in categories)
        assert all("count" in cat for cat in categories)


class TestConfiguration:
    """Test configuration management"""
    
    @pytest.fixture
    def config_manager(self):
        """Create config manager for testing"""
        from config import ConfigManager
        # Use temporary directory for test config
        import tempfile
        temp_dir = tempfile.mkdtemp()
        return ConfigManager(temp_dir)
    
    def test_config_initialization(self, config_manager):
        """Test config manager initialization"""
        config = config_manager.get_config()
        
        assert config.debug is False
        assert config.environment == "development"
        assert config.port == 8000
        assert config.mcp_server.enabled is True
        assert config.agents.max_concurrent_tasks == 10
    
    def test_config_validation(self, config_manager):
        """Test configuration validation"""
        issues = config_manager.validate_config()
        
        # Default config should be valid
        assert len(issues) == 0
        
        # Test invalid config
        config_manager.update_config({"port": -1})
        issues = config_manager.validate_config()
        assert len(issues) > 0
        assert "system" in issues
    
    def test_config_update(self, config_manager):
        """Test configuration updates"""
        updates = {
            "debug": True,
            "agents.max_concurrent_tasks": 20,
            "mcp_server.port": 8002
        }
        
        config_manager.update_config(updates)
        config = config_manager.get_config()
        
        assert config.debug is True
        assert config.agents.max_concurrent_tasks == 20
        assert config.mcp_server.port == 8002
    
    def test_config_export(self, config_manager):
        """Test configuration export"""
        yaml_export = config_manager.export_config("yaml")
        json_export = config_manager.export_config("json")
        
        assert isinstance(yaml_export, str)
        assert isinstance(json_export, str)
        assert len(yaml_export) > 0
        assert len(json_export) > 0
        
        # Should be valid JSON
        import json as json_module
        parsed_json = json_module.loads(json_export)
        assert "debug" in parsed_json


class TestIntegration:
    """Integration tests for the complete system"""
    
    @pytest.mark.asyncio
    async def test_mcp_integration_flow(self):
        """Test complete MCP integration flow"""
        # This would test the full flow from client to server
        # In a real scenario, we'd start both server and client
        pass
    
    @pytest.mark.asyncio
    async def test_enhanced_agent_with_mcp(self):
        """Test enhanced agents using MCP tools"""
        # This would test agents using MCP tools for enhanced capabilities
        pass
    
    @pytest.mark.asyncio
    async def test_self_checking_code_integration(self):
        """Test self-checking code generation in agent workflow"""
        # This would test the complete workflow from task to validated code
        pass


# Utility functions for testing
def create_test_config():
    """Create test configuration"""
    return {
        "debug": True,
        "environment": "test",
        "port": 8001,
        "mcp_server": {"enabled": True, "port": 8002},
        "agents": {"max_concurrent_tasks": 5}
    }


def create_mock_ai_response(content: str):
    """Create mock AI response"""
    async def mock_completion(*args, **kwargs):
        return content
    return mock_completion


# Test fixtures and utilities
@pytest.fixture
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_ai_manager():
    """Mock AI manager for testing"""
    with patch('ai_model_manager.get_ai_model_manager_instance') as mock:
        mock_instance = Mock()
        mock_instance.get_simple_completion = AsyncMock(return_value="Test response")
        mock.return_value = mock_instance
        yield mock_instance


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])