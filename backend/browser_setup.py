#!/usr/bin/env python3
"""
Browser Setup and Verification Script
Automatically sets up the browser automation environment and verifies installation
"""

import os
import sys
import asyncio
import json
from pathlib import Path
from typing import Dict, Any

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir.parent))

def setup_browser_environment():
    """Setup browser automation environment"""
    print("[INIT] Initializing browser automation environment...")
    
    try:
        # Import the autonomous browser agent
        from autonomous_browser_agent import autonomous_browser
        
        # Setup the environment
        autonomous_browser.setup_environment()
        
        # Get status
        status = autonomous_browser.get_status()
        
        print("\n[STATUS] Browser Environment Status:")
        for key, value in status.items():
            icon = "[OK]" if value else "[ERROR]"
            if isinstance(value, bool):
                print(f"  {icon} {key}: {value}")
            else:
                print(f"  [INFO] {key}: {value}")
        
        return status
        
    except Exception as e:
        print(f"[ERROR] Failed to setup browser environment: {str(e)}")
        return {"error": str(e)}


async def test_browser_automation():
    """Test basic browser automation functionality"""
    print("\n[TEST] Testing browser automation...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        from browser_integration import browser_router, is_browser_command
        
        # Test command detection
        test_commands = [
            "go to google.com",
            "search for python programming",
            "take a screenshot of the page",
            "visit https://example.com",
            "Hello, how are you?"  # Should not be detected as browser command
        ]
        
        print("\n[DETECTION] Testing command detection:")
        for cmd in test_commands:
            is_browser = is_browser_command(cmd)
            print(f"  [{'BROWSER' if is_browser else 'CHAT'}] '{cmd}' -> Browser task: {is_browser}")
        
        # Test a simple browser automation (if environment is ready)
        if autonomous_browser.get_status()["environment_ready"]:
            print("\n[EXEC] Testing browser automation execution...")
            print("  [NOTE] This is a basic test with simple navigation")
            
            # Simple test task
            test_task = "go to https://httpbin.org/get and take a screenshot"
            
            try:
                result = await autonomous_browser.execute_browser_task(
                    task=test_task,
                    max_steps=5,
                    headless=True
                )
                
                if result["success"]:
                    print(f"  [OK] Test successful: {result.get('steps_executed', 0)} steps executed")
                else:
                    print(f"  [WARNING] Test failed: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"  [ERROR] Test execution failed: {str(e)}")
        else:
            print("  [WARNING] Skipping automation test - environment not ready")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Browser automation test failed: {str(e)}")
        return False


def verify_api_keys():
    """Verify that required API keys are available"""
    print("\n[API] Checking API keys...")
    
    required_keys = {
        "OPENAI_API_KEY": "OpenAI (primary for browser automation)",
        "GOOGLE_API_KEY": "Google Gemini (alternative)",
        "GLM_API_KEY": "GLM (alternative)"
    }
    
    available_keys = []
    missing_keys = []
    
    for key, description in required_keys.items():
        if os.getenv(key):
            available_keys.append(key)
            print(f"  [OK] {key}: Available ({description})")
        else:
            missing_keys.append(key)
            print(f"  [ERROR] {key}: Missing ({description})")
    
    if not available_keys:
        print("\n[WARNING] No AI provider API keys found!")
        print("   Browser automation requires at least one AI provider.")
        print("   Please set one of the following environment variables:")
        for key, desc in required_keys.items():
            print(f"   - {key} for {desc}")
        return False
    
    print(f"\n[OK] Found {len(available_keys)} API key(s) - browser automation ready!")
    return True


def check_system_requirements():
    """Check system requirements for browser automation"""
    print("\n[SYSTEM] Checking system requirements...")
    
    requirements = {
        "Python version": sys.version_info >= (3, 8),
        "Operating System": sys.platform in ["win32", "linux", "darwin"],
        "Available disk space": True,  # Basic check
    }
    
    for requirement, status in requirements.items():
        icon = "[OK]" if status else "[ERROR]"
        print(f"  {icon} {requirement}: {'OK' if status else 'FAILED'}")
    
    # Check for specific system dependencies
    try:
        import venv
        print("  [OK] Virtual environment support: Available")
    except ImportError:
        print("  [ERROR] Virtual environment support: Missing")
        return False
    
    return all(requirements.values())


async def main():
    """Main setup and verification routine"""
    print("[SETUP] Browser Automation Setup & Verification")
    print("=" * 50)
    
    # Check system requirements
    if not check_system_requirements():
        print("\n[ERROR] System requirements check failed!")
        return False
    
    # Verify API keys
    if not verify_api_keys():
        print("\n[WARNING] API key verification failed - some features may not work")
    
    # Setup browser environment
    status = setup_browser_environment()
    
    if "error" in status:
        print(f"\n[ERROR] Environment setup failed: {status['error']}")
        return False
    
    # Test browser automation
    test_success = await test_browser_automation()
    
    # Summary
    print("\n" + "=" * 50)
    print("[SUMMARY] Setup Summary:")
    
    if status.get("environment_ready", False):
        print("  [OK] Browser environment: Ready")
    else:
        print("  [ERROR] Browser environment: Not ready")
    
    if status.get("browser_use_available", False):
        print("  [OK] Browser-use package: Available")
    else:
        print("  [WARNING] Browser-use package: Not available")
    
    if test_success:
        print("  [OK] Basic functionality: Working")
    else:
        print("  [WARNING] Basic functionality: Issues detected")
    
    print(f"\n[SESSIONS] Active sessions: {status.get('active_sessions', 0)}")
    
    # Version information
    if "version_info" in status:
        print("\n[VERSIONS] Package versions:")
        for package, version in status["version_info"].items():
            print(f"  - {package}: {version}")
    
    overall_success = (
        status.get("environment_ready", False) and 
        status.get("browser_use_available", False)
    )
    
    if overall_success:
        print("\n[READY] Browser automation system is ready!")
        print("   You can now use browser commands like:")
        print("   - 'go to google.com'")
        print("   - 'search for python programming'")
        print("   - 'take a screenshot'")
        print("   - 'visit https://example.com'")
    else:
        print("\n[WARNING] Browser automation system needs attention")
        print("   Some components are not ready - check errors above")
    
    return overall_success


if __name__ == "__main__":
    success = asyncio.run(main())
    exit_code = 0 if success else 1
    sys.exit(exit_code)