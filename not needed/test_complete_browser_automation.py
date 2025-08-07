#!/usr/bin/env python3
"""
Complete Browser Automation Flow Test
Tests the entire browser automation system from setup to execution
"""

import os
import sys
import asyncio
import json
import time
from pathlib import Path
from typing import Dict, Any

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir / "backend"))

class BrowserAutomationTester:
    """Comprehensive tester for browser automation flow"""
    
    def __init__(self):
        self.test_results = {}
        self.start_time = time.time()
        
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        
        self.test_results[test_name] = {
            "success": success,
            "details": details,
            "timestamp": time.time()
        }
    
    async def test_1_environment_setup(self):
        """Test 1: Environment and dependency setup"""
        print("\n🔧 Test 1: Environment Setup")
        print("=" * 50)
        
        try:
            # Test if autonomous browser agent can be imported
            from autonomous_browser_agent import autonomous_browser
            self.log_test("Import autonomous browser agent", True)
            
            # Test environment setup
            print("Setting up browser environment...")
            autonomous_browser.setup_environment()
            self.log_test("Environment setup", True)
            
            # Test status check
            status = autonomous_browser.get_status()
            environment_ready = status.get("environment_ready", False)
            self.log_test("Environment verification", environment_ready, 
                         f"Environment ready: {environment_ready}")
            
            return environment_ready
            
        except Exception as e:
            self.log_test("Environment setup", False, str(e))
            return False
    
    async def test_2_browser_integration_import(self):
        """Test 2: Browser integration module import"""
        print("\n🔗 Test 2: Browser Integration Import")
        print("=" * 50)
        
        try:
            from browser_integration import (
                BrowserCommandDetector, 
                BrowserTaskRouter, 
                browser_router,
                is_browser_command,
                handle_browser_message
            )
            self.log_test("Import browser integration modules", True)
            
            # Test detector instantiation
            detector = BrowserCommandDetector()
            self.log_test("Browser command detector", True)
            
            # Test router instantiation
            router = BrowserTaskRouter()
            self.log_test("Browser task router", True)
            
            return True
            
        except Exception as e:
            self.log_test("Browser integration import", False, str(e))
            return False
    
    async def test_3_command_detection(self):
        """Test 3: Browser command detection"""
        print("\n🔍 Test 3: Command Detection")
        print("=" * 50)
        
        try:
            from browser_integration import is_browser_command, BrowserCommandDetector
            
            test_cases = [
                # Should be detected as browser commands
                ("go to google.com", True),
                ("search for python on stackoverflow", True),
                ("visit https://example.com", True),
                ("take a screenshot of the page", True),
                ("navigate to github.com", True),
                ("open facebook.com", True),
                ("browse to amazon.com", True),
                
                # Should NOT be detected as browser commands
                ("Hello, how are you?", False),
                ("What is the weather today?", False),
                ("Tell me a joke", False),
                ("Calculate 2 + 2", False),
                ("Write a Python function", False),
            ]
            
            all_passed = True
            for message, expected in test_cases:
                result = is_browser_command(message)
                passed = result == expected
                if not passed:
                    all_passed = False
                self.log_test(f"Detect: '{message[:30]}...'", passed, 
                             f"Expected: {expected}, Got: {result}")
            
            return all_passed
            
        except Exception as e:
            self.log_test("Command detection", False, str(e))
            return False
    
    async def test_4_url_extraction(self):
        """Test 4: URL extraction from messages"""
        print("\n Test 4: URL Extraction")
        print("=" * 50)
        
        try:
            from browser_integration import BrowserCommandDetector
            
            test_cases = [
                ("go to https://google.com", "https://google.com"),
                ("visit www.example.com", "https://www.example.com"),
                ("navigate to github.com", "https://github.com"),
                ("open facebook.com", "https://facebook.com"),
                ("search for python on stackoverflow.com", "https://stackoverflow.com"),
                ("Hello, how are you?", None),  # No URL
                ("What is the weather?", None),  # No URL
            ]
            
            all_passed = True
            for message, expected_url in test_cases:
                extracted_url = BrowserCommandDetector.extract_url(message)
                passed = extracted_url == expected_url
                if not passed:
                    all_passed = False
                self.log_test(f"Extract URL: '{message[:30]}...'", passed,
                             f"Expected: {expected_url}, Got: {extracted_url}")
            
            return all_passed
            
        except Exception as e:
            self.log_test("URL extraction", False, str(e))
            return False
    
    async def test_5_browser_router_initialization(self):
        """Test 5: Browser router initialization and status"""
        print("\n🛣️ Test 5: Browser Router")
        print("=" * 50)
        
        try:
            from browser_integration import BrowserTaskRouter
            
            router = BrowserTaskRouter()
            self.log_test("Router initialization", True)
            
            # Test status check
            status = router.get_browser_status()
            self.log_test("Router status check", True, f"Status: {status.get('available', 'N/A')}")
            
            return True
            
        except Exception as e:
            self.log_test("Browser router", False, str(e))
            return False
    
    async def test_6_backend_integration(self):
        """Test 6: Backend integration endpoints"""
        print("\n⚙️ Test 6: Backend Integration")
        print("=" * 50)
        
        try:
            # Test if main backend can import browser components
            from main import app
            self.log_test("Backend app import", True)
            
            # Check if browser endpoints exist
            routes = [route.path for route in app.routes]
            browser_routes = [route for route in routes if 'browser' in route]
            
            has_browser_endpoints = len(browser_routes) > 0
            self.log_test("Browser endpoints", has_browser_endpoints, 
                         f"Found routes: {browser_routes}")
            
            return has_browser_endpoints
            
        except Exception as e:
            self.log_test("Backend integration", False, str(e))
            return False
    
    async def test_7_simple_browser_task(self):
        """Test 7: Simple browser automation task"""
        print("\n🚀 Test 7: Simple Browser Task")
        print("=" * 50)
        
        try:
            from autonomous_browser_agent import autonomous_browser
            
            # Check if environment is ready
            status = autonomous_browser.get_status()
            if not status.get("environment_ready", False):
                self.log_test("Simple browser task", False, "Environment not ready")
                return False
            
            # Simple test task - just navigate to a simple page
            test_task = "go to https://httpbin.org/get"
            
            print(f"Executing task: {test_task}")
            result = await autonomous_browser.execute_browser_task(
                task=test_task,
                max_steps=5,
                headless=True
            )
            
            success = result.get("success", False)
            self.log_test("Simple browser task", success, 
                         f"Steps executed: {result.get('steps_executed', 0)}")
            
            return success
            
        except Exception as e:
            self.log_test("Simple browser task", False, str(e))
            return False
    
    async def test_8_streaming_browser_task(self):
        """Test 8: Streaming browser automation task"""
        print("\n📡 Test 8: Streaming Browser Task")
        print("=" * 50)
        
        try:
            from autonomous_browser_agent import autonomous_browser
            
            # Check if environment is ready
            status = autonomous_browser.get_status()
            if not status.get("environment_ready", False):
                self.log_test("Streaming browser task", False, "Environment not ready")
                return False
            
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
                print(f"  Step {steps_received}: {update.get('step_type', 'unknown')}")
                
                if steps_received >= 3:  # Limit for test
                    break
            
            success = steps_received > 0
            self.log_test("Streaming browser task", success, 
                         f"Steps received: {steps_received}")
            
            return success
            
        except Exception as e:
            self.log_test("Streaming browser task", False, str(e))
            return False
    
    async def test_9_browser_use_integration(self):
        """Test 9: Browser-use framework integration"""
        print("\n🔧 Test 9: Browser-Use Integration")
        print("=" * 50)
        
        try:
            # Check if browser-use directory exists
            browser_use_dir = Path("browser-use-webui")
            if not browser_use_dir.exists():
                self.log_test("Browser-use directory", False, "Directory not found")
                return False
            
            self.log_test("Browser-use directory", True)
            
            # Check if key files exist
            key_files = [
                "browser-use-webui/webui.py",
                "browser-use-webui/src/agent/browser_use/browser_use_agent.py",
                "browser-use-webui/src/browser/custom_browser.py"
            ]
            
            all_files_exist = True
            for file_path in key_files:
                exists = Path(file_path).exists()
                if not exists:
                    all_files_exist = False
                self.log_test(f"File exists: {file_path}", exists)
            
            return all_files_exist
            
        except Exception as e:
            self.log_test("Browser-use integration", False, str(e))
            return False
    
    async def test_10_complete_flow_simulation(self):
        """Test 10: Complete flow simulation"""
        print("\n🔄 Test 10: Complete Flow Simulation")
        print("=" * 50)
        
        try:
            from browser_integration import handle_browser_message, is_browser_command
            
            # Simulate a complete user interaction flow
            test_messages = [
                "Hello, can you help me?",  # Should not trigger browser
                "go to google.com",         # Should trigger browser
                "search for python tutorials",  # Should trigger browser
                "What is the weather?",     # Should not trigger browser
            ]
            
            results = []
            for message in test_messages:
                is_browser = is_browser_command(message)
                if is_browser:
                    result = await handle_browser_message(message)
                    results.append(result.get("success", False))
                else:
                    results.append(True)  # Non-browser messages are handled normally
            
            # Check if all messages were processed
            all_processed = all(results)
            self.log_test("Complete flow simulation", all_processed,
                         f"Processed {len(results)}/{len(test_messages)} messages successfully")
            
            return all_processed
            
        except Exception as e:
            self.log_test("Complete flow simulation", False, str(e))
            return False
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ Failed Tests:")
            for test_name, result in self.test_results.items():
                if not result["success"]:
                    print(f"  - {test_name}: {result['details']}")
        
        print(f"\n⏱️ Total Time: {time.time() - self.start_time:.2f} seconds")
        
        return passed_tests == total_tests
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🧪 COMPLETE BROWSER AUTOMATION FLOW TEST")
        print("=" * 60)
        print("This test will verify the entire browser automation system")
        print("from environment setup to task execution.")
        print("=" * 60)
        
        # Run tests in order
        tests = [
            ("Environment Setup", self.test_1_environment_setup),
            ("Browser Integration Import", self.test_2_browser_integration_import),
            ("Command Detection", self.test_3_command_detection),
            ("URL Extraction", self.test_4_url_extraction),
            ("Browser Router", self.test_5_browser_router_initialization),
            ("Backend Integration", self.test_6_backend_integration),
            ("Browser-Use Integration", self.test_9_browser_use_integration),
            ("Simple Browser Task", self.test_7_simple_browser_task),
            ("Streaming Browser Task", self.test_8_streaming_browser_task),
            ("Complete Flow Simulation", self.test_10_complete_flow_simulation),
        ]
        
        for test_name, test_func in tests:
            try:
                await test_func()
            except Exception as e:
                self.log_test(test_name, False, f"Test crashed: {str(e)}")
        
        # Print summary
        return self.print_summary()


async def main():
    """Main test runner"""
    tester = BrowserAutomationTester()
    
    try:
        success = await tester.run_all_tests()
        
        if success:
            print("\n🎉 All tests passed! Browser automation system is working correctly.")
            return 0
        else:
            print("\n⚠️ Some tests failed. Please check the details above.")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️ Test interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test runner crashed: {str(e)}")
        return 1


if __name__ == "__main__":
    # Run the complete test suite
    exit_code = asyncio.run(main())
    sys.exit(exit_code) 