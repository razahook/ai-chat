#!/usr/bin/env python3
"""
Autonomous Browser Agent - Self-contained browser automation service
Creates its own environment, installs dependencies, and handles browser tasks end-to-end
Integrates with browser-use package for advanced browser automation
"""

import os
import sys
import subprocess
import asyncio
import json
import tempfile
import venv
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional, AsyncGenerator
import shutil

class AutonomousBrowserAgent:
    """Self-contained browser automation agent that manages its own environment"""
    
    def __init__(self, base_dir: Optional[str] = None):
        print(f"[DEBUG] AutonomousBrowserAgent loaded from: {__file__}")
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent
        self.env_dir = self.base_dir / "browser_agent_env"
        
        # Handle Windows/Linux path differences
        scripts_dir = "Scripts" if os.name == "nt" else "bin"
        self.python_exe = self.env_dir / scripts_dir / ("python.exe" if os.name == "nt" else "python")
        self.pip_exe = self.env_dir / scripts_dir / ("pip.exe" if os.name == "nt" else "pip")
        self.playwright_exe = self.env_dir / scripts_dir / ("playwright.exe" if os.name == "nt" else "playwright")
        
        self.env_vars = {}
        self.is_setup = False
        self.logger = self._setup_logging()
        
        # Browser-use specific configurations
        self.session_data = {}
        self.active_sessions = {}
        
    def _setup_logging(self):
        """Setup logging for the browser agent"""
        logger = logging.getLogger("AutonomousBrowserAgent")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
        
    def setup_environment(self):
        """Create and configure the isolated environment"""
        self.logger.info("🔧 Setting up autonomous browser environment...")
        
        try:
            # Create virtual environment if it doesn't exist
            if not self.env_dir.exists():
                self.logger.info(f"📦 Creating virtual environment at {self.env_dir}")
                venv.create(self.env_dir, with_pip=True)
                
                # Wait a moment for filesystem to sync
                time.sleep(2)
            
            # Upgrade pip first
            self.logger.info("⬆️ Upgrading pip...")
            self._run_command([str(self.pip_exe), "install", "--upgrade", "pip"])
            
            # Install required packages in specific order
            core_packages = [
                "setuptools>=65.0.0",
                "wheel>=0.38.0", 
                "playwright>=1.52.0",
                "openai>=1.97.0",
                "python-dotenv>=1.0.0",
            ]
            
            browser_packages = [
                "browser-use>=0.1.0",
            ]
            
            optional_packages = [
                "aiofiles>=24.1.0",
                "fastapi>=0.100.0",
                "uvicorn>=0.23.0",
                "requests>=2.31.0",
                "beautifulsoup4>=4.12.0",
                "selenium>=4.15.0"
            ]
            
            # Install packages in stages
            self._install_packages(core_packages, "Core packages")
            self._install_packages(browser_packages, "Browser automation packages")
            self._install_packages(optional_packages, "Optional packages")
            
            # Install playwright browsers
            self.logger.info(" Installing Playwright browsers...")
            result = self._run_command([str(self.playwright_exe), "install", "chromium"])
            if result.returncode != 0:
                self.logger.warning("Failed to install chromium, trying with --with-deps...")
                self._run_command([str(self.playwright_exe), "install", "chromium", "--with-deps"])
            
            # Load environment variables
            self._load_env_vars()
            
            # Verify installation
            if self._verify_installation():
                self.is_setup = True
                self.logger.info("✅ Environment setup complete!")
            else:
                self.logger.error("❌ Environment setup verification failed!")
                
        except Exception as e:
            self.logger.error(f"❌ Environment setup failed: {str(e)}")
            raise
        
    def _install_packages(self, packages: list, stage_name: str = "packages"):
        """Install Python packages in the isolated environment"""
        self.logger.info(f"📋 Installing {stage_name}...")
        
        for package in packages:
            self.logger.info(f"  📦 Installing {package}...")
            result = self._run_command([
                str(self.pip_exe), "install", package, 
                "--no-cache-dir", "--timeout", "120"
            ])
            if result.returncode != 0:
                self.logger.warning(f"⚠️  Warning: Failed to install {package}")
                self.logger.debug(f"Error output: {result.stderr}")
            else:
                self.logger.info(f"  ✅ Successfully installed {package}")
    
    def _verify_installation(self) -> bool:
        """Verify that all required packages are installed correctly"""
        self.logger.info("🔍 Verifying installation...")
        
        required_packages = ["browser_use", "playwright", "openai"]
        
        for package in required_packages:
            result = self._run_command([
                str(self.python_exe), "-c", f"import {package}; print('{package} OK')"
            ])
            if result.returncode != 0:
                self.logger.error(f"❌ Package {package} not properly installed")
                return False
            else:
                self.logger.info(f"✅ Package {package} verified")
        
        return True
                
    def _run_command(self, cmd: list, capture_output=True) -> subprocess.CompletedProcess:
        """Run a command in the isolated environment"""
        try:
            return subprocess.run(
                cmd,
                capture_output=capture_output,
                text=True,
                timeout=300,  # 5 minutes max
                check=False
            )
        except subprocess.TimeoutExpired:
            print(f"⏰ Command timed out: {' '.join(cmd)}")
            return subprocess.CompletedProcess(cmd, 1, "", "Command timed out")
    
    def _load_env_vars(self):
        """Load environment variables for AI providers"""
        env_file = self.base_dir / "backend" / ".env"
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        self.env_vars[key] = value
                        os.environ[key] = value
        
        # Ensure we have at least one AI provider configured
        if not any(key in self.env_vars for key in ['OPENAI_API_KEY', 'GOOGLE_API_KEY', 'GLM_API_KEY']):
            print("⚠️  Warning: No AI provider API keys found in environment")
    
    async def execute_browser_task(
        self, 
        task: str, 
        model: str = "gpt-4o-mini",
        headless: bool = True,
        max_steps: int = 20,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a browser automation task autonomously with streaming updates"""
        
        if not self.is_setup:
            try:
                self.setup_environment()
            except Exception as e:
                return {
                    "success": False,
                    "task": task,
                    "error": f"Environment setup failed: {str(e)}",
                    "status": "setup_failed"
                }
        
        session_id = session_id or f"session_{int(time.time())}"
        self.logger.info(f"🚀 Executing browser task: {task} (Session: {session_id})")
        
        # Create enhanced script with better error handling and logging
        script_content = f'''
        # DEBUG: Log the first 20 lines of the generated script
        debug_lines = script_content.splitlines()[:20]
        print("[DEBUG] Script preview:\n" + "\n".join(debug_lines))

def sanitize_unicode(text):
    """Sanitize text to remove problematic Unicode characters"""
    if not isinstance(text, str):
        text = str(text)
    # Remove all non-ASCII characters completely
    text = ''.join(char if ord(char) < 128 else '' for char in text)
    # Replace any remaining non-ASCII characters
    return text.encode('ascii', 'replace').decode('ascii')

import asyncio
import os
import sys
import json
import logging
import traceback
from datetime import datetime

try:
    from browser_use import Agent
    from browser_use.browser import BrowserConfig
    from browser_use.llm import ChatOpenAI
except ImportError as e:
    print(json.dumps({{
        "success": False,
        "task": "{task}",
        "error": f"Import error: {{str(e)}}",
        "status": "import_failed"
    }}))
    sys.exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    try:
        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return {{
                "success": False,
                "task": "{task}",
                "error": "OPENAI_API_KEY not found in environment",
                "status": "no_api_key"
            }}
        
        # Create browser-use LLM client
        llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key)
        
        # Configure browser settings
        browser_config = BrowserConfig(
            headless={str(headless).lower()},
            disable_security=True,  # For automation
            window_width=1920,
            window_height=1080
        )
        
        # Create agent with enhanced configuration
        agent = Agent(
            task="{task}",
            llm=llm,
            browser_config=browser_config,
            max_failures=3,
            delay_between_actions=1,
            use_vision=True
        )
        
        logger.info(f"Starting browser automation for task: {task}")
        
        # Execute the task with step limit
        history = await agent.run(max_steps={max_steps})
        
        # Extract meaningful results from history
        results = []
        screenshots = []
        actions_taken = []
        
        if history and hasattr(history, 'history'):
            for step in history.history:
                if step.result:
                    for result in step.result:
                        if hasattr(result, 'extracted_content') and result.extracted_content:
                            results.append(result.extracted_content)
                        if hasattr(result, 'action'):
                            actions_taken.append(str(result.action))
                
                if step.state and step.state.screenshot:
                    screenshots.append(step.state.screenshot)
        
        return {{
            "success": True,
            "task": "{task}",
            "session_id": "{session_id}",
            "results": results,
            "actions_taken": actions_taken,
            "screenshots_count": len(screenshots),
            "steps_executed": len(history.history) if history and hasattr(history, 'history') else 0,
            "status": "completed",
            "completion_time": datetime.now().isoformat()
        }}
        
    except Exception as e:
        logger.error(f"Browser automation failed: {{str(e)}}")
        logger.error(f"Traceback: {{traceback.format_exc()}}")
        
        return {{
            "success": False,
            "task": "{task}",
            "session_id": "{session_id}",
            "error": str(e),
            "traceback": traceback.format_exc(),
            "status": "execution_failed"
        }}

if __name__ == "__main__":
    try:
        result = asyncio.run(main())
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({{
            "success": False,
            "task": "{task}",
            "error": f"Script execution failed: {{str(e)}}",
            "status": "script_failed"
        }}))
'''
        
        # Write the script to a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(script_content)
            script_path = f.name
        
        try:
            # Set up environment for the subprocess
            env = os.environ.copy()
            env.update(self.env_vars)
            
            # Store session for tracking
            self.active_sessions[session_id] = {
                "task": task,
                "start_time": time.time(),
                "status": "running"
            }
            
            # Execute the browser automation script
            self.logger.info(" Launching browser automation...")
            result = subprocess.run([
                str(self.python_exe), 
                script_path
            ], 
            capture_output=True, 
            text=True, 
            timeout=300,  # 5 minutes max
            env=env
            )
            
            # Clean up session
            if session_id in self.active_sessions:
                self.active_sessions[session_id]["status"] = "completed"
                self.active_sessions[session_id]["end_time"] = time.time()
            
            if result.returncode == 0:
                try:
                    # Parse the JSON result from the last line of output
                    output_lines = result.stdout.strip().split('\n')
                    json_output = None
                    
                    # Find the JSON result in the output
                    for line in reversed(output_lines):
                        try:
                            json_output = json.loads(line)
                            break
                        except json.JSONDecodeError:
                            continue
                    
                    if json_output:
                        self.logger.info("✅ Browser task completed successfully")
                        return json_output
                    else:
                        return {
                            "success": False,
                            "task": task,
                            "session_id": session_id,
                            "error": "Failed to parse browser automation result",
                            "raw_output": result.stdout,
                            "raw_error": result.stderr,
                            "status": "parse_failed"
                        }
                        
                except Exception as parse_error:
                    return {
                        "success": False,
                        "task": task,
                        "session_id": session_id,
                        "error": f"Result parsing failed: {str(parse_error)}",
                        "raw_output": result.stdout,
                        "raw_error": result.stderr,
                        "status": "parse_failed"
                    }
            else:
                self.logger.error(f"❌ Browser task failed with exit code {result.returncode}")
                return {
                    "success": False,
                    "task": task,
                    "session_id": session_id,
                    "error": f"Browser automation failed with exit code {result.returncode}",
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "status": "execution_failed"
                }
                
        except subprocess.TimeoutExpired:
            if session_id in self.active_sessions:
                self.active_sessions[session_id]["status"] = "timeout"
            return {
                "success": False,
                "task": task,
                "session_id": session_id,
                "error": "Browser task timed out after 5 minutes",
                "status": "timeout"
            }
        except Exception as e:
            if session_id in self.active_sessions:
                self.active_sessions[session_id]["status"] = "error"
            return {
                "success": False,
                "task": task,
                "session_id": session_id,
                "error": f"Unexpected error: {str(e)}",
                "status": "unexpected_error"
            }
        finally:
            # Clean up temporary script
            try:
                os.unlink(script_path)
            except:
                pass
    
    async def execute_browser_task_streaming(
        self,
        task: str,
        model: str = "gpt-4o-mini",
        headless: bool = True,
        max_steps: int = 20,
        session_id: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute browser task with streaming updates"""
        
        session_id = session_id or f"session_{int(time.time())}"
        
        yield {
            "type": "browser_task_started",
            "task": task,
            "session_id": session_id,
            "message": f"Initializing browser automation for: {task}"
        }
        
        if not self.is_setup:
            yield {
                "type": "browser_setup",
                "message": "Setting up browser environment..."
            }
            
            try:
                self.setup_environment()
                yield {
                    "type": "browser_setup_complete", 
                    "message": "Browser environment ready"
                }
            except Exception as e:
                yield {
                    "type": "browser_error",
                    "error": f"Environment setup failed: {str(e)}"
                }
                return
        
        yield {
            "type": "browser_execution_start",
            "message": "Starting browser automation..."
        }
        
        # Execute the task
        result = await self.execute_browser_task(
            task=task,
            model=model,
            headless=headless,
            max_steps=max_steps,
            session_id=session_id
        )
        
        if result["success"]:
            yield {
                "type": "browser_task_completed",
                "result": result,
                "message": f"Browser task completed successfully: {result.get('steps_executed', 0)} steps executed"
            }
        else:
            yield {
                "type": "browser_task_failed",
                "error": result.get("error", "Unknown error"),
                "result": result,
                "message": f"Browser task failed: {result.get('error', 'Unknown error')}"
            }
    
    def handle_browser_command(self, command: str) -> Dict[str, Any]:
        """Synchronous wrapper for browser commands"""
        return asyncio.run(self.execute_browser_task(command))
    
    def install_additional_package(self, package: str) -> bool:
        """Install additional packages as needed"""
        if not self.is_setup:
            self.setup_environment()
        
        print(f"📦 Installing additional package: {package}")
        result = self._run_command([str(self.pip_exe), "install", package])
        return result.returncode == 0
    
    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific session"""
        return self.active_sessions.get(session_id)
    
    def list_active_sessions(self) -> Dict[str, Dict[str, Any]]:
        """List all active browser sessions"""
        return self.active_sessions.copy()
    
    def cleanup_session(self, session_id: str) -> bool:
        """Clean up a browser session"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            return True
        return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current status of the browser agent"""
        return {
            "environment_ready": self.is_setup,
            "environment_path": str(self.env_dir),
            "python_executable": str(self.python_exe),
            "has_openai_key": "OPENAI_API_KEY" in self.env_vars,
            "has_google_key": "GOOGLE_API_KEY" in self.env_vars,
            "has_glm_key": "GLM_API_KEY" in self.env_vars,
            "playwright_installed": self.playwright_exe.exists(),
            "active_sessions": len(self.active_sessions),
            "browser_use_available": self._check_browser_use_available(),
            "version_info": self._get_version_info()
        }
    
    def _check_browser_use_available(self) -> bool:
        """Check if browser-use package is properly installed"""
        if not self.is_setup:
            return False
        
        try:
            result = self._run_command([
                str(self.python_exe), "-c", 
                "import browser_use; print('OK')"
            ])
            return result.returncode == 0
        except:
            return False
    
    def _get_version_info(self) -> Dict[str, str]:
        """Get version information for installed packages"""
        versions = {}
        packages = ["browser_use", "playwright", "openai"]
        
        if not self.is_setup:
            return versions
        
        for package in packages:
            try:
                result = self._run_command([
                    str(self.python_exe), "-c", 
                    f"import {package}; print({package}.__version__)"
                ])
                if result.returncode == 0:
                    versions[package] = result.stdout.strip()
                else:
                    versions[package] = "unknown"
            except:
                versions[package] = "not_installed"
        
        return versions

# Global instance for easy access
autonomous_browser = AutonomousBrowserAgent()

# Example usage and testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        task = " ".join(sys.argv[1:])
        print(f"🎯 Task: {task}")
        
        # Execute the task
        result = autonomous_browser.handle_browser_command(task)
        
        print("\n📊 Result:")
        print(json.dumps(result, indent=2))
    else:
        print("🤖 Autonomous Browser Agent Ready!")
        print("Usage: python autonomous_browser_agent.py '<browser task>'")
        print("Example: python autonomous_browser_agent.py 'go to google.com and search for python'")
        
        # Show status
        status = autonomous_browser.get_status()
        print("\n📊 Status:")
        print(json.dumps(status, indent=2))