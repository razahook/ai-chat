#!/usr/bin/env python3
"""
Final Browser Automation Test
Confirms that the complete browser automation flow is working
"""

import os
import sys
import asyncio
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def setup_api_key():
    """Set up the OpenAI API key"""
    api_key = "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"
    os.environ["OPENAI_API_KEY"] = api_key
    return True

async def test_simple_browser_task():
    """Test a simple browser task"""
    print("Testing simple browser task...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Set API key
        autonomous_browser.env_vars["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
        
        # Simple test task
        test_task = "go to https://httpbin.org/json and tell me what the JSON contains"
        
        print(f"Executing: {test_task}")
        result = await autonomous_browser.execute_browser_task(
            task=test_task,
            max_steps=3,
            headless=True
        )
        
        success = result.get("success", False)
        steps_executed = result.get("steps_executed", 0)
        
        if success:
            print(f"SUCCESS! Browser task completed")
            print(f"Steps executed: {steps_executed}")
            print(f"Results: {len(result.get('results', []))}")
            return True
        else:
            print(f"FAILED: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

async def test_url_extraction():
    """Test URL extraction from messages"""
    print("\nTesting URL extraction...")
    
    try:
        sys.path.insert(0, str(current_dir / "backend"))
        from browser_integration import BrowserCommandDetector
        
        test_cases = [
            ("visit www.example.com", "https://www.example.com"),
            ("go to https://google.com", "https://google.com"),
            ("navigate to github.com", "https://github.com"),
            ("Hello, how are you?", None),
        ]
        
        all_passed = True
        for message, expected in test_cases:
            result = BrowserCommandDetector.extract_url(message)
            if result == expected:
                print(f"PASS: '{message}' -> {result}")
            else:
                print(f"FAIL: '{message}' -> {result} (expected: {expected})")
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

async def test_browser_command_detection():
    """Test browser command detection"""
    print("\nTesting browser command detection...")
    
    try:
        sys.path.insert(0, str(current_dir / "backend"))
        from browser_integration import BrowserCommandDetector
        
        test_cases = [
            ("go to google.com", True),
            ("visit https://example.com", True),
            ("search for python", True),
            ("Hello, how are you?", False),
            ("What is the weather?", False),
        ]
        
        all_passed = True
        for message, expected in test_cases:
            result = BrowserCommandDetector.is_browser_command(message)
            if result == expected:
                print(f"PASS: '{message}' -> {result}")
            else:
                print(f"FAIL: '{message}' -> {result} (expected: {expected})")
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

async def main():
    """Main test runner"""
    print("FINAL BROWSER AUTOMATION TEST")
    print("=" * 50)
    
    # Setup API key
    if not setup_api_key():
        print("FAILED: Could not setup API key")
        return 1
    
    # Run tests
    tests = [
        ("URL Extraction", test_url_extraction),
        ("Browser Command Detection", test_browser_command_detection),
        ("Simple Browser Task", test_simple_browser_task),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            results[test_name] = await test_func()
        except Exception as e:
            print(f"CRASHED: {test_name} - {str(e)}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "=" * 50)
    print("FINAL TEST SUMMARY")
    print("=" * 50)
    
    for test_name, success in results.items():
        status = "PASS" if success else "FAIL"
        print(f"{status} {test_name}")
    
    if all(results.values()):
        print("\n🎉 ALL TESTS PASSED! Browser automation is fully working!")
        print("\n✅ What's working:")
        print("   - API key configuration")
        print("   - URL extraction from messages")
        print("   - Browser command detection")
        print("   - Browser task execution")
        print("   - Result parsing and extraction")
        return 0
    else:
        print("\n⚠️ Some tests failed. Check the details above.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code) 