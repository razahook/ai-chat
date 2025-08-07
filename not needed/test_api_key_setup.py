#!/usr/bin/env python3
"""
API Key Setup and Browser Automation Test
Sets up the OpenAI API key and tests browser automation functionality
"""

import os
import sys
import asyncio
import subprocess
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def setup_api_key():
    """Set up the OpenAI API key in the environment"""
    print("🔑 Setting up OpenAI API key...")
    
    # The API key you provided
    api_key = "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"
    
    # Set the API key in the current environment
    os.environ["OPENAI_API_KEY"] = api_key
    
    # Also set it for the autonomous browser agent
    try:
        from autonomous_browser_agent import autonomous_browser
        autonomous_browser.env_vars["OPENAI_API_KEY"] = api_key
        print("✅ API key set in autonomous browser agent")
    except Exception as e:
        print(f"⚠️ Could not set API key in autonomous browser agent: {e}")
    
    print("✅ OpenAI API key configured")
    return True

def test_api_key_in_environment():
    """Test if the API key is properly set in the environment"""
    print("\n🔍 Testing API key in environment...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Test script to check API key
        test_script = '''
import os
import sys

api_key = os.getenv("OPENAI_API_KEY")
if api_key:
    print(f"[SUCCESS] API key found: {api_key[:20]}...")
    print(f"[SUCCESS] API key length: {len(api_key)} characters")
    
    # Test if it's a valid format
    if api_key.startswith("sk-"):
        print("[SUCCESS] API key format looks valid")
    else:
        print("[WARNING] API key format may be invalid")
else:
    print("[ERROR] No API key found in environment")
    sys.exit(1)
'''
        
        # Run the test script
        result = subprocess.run([
            str(autonomous_browser.python_exe), 
            '-c', 
            test_script
        ], capture_output=True, text=True, timeout=30)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ API key test failed: {str(e)}")
        return False

async def test_browser_task_with_api_key():
    """Test browser automation with the API key"""
    print("\n🚀 Testing browser automation with API key...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Simple test task
        test_task = "go to https://httpbin.org/get and take a screenshot"
        
        print(f"Executing task: {test_task}")
        result = await autonomous_browser.execute_browser_task(
            task=test_task,
            max_steps=5,
            headless=True
        )
        
        success = result.get("success", False)
        steps_executed = result.get("steps_executed", 0)
        
        if success:
            print(f"✅ Browser task completed successfully!")
            print(f"   Steps executed: {steps_executed}")
            print(f"   Results: {len(result.get('results', []))}")
            print(f"   Actions taken: {len(result.get('actions_taken', []))}")
        else:
            print(f"❌ Browser task failed")
            print(f"   Error: {result.get('error', 'Unknown error')}")
            print(f"   Status: {result.get('status', 'Unknown')}")
        
        return success
        
    except Exception as e:
        print(f"❌ Browser task test failed: {str(e)}")
        return False

async def test_streaming_browser_task():
    """Test streaming browser automation"""
    print("\n📡 Testing streaming browser automation...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Test streaming execution
        test_task = "go to https://httpbin.org/json"
        
        print(f"Executing streaming task: {test_task}")
        steps_received = 0
        
        async for update in autonomous_browser.execute_browser_task_streaming(
            task=test_task,
            max_steps=5,
            headless=True
        ):
            steps_received += 1
            step_type = update.get('step_type', 'unknown')
            print(f"  Step {steps_received}: {step_type}")
            
            if steps_received >= 3:  # Limit for test
                break
        
        success = steps_received > 0
        print(f"{'✅' if success else '❌'} Streaming test {'completed' if success else 'failed'}")
        print(f"   Steps received: {steps_received}")
        
        return success
        
    except Exception as e:
        print(f"❌ Streaming test failed: {str(e)}")
        return False

async def test_complete_flow():
    """Test the complete browser automation flow"""
    print("\n🔄 Testing complete browser automation flow...")
    
    try:
        sys.path.insert(0, str(current_dir / "backend"))
        from browser_integration import handle_browser_message, is_browser_command
        
        # Test messages
        test_messages = [
            "Hello, how are you?",  # Should not trigger browser
            "go to google.com",     # Should trigger browser
            "search for python tutorials",  # Should trigger browser
            "What is the weather?", # Should not trigger browser
        ]
        
        results = []
        for i, message in enumerate(test_messages, 1):
            print(f"  Testing message {i}: '{message}'")
            
            is_browser = is_browser_command(message)
            if is_browser:
                print(f"    -> Detected as browser task")
                result = await handle_browser_message(message)
                success = result.get("success", False)
                results.append(success)
                print(f"    -> Result: {'✅ Success' if success else '❌ Failed'}")
            else:
                print(f"    -> Not a browser task")
                results.append(True)  # Non-browser messages are handled normally
        
        # Check if all messages were processed
        all_processed = all(results)
        print(f"\n{'✅' if all_processed else '❌'} Complete flow test {'passed' if all_processed else 'failed'}")
        print(f"   Processed {sum(results)}/{len(test_messages)} messages successfully")
        
        return all_processed
        
    except Exception as e:
        print(f"❌ Complete flow test failed: {str(e)}")
        return False

async def main():
    """Main test runner"""
    print("🔧 API KEY SETUP AND BROWSER AUTOMATION TEST")
    print("=" * 60)
    
    # Setup API key
    if not setup_api_key():
        print("❌ Failed to setup API key")
        return 1
    
    # Test API key
    if not test_api_key_in_environment():
        print("❌ API key test failed")
        return 1
    
    # Run browser automation tests
    tests = [
        ("Browser Task with API Key", test_browser_task_with_api_key),
        ("Streaming Browser Task", test_streaming_browser_task),
        ("Complete Flow", test_complete_flow),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            results[test_name] = await test_func()
        except Exception as e:
            print(f"❌ {test_name} crashed: {str(e)}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
    
    if all(results.values()):
        print("\n🎉 All tests passed! Browser automation is working with API key.")
        return 0
    else:
        print("\n⚠️ Some tests failed. Check the details above.")
        return 1

if __name__ == "__main__":
    # Run the test suite
    exit_code = asyncio.run(main())
    sys.exit(exit_code) 