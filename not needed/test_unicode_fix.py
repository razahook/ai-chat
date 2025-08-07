#!/usr/bin/env python3
"""
Test Unicode encoding fixes for browser automation
"""

import sys
import os
import asyncio
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Test encoding setup
if sys.platform == "win32":
    import codecs
    try:
        sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
        sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())
        print("[OK] UTF-8 encoding setup successful")
    except Exception as e:
        print(f"[WARNING] UTF-8 encoding setup failed: {e}")

async def test_browser_automation():
    """Test browser automation with Unicode fixes"""
    print("\n[TEST] Testing browser automation with Unicode fixes...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Test the browser agent status
        print("[STATUS] Checking browser agent status...")
        status = autonomous_browser.get_status()
        print(f"[INFO] Environment ready: {status.get('environment_ready', False)}")
        print(f"[INFO] Browser-use available: {status.get('browser_use_available', False)}")
        
        # Test a simple task
        print("\n[EXEC] Testing simple browser task...")
        task = "go to google.com"
        
        try:
            result = await autonomous_browser.execute_browser_task(
                task=task,
                model="gpt-4o-mini",
                headless=True,
                max_steps=10
            )
            
            print(f"[RESULT] Success: {result.get('success', False)}")
            if result.get('success'):
                print(f"[RESULT] Steps executed: {result.get('steps_executed', 0)}")
                print(f"[RESULT] Actions taken: {len(result.get('actions_taken', []))}")
                print("[OK] Browser automation completed successfully!")
            else:
                print(f"[ERROR] Browser automation failed: {result.get('error', 'Unknown error')}")
                
            return result.get('success', False)
            
        except Exception as e:
            print(f"[ERROR] Browser task execution failed: {str(e)}")
            return False
            
    except ImportError as e:
        print(f"[ERROR] Failed to import browser agent: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        return False

async def test_browser_integration():
    """Test browser integration module"""
    print("\n[TEST] Testing browser integration...")
    
    try:
        from backend.browser_integration import is_browser_command, browser_router
        
        # Test command detection
        test_commands = [
            "go to google.com",
            "search for python",
            "hello world",
            "visit youtube.com"
        ]
        
        print("[TEST] Command detection:")
        for cmd in test_commands:
            is_browser = is_browser_command(cmd)
            print(f"  '{cmd}' -> Browser: {is_browser}")
        
        # Test browser router status
        print("\n[STATUS] Browser router status:")
        status = browser_router.get_browser_status()
        print(f"  Available: {status.get('available', False)}")
        
        return True
        
    except ImportError as e:
        print(f"[ERROR] Failed to import browser integration: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Integration test failed: {e}")
        return False

def main():
    """Main test function"""
    print("=" * 60)
    print("[TEST] Unicode Encoding Fix Verification")
    print("=" * 60)
    
    # Test results
    results = []
    
    # Test 1: Browser integration
    print("\n1. Testing browser integration module...")
    try:
        integration_result = asyncio.run(test_browser_integration())
        results.append(("Browser Integration", integration_result))
    except Exception as e:
        print(f"[ERROR] Integration test crashed: {e}")
        results.append(("Browser Integration", False))
    
    # Test 2: Browser automation
    print("\n2. Testing browser automation...")
    try:
        automation_result = asyncio.run(test_browser_automation())
        results.append(("Browser Automation", automation_result))
    except Exception as e:
        print(f"[ERROR] Automation test crashed: {e}")
        results.append(("Browser Automation", False))
    
    # Summary
    print("\n" + "=" * 60)
    print("[SUMMARY] Test Results:")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, success in results:
        status = "[PASS]" if success else "[FAIL]"
        print(f"{status} {test_name}")
        if success:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n[SUCCESS] All Unicode encoding fixes are working!")
        print("The browser automation should now work without Unicode errors.")
    else:
        print("\n[WARNING] Some tests failed. Check the output above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)