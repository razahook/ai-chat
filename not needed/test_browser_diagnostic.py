#!/usr/bin/env python3
"""
Browser Automation Diagnostic Test
Identifies the specific issue causing browser tasks to fail
"""

import os
import sys
import asyncio
import subprocess
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def test_browser_use_import():
    """Test if browser-use can be imported in the virtual environment"""
    print("🔍 Testing browser-use import...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Get the Python executable path
        python_exe = autonomous_browser.python_exe
        print(f"Python executable: {python_exe}")
        
        # Test import in the virtual environment
        test_script = '''
import sys
print("Python version:", sys.version)
print("Python path:", sys.executable)

try:
    import browser_use
    print("[SUCCESS] browser_use imported successfully")
    print("browser_use version:", getattr(browser_use, '__version__', 'unknown'))
except ImportError as e:
    print(f"[ERROR] browser_use import failed: {e}")
    sys.exit(1)

try:
    from browser_use import Agent
    print("[SUCCESS] Agent class imported successfully")
except ImportError as e:
    print(f"[ERROR] Agent import failed: {e}")
    sys.exit(1)

try:
    from browser_use.browser import BrowserConfig
    print("[SUCCESS] BrowserConfig imported successfully")
except ImportError as e:
    print(f"[ERROR] BrowserConfig import failed: {e}")
    sys.exit(1)

try:
    from openai import OpenAI
    print("[SUCCESS] OpenAI imported successfully")
except ImportError as e:
    print(f"[ERROR] OpenAI import failed: {e}")
    sys.exit(1)

print("[SUCCESS] All imports successful!")
'''
        
        # Run the test script
        result = subprocess.run([
            str(python_exe), 
            '-c', 
            test_script
        ], capture_output=True, text=True, timeout=30)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        if result.returncode == 0:
            print("✅ All imports working correctly")
            return True
        else:
            print(f"❌ Import test failed with exit code {result.returncode}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

def test_playwright_installation():
    """Test Playwright browser installation"""
    print("\n Testing Playwright installation...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Test playwright install
        test_script = '''
import subprocess
import sys

try:
    # Check if playwright is installed
    import playwright
    print("[SUCCESS] playwright package installed")
    
    # Check if browsers are installed
    result = subprocess.run([
        sys.executable, '-m', 'playwright', '--version'
    ], capture_output=True, text=True)
    
    if result.returncode == 0:
        print("[SUCCESS] playwright CLI working")
        print("Version:", result.stdout.strip())
    else:
        print("[ERROR] playwright CLI failed")
        print("Error:", result.stderr)
        
    # Try to install browsers
    print("Installing browsers...")
    install_result = subprocess.run([
        sys.executable, '-m', 'playwright', 'install'
    ], capture_output=True, text=True, timeout=120)
    
    if install_result.returncode == 0:
        print("[SUCCESS] Browsers installed successfully")
    else:
        print("[ERROR] Browser installation failed")
        print("Error:", install_result.stderr)
        
except Exception as e:
    print(f"[ERROR] Playwright test failed: {e}")
    sys.exit(1)
'''
        
        result = subprocess.run([
            str(autonomous_browser.python_exe), 
            '-c', 
            test_script
        ], capture_output=True, text=True, timeout=180)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ Playwright test failed: {str(e)}")
        return False

def test_simple_browser_task():
    """Test a simple browser task with detailed error reporting"""
    print("\n🚀 Testing simple browser task...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Create a minimal test script
        test_script = '''
import asyncio
import os
import sys
import json
import traceback

async def main():
    try:
        from browser_use import Agent
        from browser_use.browser import BrowserConfig
        from openai import OpenAI
        
        print("[SUCCESS] All imports successful")
        
        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("[ERROR] OPENAI_API_KEY not found")
            sys.exit(1)
        
        print("[SUCCESS] API key found")
        
        # Create minimal browser config
        browser_config = BrowserConfig(
            headless=True,
            disable_security=True
        )
        
        print("[SUCCESS] Browser config created")
        
        # Create OpenAI client
        llm = OpenAI(api_key=api_key)
        print("[SUCCESS] OpenAI client created")
        
        # Create agent
        agent = Agent(
            task="go to https://httpbin.org/get",
            llm=llm,
            browser_config=browser_config,
            max_failures=1,
            max_steps=2
        )
        
        print("[SUCCESS] Agent created")
        
        # Run the task
        print("Starting task execution...")
        history = await agent.run(max_steps=2)
        
        print("[SUCCESS] Task completed")
        print(f"Steps executed: {len(history.history) if history and hasattr(history, 'history') else 0}")
        
        result = {
            "success": True,
            "steps_executed": len(history.history) if history and hasattr(history, 'history') else 0
        }
        
    except Exception as e:
        print(f"[ERROR] Error: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        result = {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
'''
        
        # Run the test
        result = subprocess.run([
            str(autonomous_browser.python_exe), 
            '-c', 
            test_script
        ], capture_output=True, text=True, timeout=60)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        if result.returncode == 0:
            print("✅ Simple browser task completed")
            return True
        else:
            print(f"❌ Simple browser task failed with exit code {result.returncode}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

async def main():
    """Run all diagnostic tests"""
    print("🔧 BROWSER AUTOMATION DIAGNOSTIC")
    print("=" * 50)
    
    tests = [
        ("Browser-use Import", test_browser_use_import),
        ("Playwright Installation", test_playwright_installation),
        ("Simple Browser Task", test_simple_browser_task),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if asyncio.iscoroutinefunction(test_func):
                results[test_name] = await test_func()
            else:
                results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} crashed: {str(e)}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 50)
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
    
    if all(results.values()):
        print("\n🎉 All diagnostic tests passed!")
    else:
        print("\n⚠️ Some diagnostic tests failed. Check the output above for details.")

if __name__ == "__main__":
    asyncio.run(main()) 