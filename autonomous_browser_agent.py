#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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

# Fix Unicode output issues on Windows - Enhanced version
if sys.platform == "win32":
    import codecs
    import io
    try:
        # Use TextIOWrapper with error handling for safer Unicode processing
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, 
            encoding='utf-8', 
            errors='replace',
            newline='',
            line_buffering=True
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, 
            encoding='utf-8', 
            errors='replace',
            newline='',
            line_buffering=True
        )
    except (AttributeError, OSError):
        # Fallback for cases where buffer is not available
        try:
            sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
            sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())
        except Exception:
            pass  # If already wrapped, ignore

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
        
        # Auto-detect if environment is already set up
        self.is_setup = self._check_existing_setup()
        
        self.logger = self._setup_logging()
        
        # Browser-use specific configurations
        self.session_data = {}
        self.active_sessions = {}
        
    def _check_existing_setup(self) -> bool:
        """Check if the environment is already set up and ready to use"""
        try:
            # Check if virtual environment exists
            if not self.env_dir.exists():
                return False
            
            # Check if Python executable exists
            if not self.python_exe.exists():
                return False
            
            # If the environment directory exists and has python, assume it's ready
            # This aggressive approach avoids the slow package checking
            return True
                
        except Exception:
            return False
        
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
    
    def _sanitize_unicode_text(self, text: str) -> str:
        """Sanitize text to remove problematic Unicode characters"""
        if not isinstance(text, str):
            text = str(text)
        
        # Remove all non-ASCII characters completely
        text = ''.join(char if ord(char) < 128 else '' for char in text)
        
        # Replace any remaining non-ASCII characters
        return text.encode('ascii', 'replace').decode('ascii')
    
    def _sanitize_json_output(self, data) -> dict:
        """Recursively sanitize JSON output"""
        if isinstance(data, dict):
            return {k: self._sanitize_json_output(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._sanitize_json_output(item) for item in data]
        elif isinstance(data, str):
            return self._sanitize_unicode_text(data)
        else:
            return data
        
    def setup_environment(self):
        """Create and configure the isolated environment"""
        self.logger.info("[SETUP] Setting up autonomous browser environment...")
        
        try:
            # Create virtual environment if it doesn't exist
            if not self.env_dir.exists():
                self.logger.info(f"[ENV] Creating virtual environment at {self.env_dir}")
                venv.create(self.env_dir, with_pip=True)
                
                # Wait a moment for filesystem to sync
                time.sleep(2)
            
            # Upgrade pip first
            self.logger.info("[UPGRADE] Upgrading pip...")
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
            self.logger.info("[BROWSERS] Installing Playwright browsers...")
            result = self._run_command([str(self.playwright_exe), "install", "chromium"])
            if result.returncode != 0:
                self.logger.warning("Failed to install chromium, trying with --with-deps...")
                self._run_command([str(self.playwright_exe), "install", "chromium", "--with-deps"])
            
            # Load environment variables
            self._load_env_vars()
            
            # Verify installation
            if self._verify_installation():
                self.is_setup = True
                self.logger.info("[OK] Environment setup complete!")
            else:
                self.logger.error("[ERROR] Environment setup verification failed!")
                
        except Exception as e:
            self.logger.error(f"[ERROR] Environment setup failed: {str(e)}")
            raise
        
    def _install_packages(self, packages: list, stage_name: str = "packages"):
        """Install Python packages in the isolated environment"""
        self.logger.info(f"[INSTALL] Installing {stage_name}...")
        
        for package in packages:
            self.logger.info(f"  [PACKAGE] Installing {package}...")
            result = self._run_command([
                str(self.pip_exe), "install", package, 
                "--no-cache-dir", "--timeout", "120"
            ])
            if result.returncode != 0:
                self.logger.warning(f"[WARNING] Failed to install {package}")
                self.logger.debug(f"Error output: {result.stderr}")
            else:
                self.logger.info(f"  [OK] Successfully installed {package}")
    
    def _ensure_model_dependencies(self, model: str):
        """Install additional dependencies needed for specific models"""
        self.logger.info(f"[MODEL-DEPS] Checking dependencies for model: {model}")
        
        additional_packages = []
        
        # OpenRouter models might need specific packages
        if "openrouter" in model.lower() or "/" in model:
            # OpenRouter uses OpenAI-compatible API, ensure we have robust HTTP and JSON handling
            additional_packages.extend([
                "httpx>=0.25.0",  # For reliable HTTP requests
                "pydantic>=2.0.0",  # For data validation
                "requests>=2.31.0",  # Backup HTTP client
                "aiohttp>=3.8.0",  # Async HTTP support
                "tenacity>=8.0.0",  # Retry logic for API calls
            ])
            self.logger.info(f"[MODEL-DEPS] OpenRouter model detected: {model}")
        
        # Gemini models
        elif "gemini" in model.lower():
            additional_packages.extend([
                "google-generativeai>=0.3.0",
                "google-auth>=2.0.0",
                "google-cloud>=0.34.0"
            ])
            self.logger.info(f"[MODEL-DEPS] Gemini model detected: {model}")
        
        # Anthropic models (Claude)
        elif "claude" in model.lower() or "anthropic" in model.lower():
            additional_packages.extend([
                "anthropic>=0.25.0",
                "httpx>=0.25.0"
            ])
            self.logger.info(f"[MODEL-DEPS] Anthropic model detected: {model}")
        
        # Groq models
        elif "groq" in model.lower():
            additional_packages.extend([
                "groq>=0.4.0",
                "httpx>=0.25.0"
            ])
            self.logger.info(f"[MODEL-DEPS] Groq model detected: {model}")
        
        # Ensure core browser-use dependencies are always up to date
        core_updates = [
            "browser-use>=0.1.0",
            "openai>=1.97.0",  # Latest OpenAI client for compatibility
        ]
        additional_packages.extend(core_updates)
        
        if additional_packages:
            self.logger.info(f"[MODEL-DEPS] Installing {len(additional_packages)} model-specific dependencies...")
            self._install_packages(additional_packages, f"Dependencies for {model}")
        else:
            self.logger.info(f"[MODEL-DEPS] No additional dependencies needed for {model}")
    
    def _verify_installation(self) -> bool:
        """Verify that all required packages are installed correctly"""
        self.logger.info("[VERIFY] Verifying installation...")
        
        required_packages = ["browser_use", "playwright", "openai"]
        
        for package in required_packages:
            result = self._run_command([
                str(self.python_exe), "-c", f"import {package}; print('{package} OK')"
            ])
            if result.returncode != 0:
                self.logger.error(f"[ERROR] Package {package} not properly installed")
                return False
            else:
                self.logger.info(f"[OK] Package {package} verified")
        
        # Additional verification for HTTP packages used by OpenRouter
        http_packages = [
            ("httpx", "import httpx; print('httpx OK')"),
            ("requests", "import requests; print('requests OK')"),
            ("pydantic", "import pydantic; print('pydantic OK')")
        ]
        
        for package_name, import_test in http_packages:
            result = self._run_command([
                str(self.python_exe), "-c", import_test
            ])
            if result.returncode != 0:
                self.logger.warning(f"[WARNING] {package_name} not available - installing...")
                self._install_packages([package_name], f"Missing {package_name}")
            else:
                self.logger.info(f"[OK] {package_name} verified")
        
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
            print(f"[TIMEOUT] Command timed out: {' '.join(cmd)}")
            return subprocess.CompletedProcess(cmd, 1, "", "Command timed out")
    
    def _load_env_vars(self):
        """Load environment variables for AI providers"""
        # Set the correct OpenAI API key
        correct_openai_key = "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"
        self.env_vars['OPENAI_API_KEY'] = correct_openai_key
        os.environ['OPENAI_API_KEY'] = correct_openai_key
        
        # Set the correct Google/Gemini API key
        correct_gemini_key = "AIzaSyBxD9xZZJZftKLy662zV2CKWyvQ4ApSWeE"
        self.env_vars['GOOGLE_API_KEY'] = correct_gemini_key
        os.environ['GOOGLE_API_KEY'] = correct_gemini_key
        
        # Set the OpenRouter API key
        openrouter_key = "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"
        self.env_vars['OPENROUTER_API_KEY'] = openrouter_key
        os.environ['OPENROUTER_API_KEY'] = openrouter_key
        
        # Also try to load from .env file if it exists
        env_file = self.base_dir / "backend" / ".env"
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        if key not in ['OPENAI_API_KEY', 'GOOGLE_API_KEY', 'OPENROUTER_API_KEY']:  # Don't override our correct keys
                            self.env_vars[key] = value
                            os.environ[key] = value
        
        print("[OK] OpenAI API key configured successfully")
        print("[OK] Google/Gemini API key configured successfully")
        print("[OK] OpenRouter API key configured successfully")
        print("[OK] OpenRouter API key configured successfully")
    
    async def execute_browser_task(
        self, 
        task: str, 
        model: str = "openrouter/horizon-beta",
        headless: bool = True,
        max_steps: int = 20,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a browser automation task autonomously with streaming updates"""
        
        # FORCE skip setup if virtual environment exists (for web interface calls)
        if self.env_dir.exists() and (self.env_dir / "Scripts" / "python.exe").exists():
            self.is_setup = True
            self.logger.info("[FORCE-SKIP] Virtual environment detected - forcing skip of setup for web interface")
        elif not self.is_setup:
            # Only run setup if no virtual environment exists at all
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
        self.logger.info(f"[EXEC] Executing browser task: {task} (Session: {session_id})")
        
        # Create enhanced script with better error handling and logging
        headless_str = str(headless).title()
        
        # Determine which LLM to use based on model parameter
        if "gemini" in model.lower():
            llm_import = "from browser_use.llm import ChatGoogle"
            llm_creation = f'ChatGoogle(model="{model}", api_key=os.getenv("GOOGLE_API_KEY"))'
            api_key_check = 'GOOGLE_API_KEY'
        elif "openrouter" in model.lower() or "/" in model:
            llm_import = "from browser_use.llm import ChatOpenAI"
            # Use Horizon Beta as default for OpenRouter, or the provided model
            default_model = "openrouter/horizon-beta" if model == "openrouter" else model
            llm_creation = f'''ChatOpenAI(
                model="{default_model}",
                api_key=os.getenv("OPENROUTER_API_KEY"),
                base_url="https://openrouter.ai/api/v1",
                timeout=120,
                max_retries=3
            )'''
            api_key_check = 'OPENROUTER_API_KEY'
        else:
            llm_import = "from browser_use.llm import ChatOpenAI"
            llm_creation = f'ChatOpenAI(model="{model}", api_key=os.getenv("OPENAI_API_KEY"))'
            api_key_check = 'OPENAI_API_KEY'
        
        script_content = f'''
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

# Set up environment
os.environ['OPENROUTER_API_KEY'] = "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"

# Suppress logging
logging.basicConfig(level=logging.CRITICAL)

async def main():
    try:
        from browser_use import Agent
        from browser_use.browser import BrowserConfig
        {llm_import}
        
        # Create LLM
        llm = {llm_creation}
        
        # Test browser config
        browser_config = BrowserConfig(
            headless={headless_str},
            disable_security=True,
        )
        
        # Create agent
        agent = Agent(
            task="{task}",
            llm=llm,
            browser_config=browser_config,
            max_steps={max_steps}
        )
        
        # Run task
        history = await agent.run()
        
        # Process results with better content extraction
        results = []
        extracted_content = []
        
        for step in history.history:
            if hasattr(step, 'result') and step.result:
                # Add the full result
                results.append(sanitize_unicode(str(step.result)))
                
                # Try to extract specific content if available
                if hasattr(step.result, 'extracted_content') and step.result.extracted_content:
                    extracted_content.append(sanitize_unicode(str(step.result.extracted_content)))
                elif hasattr(step.result, 'long_term_memory') and step.result.long_term_memory:
                    extracted_content.append(sanitize_unicode(str(step.result.long_term_memory)))
        
        return {{
            "success": True,
            "task": sanitize_unicode("{task}"),
            "session_id": "{session_id}",
            "results": results,
            "extracted_content": extracted_content,
            "steps": len(history.history),
            "status": "completed"
        }}
        
    except Exception as e:
        error_msg = sanitize_unicode(str(e))
        traceback_msg = sanitize_unicode(traceback.format_exc())
        
        return {{
            "success": False,
            "task": sanitize_unicode("{task}"),
            "session_id": "{session_id}",
            "error": error_msg,
            "traceback": traceback_msg,
            "status": "execution_failed"
        }}

if __name__ == "__main__":
    result = asyncio.run(main())
    print(json.dumps(result, indent=2, ensure_ascii=True))
'''
        
        # DEBUG: Log the first 20 lines of the generated script
        debug_lines = script_content.splitlines()[:20]
        self.logger.info(f"[DEBUG] Script preview (first 20 lines):\n" + "\n".join(debug_lines))
        
        # Write the script to a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(script_content)
            script_path = f.name
        
        try:
            # Set up environment for the subprocess
            env = os.environ.copy()
            env.update(self.env_vars)
            
            # Set UTF-8 encoding environment variables for Windows
            env['PYTHONIOENCODING'] = 'utf-8'
            env['PYTHONUTF8'] = '1'
            
            # Store session for tracking
            self.active_sessions[session_id] = {
                "task": task,
                "start_time": time.time(),
                "status": "running"
            }
            
            # Execute the browser automation script with enhanced error handling
            self.logger.info("[BROWSER] Launching browser automation...")
            
            # Try with UTF-8 first, fallback to ASCII if needed
            result = None
            try:
                result = subprocess.run([
                    str(self.python_exe), 
                    script_path
                ], 
                capture_output=True, 
                text=True, 
                encoding='utf-8',
                errors='replace',
                timeout=300,
                env=env
                )
            except UnicodeDecodeError:
                return {
                    "success": False,
                    "task": task,
                    "session_id": session_id,
                    "error": "Unicode decode error during subprocess execution",
                    "status": "unicode_error"
                }
            except Exception as e:
                return {
                    "success": False,
                    "task": task,
                    "session_id": session_id,
                    "error": f"Subprocess execution failed: {str(e)}",
                    "status": "subprocess_error"
                }

            # Sanitize output before processing
            sanitized_stdout = self._sanitize_unicode_text(result.stdout)
            sanitized_stderr = self._sanitize_unicode_text(result.stderr)

            # Parse the JSON result from the last line of output
            output_lines = sanitized_stdout.strip().split('\n')
            json_output = None

            # Find the JSON result in the output
            for line in reversed(output_lines):
                try:
                    json_output = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue

            if json_output:
                self.logger.info("[OK] Browser task completed successfully")
                # Additional sanitization of the JSON output
                return self._sanitize_json_output(json_output)
            else:
                self.logger.error(f"[ERROR] Browser task failed with exit code {result.returncode}")
                return {
                    "success": False,
                    "task": task,
                    "session_id": session_id,
                    "error": "Failed to parse browser automation result",
                    "raw_output": sanitized_stdout[:1000],  # Limit length
                    "raw_error": sanitized_stderr[:1000],   # Limit length
                    "status": "parse_failed"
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
        model: str = "openrouter/horizon-beta",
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
        
        print(f"[INSTALL] Installing additional package: {package}")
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
        print(f"[TASK] Task: {task}")
        
        # Execute the task
        result = autonomous_browser.handle_browser_command(task)
        
        print("\n[RESULT] Result:")
        print(json.dumps(result, indent=2))
    else:
        print("[READY] Autonomous Browser Agent Ready!")
        print("Usage: py autonomous_browser_agent.py '<browser task>'")
        print("Example: py autonomous_browser_agent.py 'go to google.com and search for python'")
        
        # Show status
        status = autonomous_browser.get_status()
        print("\n[STATUS] Status:")
        print(json.dumps(status, indent=2))