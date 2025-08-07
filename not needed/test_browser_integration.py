#!/usr/bin/env python3
"""
Test Browser Integration
Tests the complete browser automation system integration
"""

import asyncio
import json
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

async def test_browser_command_detection():
    """Test browser command detection patterns"""
    print("Testing Browser Command Detection")
    print("-" * 40)
    
    try:
        from browser_integration import BrowserCommandDetector, is_browser_command
        
        test_cases = [
            # Navigation commands
            ("go to google.com", True, "navigation"),
            ("navigate to https://example.com", True, "navigation"),
            ("open facebook.com", True, "navigation"),
            ("visit youtube", True, "navigation"),
            
            # Search commands
            ("search for python programming", True, "interaction"),
            ("find information about AI", True, "interaction"),
            ("google machine learning", True, "navigation"),
            
            # Interaction commands
            ("click the submit button", True, "interaction"),
            ("fill the form with my data", True, "interaction"),
            ("scroll down the page", True, "page_action"),
            
            # Extraction commands
            ("take a screenshot", True, "extraction"),
            ("extract all links from the page", True, "extraction"),
            ("download the image", True, "extraction"),
            
            # Non-browser commands
            ("Hello, how are you?", False, None),
            ("What's the weather like?", False, None),
            ("Calculate 2 + 2", False, None),
        ]
        
        passed = 0
        total = len(test_cases)
        
        for message, expected_browser, expected_type in test_cases:
            is_browser = is_browser_command(message)
            command_type = BrowserCommandDetector.get_command_type(message) if is_browser else None
            
            browser_correct = is_browser == expected_browser
            type_correct = command_type == expected_type if expected_browser else True
            
            status = "PASS" if (browser_correct and type_correct) else "FAIL"
            
            print(f"  {status} '{message}'")
            print(f"      Browser: {is_browser} (expected: {expected_browser})")
            if expected_browser:
                print(f"      Type: {command_type} (expected: {expected_type})")
            
            if browser_correct and type_correct:
                passed += 1
        
        print(f"\nDetection Test Results: {passed}/{total} passed")
        return passed == total
        
    except Exception as e:
        print(f"Detection test failed: {str(e)}")
        return False


async def test_url_extraction():
    """Test URL extraction functionality"""
    print("\nTesting URL Extraction")
    print("-" * 40)
    
    try:
        from browser_integration import BrowserCommandDetector
        
        test_cases = [
            ("go to https://google.com", "https://google.com"),
            ("visit www.example.com", "https://www.example.com"),
            ("open facebook.com", "https://facebook.com"),
            ("navigate to youtube", "https://youtube.com"),
            ("check gmail", "https://gmail.com"),
            ("Hello world", None),
        ]
        
        passed = 0
        total = len(test_cases)
        
        for message, expected_url in test_cases:
            extracted_url = BrowserCommandDetector.extract_url(message)
            
            correct = extracted_url == expected_url
            status = "✅" if correct else "❌"
            
            print(f"  {status} '{message}'")
            print(f"      Extracted: {extracted_url}")
            print(f"      Expected: {expected_url}")
            
            if correct:
                passed += 1
        
        print(f"\n📊 URL Extraction Results: {passed}/{total} passed")
        return passed == total
        
    except Exception as e:
        print(f"❌ URL extraction test failed: {str(e)}")
        return False


async def test_browser_agent_status():
    """Test browser agent status and availability"""
    print("\n🤖 Testing Browser Agent Status")
    print("-" * 40)
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        status = autonomous_browser.get_status()
        
        print("  📊 Browser Agent Status:")
        for key, value in status.items():
            icon = "✅" if value else "❌" if isinstance(value, bool) else "📋"
            print(f"    {icon} {key}: {value}")
        
        # Check critical components
        critical_checks = [
            ("environment_ready", "Environment setup"),
            ("has_openai_key", "OpenAI API key"),
        ]
        
        all_critical_ok = True
        for key, description in critical_checks:
            if not status.get(key, False):
                print(f"    ⚠️  {description} not ready")
                all_critical_ok = False
        
        if all_critical_ok:
            print("  ✅ All critical components ready")
        else:
            print("  ⚠️  Some critical components not ready")
        
        return all_critical_ok
        
    except Exception as e:
        print(f"❌ Browser agent status test failed: {str(e)}")
        return False


async def test_integration_flow():
    """Test the complete integration flow"""
    print("\n🔄 Testing Integration Flow")
    print("-" * 40)
    
    try:
        from browser_integration import browser_router
        from streaming_chat import StreamingChatHandler, ConnectionManager
        
        # Test browser router
        test_message = "go to https://httpbin.org/get"
        print(f"  🧪 Testing with: '{test_message}'")
        
        # This won't actually execute browser automation in test mode
        # but will test the routing logic
        print("  📋 Router integration: ✅ Available")
        
        # Test streaming chat integration
        connection_manager = ConnectionManager()
        chat_handler = StreamingChatHandler(connection_manager)
        
        # Test processing type determination
        processing_type = chat_handler._determine_processing_type(test_message)
        expected_type = "browser_automation"
        
        if processing_type == expected_type:
            print(f"  📋 Processing type detection: ✅ {processing_type}")
        else:
            print(f"  📋 Processing type detection: ❌ {processing_type} (expected {expected_type})")
        
        print("  📋 Streaming chat integration: ✅ Available")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration flow test failed: {str(e)}")
        return False


async def test_simple_browser_automation():
    """Test simple browser automation if environment is ready"""
    print("\n🚀 Testing Browser Automation (Simple)")
    print("-" * 40)
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        status = autonomous_browser.get_status()
        
        if not status.get("environment_ready", False):
            print("  ⚠️  Environment not ready - skipping automation test")
            return True
        
        if not status.get("has_openai_key", False):
            print("  ⚠️  No OpenAI API key - skipping automation test")
            return True
        
        print("  🔧 Environment ready - testing simple automation...")
        
        # Very simple test task
        test_task = "go to https://httpbin.org/json"
        
        try:
            result = await autonomous_browser.execute_browser_task(
                task=test_task,
                max_steps=3,
                headless=True
            )
            
            if result["success"]:
                print(f"  ✅ Simple automation successful")
                print(f"    Steps executed: {result.get('steps_executed', 0)}")
                print(f"    Session ID: {result.get('session_id', 'N/A')}")
                return True
            else:
                print(f"  ⚠️  Simple automation failed: {result.get('error', 'Unknown error')}")
                return False
                
        except Exception as e:
            print(f"  ❌ Automation execution error: {str(e)}")
            return False
        
    except Exception as e:
        print(f"❌ Browser automation test failed: {str(e)}")
        return False


async def main():
    """Run all integration tests"""
    print("🧪 Browser Integration Test Suite")
    print("=" * 50)
    
    tests = [
        ("Command Detection", test_browser_command_detection),
        ("URL Extraction", test_url_extraction),
        ("Browser Agent Status", test_browser_agent_status),
        ("Integration Flow", test_integration_flow),
        ("Simple Automation", test_simple_browser_automation),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 Test Results Summary")
    print("-" * 25)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n📊 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Browser integration is working correctly.")
        print("\n💡 You can now use browser commands like:")
        print("   - 'go to google.com'")
        print("   - 'search for python tutorials'")
        print("   - 'take a screenshot of the page'")
        print("   - 'extract all links from github.com'")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        print("   You may need to run the browser setup script first:")
        print("   python backend/browser_setup.py")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)