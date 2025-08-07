"""
Configuration Management for Enhanced AI Agent System
Centralized configuration for MCP, agents, and system settings
"""

import os
import json
import yaml
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class AIProvider(Enum):
    OPENAI = "openai"
    CLAUDE = "claude"
    OPENROUTER = "openrouter"
    GEMINI = "gemini"
    GLM = "glm"


@dataclass
class SerenaServerConfig:
    """Serena server configuration"""
    enabled: bool = True
    host: str = "localhost"
    port: int = 8001
    max_connections: int = 100
    timeout: int = 30
    ssl_enabled: bool = False
    ssl_cert_path: Optional[str] = None
    ssl_key_path: Optional[str] = None


@dataclass
class SerenaClientConfig:
    """Serena client configuration"""
    enabled: bool = True
    auto_connect: bool = True
    connection_timeout: int = 10
    retry_attempts: int = 3
    retry_delay: int = 5
    default_servers: List[str] = field(default_factory=lambda: ["local_enhanced"])


@dataclass
class AgentConfig:
    """Agent system configuration"""
    max_concurrent_tasks: int = 10
    task_timeout: int = 300  # 5 minutes
    quality_threshold: int = 70
    enable_self_checking: bool = True
    enable_serena_integration: bool = True
    default_complexity: str = "moderate"
    default_quality_level: str = "production"


@dataclass
class CodeGenerationConfig:
    """Code generation configuration"""
    default_language: str = "python"
    validation_level: str = "standard"
    enable_auto_testing: bool = True
    max_improvement_iterations: int = 5
    quality_threshold: int = 80
    enable_security_checks: bool = True
    enable_performance_checks: bool = True


@dataclass
class BrowserAutomationConfig:
    """Browser automation configuration"""
    default_headless: bool = True
    default_timeout: int = 30
    max_steps: int = 25
    screenshot_enabled: bool = True
    screenshot_quality: int = 80


@dataclass
class DatabaseConfig:
    """Database configuration"""
    url: str = "mongodb://localhost:27017"
    database_name: str = "enhanced_ai_agent"
    connection_timeout: int = 10
    max_pool_size: int = 100


@dataclass
class SecurityConfig:
    """Security configuration"""
    enable_rate_limiting: bool = True
    max_requests_per_minute: int = 100
    enable_api_key_auth: bool = False
    allowed_origins: List[str] = field(default_factory=lambda: ["*"])
    enable_cors: bool = True


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: LogLevel = LogLevel.INFO
    file_path: Optional[str] = None
    max_file_size: int = 10485760  # 10MB
    backup_count: int = 5
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


@dataclass
class SystemConfig:
    """Main system configuration"""
    debug: bool = False
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    reload: bool = True
    
    # Component configurations
    serena_server: SerenaServerConfig = field(default_factory=SerenaServerConfig)
    serena_client: SerenaClientConfig = field(default_factory=SerenaClientConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)
    code_generation: CodeGenerationConfig = field(default_factory=CodeGenerationConfig)
    browser_automation: BrowserAutomationConfig = field(default_factory=BrowserAutomationConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    # AI Provider preferences
    preferred_providers: List[AIProvider] = field(default_factory=lambda: [AIProvider.OPENAI, AIProvider.OPENROUTER])
    
    # Feature flags
    features: Dict[str, bool] = field(default_factory=lambda: {
        "serena_integration": True,
        "self_checking_code": True,
        "marketplace": True,
        "advanced_agents": True,
        "browser_automation": True,
        "multi_provider_ai": True
    })


class ConfigManager:
    """Configuration manager for the enhanced AI agent system"""
    
    def __init__(self, config_dir: str = None):
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).parent / "configs"
        self.config_file = self.config_dir / "system_config.yaml"
        self.env_file = self.config_dir / ".env"
        
        # Ensure config directory exists
        self.config_dir.mkdir(exist_ok=True)
        
        # Load configuration
        self.config = self._load_config()
        
        # Apply environment overrides
        self._apply_env_overrides()
    
    def _load_config(self) -> SystemConfig:
        """Load configuration from file or create default"""
        
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config_data = yaml.safe_load(f)
                return self._dict_to_config(config_data)
            except Exception as e:
                logger.warning(f"Failed to load config file: {e}. Using defaults.")
        
        # Create default configuration
        config = SystemConfig()
        self.save_config(config)
        return config
    
    def _dict_to_config(self, data: Dict[str, Any]) -> SystemConfig:
        """Convert dictionary to SystemConfig"""
        
        # Handle nested configurations
        if 'serena_server' in data:
            data['serena_server'] = SerenaServerConfig(**data['serena_server'])
        if 'serena_client' in data:
            data['serena_client'] = SerenaClientConfig(**data['serena_client'])
        # Legacy support for old MCP configuration names
        if 'mcp_server' in data:
            data['serena_server'] = SerenaServerConfig(**data['mcp_server'])
            del data['mcp_server']
        if 'mcp_client' in data:
            data['serena_client'] = SerenaClientConfig(**data['mcp_client'])
            del data['mcp_client']
        if 'agents' in data:
            data['agents'] = AgentConfig(**data['agents'])
        if 'code_generation' in data:
            data['code_generation'] = CodeGenerationConfig(**data['code_generation'])
        if 'browser_automation' in data:
            data['browser_automation'] = BrowserAutomationConfig(**data['browser_automation'])
        if 'database' in data:
            data['database'] = DatabaseConfig(**data['database'])
        if 'security' in data:
            data['security'] = SecurityConfig(**data['security'])
        if 'logging' in data:
            if 'level' in data['logging']:
                data['logging']['level'] = LogLevel(data['logging']['level'])
            data['logging'] = LoggingConfig(**data['logging'])
        
        # Handle enums
        if 'preferred_providers' in data:
            data['preferred_providers'] = [AIProvider(p) for p in data['preferred_providers']]
        
        return SystemConfig(**data)
    
    def _config_to_dict(self, config: SystemConfig) -> Dict[str, Any]:
        """Convert SystemConfig to dictionary"""
        
        def convert_value(value):
            if hasattr(value, '__dict__'):
                return {k: convert_value(v) for k, v in value.__dict__.items()}
            elif isinstance(value, Enum):
                return value.value
            elif isinstance(value, list):
                return [convert_value(item) for item in value]
            else:
                return value
        
        return convert_value(config)
    
    def _apply_env_overrides(self):
        """Apply environment variable overrides"""
        
        # Load .env file if it exists
        if self.env_file.exists():
            try:
                with open(self.env_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key] = value
            except Exception as e:
                logger.warning(f"Failed to load .env file: {e}")
        
        # Apply environment overrides
        env_mappings = {
            'DEBUG': ('debug', bool),
            'ENVIRONMENT': ('environment', str),
            'HOST': ('host', str),
            'PORT': ('port', int),
            'MCP_SERVER_ENABLED': ('mcp_server.enabled', bool),
            'MCP_SERVER_PORT': ('mcp_server.port', int),
            'AGENT_MAX_TASKS': ('agents.max_concurrent_tasks', int),
            'CODE_QUALITY_THRESHOLD': ('code_generation.quality_threshold', int),
            'DATABASE_URL': ('database.url', str),
            'LOG_LEVEL': ('logging.level', str),
        }
        
        for env_key, (config_path, value_type) in env_mappings.items():
            env_value = os.getenv(env_key)
            if env_value is not None:
                try:
                    if value_type == bool:
                        parsed_value = env_value.lower() in ('true', '1', 'yes', 'on')
                    elif value_type == int:
                        parsed_value = int(env_value)
                    elif value_type == str:
                        parsed_value = env_value
                    else:
                        parsed_value = env_value
                    
                    # Set nested value
                    obj = self.config
                    path_parts = config_path.split('.')
                    for part in path_parts[:-1]:
                        obj = getattr(obj, part)
                    
                    if config_path.endswith('logging.level'):
                        parsed_value = LogLevel(parsed_value.upper())
                    
                    setattr(obj, path_parts[-1], parsed_value)
                    
                except (ValueError, AttributeError) as e:
                    logger.warning(f"Failed to apply environment override {env_key}: {e}")
    
    def save_config(self, config: SystemConfig = None):
        """Save configuration to file"""
        
        if config is None:
            config = self.config
        
        try:
            config_dict = self._config_to_dict(config)
            with open(self.config_file, 'w') as f:
                yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)
            
            logger.info(f"Configuration saved to {self.config_file}")
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
    
    def get_config(self) -> SystemConfig:
        """Get current configuration"""
        return self.config
    
    def update_config(self, updates: Dict[str, Any]):
        """Update configuration with new values"""
        
        def update_nested(obj, path, value):
            parts = path.split('.')
            for part in parts[:-1]:
                obj = getattr(obj, part)
            setattr(obj, parts[-1], value)
        
        for path, value in updates.items():
            try:
                update_nested(self.config, path, value)
            except AttributeError as e:
                logger.warning(f"Failed to update config path {path}: {e}")
        
        self.save_config()
    
    def reset_to_defaults(self):
        """Reset configuration to defaults"""
        self.config = SystemConfig()
        self.save_config()
        logger.info("Configuration reset to defaults")
    
    def export_config(self, format: str = "yaml") -> str:
        """Export configuration in specified format"""
        
        config_dict = self._config_to_dict(self.config)
        
        if format == "yaml":
            return yaml.dump(config_dict, default_flow_style=False, sort_keys=False)
        elif format == "json":
            return json.dumps(config_dict, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def create_sample_env_file(self):
        """Create sample .env file with common settings"""
        
        sample_env = """# Enhanced AI Agent System Configuration
# Copy this to .env and customize as needed

# Basic Settings
DEBUG=false
ENVIRONMENT=development
HOST=0.0.0.0
PORT=8000

# MCP Settings
MCP_SERVER_ENABLED=true
MCP_SERVER_PORT=8001

# Agent Settings
AGENT_MAX_TASKS=10
CODE_QUALITY_THRESHOLD=80

# Database Settings
DATABASE_URL=mongodb://localhost:27017

# Logging
LOG_LEVEL=INFO

# AI Provider API Keys
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
GOOGLE_API_KEY=your_google_api_key_here
GLM_API_KEY=your_glm_api_key_here

# Security (Optional)
ENABLE_API_KEY_AUTH=false
MAX_REQUESTS_PER_MINUTE=100
"""
        
        sample_env_file = self.config_dir / ".env.sample"
        try:
            with open(sample_env_file, 'w') as f:
                f.write(sample_env)
            logger.info(f"Sample .env file created at {sample_env_file}")
        except Exception as e:
            logger.error(f"Failed to create sample .env file: {e}")
    
    def validate_config(self) -> Dict[str, List[str]]:
        """Validate current configuration"""
        
        issues = {}
        
        # Validate ports
        if not (1 <= self.config.port <= 65535):
            issues.setdefault('system', []).append(f"Invalid port: {self.config.port}")
        
        if not (1 <= self.config.mcp_server.port <= 65535):
            issues.setdefault('mcp_server', []).append(f"Invalid MCP server port: {self.config.mcp_server.port}")
        
        # Validate timeouts
        if self.config.agents.task_timeout <= 0:
            issues.setdefault('agents', []).append("Task timeout must be positive")
        
        # Validate quality thresholds
        if not (0 <= self.config.code_generation.quality_threshold <= 100):
            issues.setdefault('code_generation', []).append("Quality threshold must be 0-100")
        
        # Validate file paths
        if self.config.logging.file_path and not Path(self.config.logging.file_path).parent.exists():
            issues.setdefault('logging', []).append("Log file directory does not exist")
        
        # Check SSL configuration
        if self.config.mcp_server.ssl_enabled:
            if not self.config.mcp_server.ssl_cert_path:
                issues.setdefault('mcp_server', []).append("SSL cert path required when SSL enabled")
            if not self.config.mcp_server.ssl_key_path:
                issues.setdefault('mcp_server', []).append("SSL key path required when SSL enabled")
        
        return issues


# Global configuration manager
config_manager = ConfigManager()

# Convenience function to get configuration
def get_config() -> SystemConfig:
    """Get the current system configuration"""
    return config_manager.get_config()

# Create sample configuration files on first run
def initialize_config():
    """Initialize configuration system"""
    config_manager.create_sample_env_file()
    
    # Validate configuration
    issues = config_manager.validate_config()
    if issues:
        logger.warning("Configuration validation issues found:")
        for section, section_issues in issues.items():
            for issue in section_issues:
                logger.warning(f"  {section}: {issue}")
    else:
        logger.info("Configuration validation passed")

# Initialize on import
initialize_config()