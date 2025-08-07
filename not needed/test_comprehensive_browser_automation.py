#!/usr/bin/env python3
"""
Comprehensive Browser Automation System Test Suite
Tests the complete browser automation system with right panel functionality.
"""

import asyncio
import websockets
import json
import time
import subprocess
import sys
import os
from datetime import datetime
import base64
import requests
from pathlib import Path

class BrowserAutomationTester:
    def __init__(self):
        self.backend_url = "ws://localhost:8000"
        self.frontend_url = "http://localhost:3000"
        self.session_id = f"test_session_{int(time.time())}"
        self.test_results = []
        self.websocket = None
        self.test_start_time = None
        self.unicode_errors = []
        
    async def connect_websocket(self):
        """Connect to WebSocket endpoint"""
        try:
            ws_url = f"{self.backend_url}/ws/streaming/{self.session_id}"
            print(f"[INFO] Connecting to WebSocket: {ws_url}")
            self.websocket = await websockets.connect(ws_url)
            print("[OK] WebSocket connected successfully")
            return True
        except Exception as e:
            print(f"[ERROR] WebSocket connection failed: {e}")
            return False
    
    async def send_message(self, message, use_agents=True, timeout=60):
        """Send a message and collect responses"""
        if not self.websocket:
            return {"error": "WebSocket not connected"}
        
        print(f"\n[TEST] Sending message: {message}")
        
        # Send the message
        request = {
            "type": "chat_message",
            "content": message,
            "provider": "openrouter",
            "model": "openrouter/horizon-beta",
            "use_agents": use_agents
        }
        
        await self.websocket.send(json.dumps(request))
        
        # Collect responses
        responses = []
        start_time = time.time()
        message_complete = False
        
        while time.time() - start_time < timeout and not message_complete:
            try:
                response = await asyncio.wait_for(self.websocket.recv(), timeout=5.0)
                data = json.loads(response)
                responses.append(data)
                
                # Check for Unicode errors
                try:
                    json.dumps(data, ensure_ascii=False)
                except UnicodeEncodeError as e:
                    self.unicode_errors.append({
                        "test": message,
                        "error": str(e),
                        "data": str(data)
                    })
                
                print(f"[RESPONSE] {data.get('type', 'unknown')}: {data.get('message', '')[:100]}")
                
                # Check for completion
                if data.get('type') in ['message_complete', 'browser_automation_completed', 'browser_automation_failed', 'browser_automation_error']:
                    message_complete = True
                    
            except asyncio.TimeoutError:
                print("[WARNING] Response timeout, continuing...")
                continue
            except Exception as e:
                print(f"[ERROR] Response error: {e}")
                break
        
        return {
            "message": message,
            "responses": responses,
            "completed": message_complete,
            "duration": time.time() - start_time
        }
    
    def check_file_creation(self, filename):
        """Check if a file was created and return its contents"""
        filepath = Path(filename)
        if filepath.exists():
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                return {
                    "exists": True,
                    "size": filepath.stat().st_size,
                    "content": content[:500]  # First 500 chars
                }
            except Exception as e:
                return {
                    "exists": True,
                    "error": str(e)
                }
        return {"exists": False}
    
    def analyze_right_panel_functionality(self, responses):
        """Analyze responses for right panel functionality"""
        panel_indicators = {
            "browser_automation_start": False,
            "browser_screenshot": False,
            "code_execution_start": False,
            "code_execution_result": False,
            "browser_automation_completed": False,
            "progress_updates": 0
        }
        
        for response in responses:
            response_type = response.get('type', '')
            if response_type in panel_indicators:
                if response_type in ['browser_automation_start', 'browser_screenshot', 'code_execution_start', 'code_execution_result', 'browser_automation_completed']:
                    panel_indicators[response_type] = True
                elif response_type == 'agent_update':
                    panel_indicators['progress_updates'] += 1
        
        return panel_indicators
    
    async def test_basic_browser_automation(self):
        """Test 1: Basic browser automation - go to google.com"""
        print("\n" + "="*50)
        print("TEST 1: Basic Browser Automation")
        print("="*50)
        
        result = await self.send_message("go to google.com", use_agents=True)
        
        # Analyze results
        success = any(r.get('type') == 'browser_automation_completed' for r in result['responses'])
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        test_result = {
            "test_name": "Basic Browser Automation",
            "command": "go to google.com",
            "success": success,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Success: {success}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        print(f"[RESULT] Right panel indicators: {panel_data}")
        
        return test_result
    
    async def test_page_title_extraction(self):
        """Test 2: Advanced browser test - get page title"""
        print("\n" + "="*50)
        print("TEST 2: Page Title Extraction")
        print("="*50)
        
        result = await self.send_message("go to google.com and get the page title", use_agents=True)
        
        # Look for title in responses
        title_found = False
        for response in result['responses']:
            content = str(response.get('message', '')) + str(response.get('data', ''))
            if 'google' in content.lower() and ('title' in content.lower() or 'Google' in content):
                title_found = True
                break
        
        success = any(r.get('type') == 'browser_automation_completed' for r in result['responses'])
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        test_result = {
            "test_name": "Page Title Extraction",
            "command": "go to google.com and get the page title",
            "success": success and title_found,
            "title_found": title_found,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Success: {success and title_found}")
        print(f"[RESULT] Title found: {title_found}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        
        return test_result
    
    async def test_search_functionality(self):
        """Test 3: Search functionality"""
        print("\n" + "="*50)
        print("TEST 3: Search Functionality")
        print("="*50)
        
        result = await self.send_message("search for 'browser automation' on google.com", use_agents=True)
        
        success = any(r.get('type') == 'browser_automation_completed' for r in result['responses'])
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        # Look for search results
        search_completed = False
        for response in result['responses']:
            content = str(response.get('message', '')) + str(response.get('data', ''))
            if 'search' in content.lower() and 'automation' in content.lower():
                search_completed = True
                break
        
        test_result = {
            "test_name": "Search Functionality",
            "command": "search for 'browser automation' on google.com",
            "success": success and search_completed,
            "search_completed": search_completed,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Success: {success and search_completed}")
        print(f"[RESULT] Search completed: {search_completed}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        
        return test_result
    
    async def test_screenshot_functionality(self):
        """Test 4: Screenshot and description"""
        print("\n" + "="*50)
        print("TEST 4: Screenshot and Description")
        print("="*50)
        
        result = await self.send_message("go to google.com, take a screenshot, and describe what you see", use_agents=True)
        
        success = any(r.get('type') == 'browser_automation_completed' for r in result['responses'])
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        # Look for screenshot
        screenshot_taken = False
        description_provided = False
        
        for response in result['responses']:
            if response.get('type') == 'browser_screenshot':
                screenshot_taken = True
            
            content = str(response.get('message', '')) + str(response.get('data', ''))
            if ('see' in content.lower() or 'page' in content.lower() or 'google' in content.lower()) and len(content) > 50:
                description_provided = True
        
        test_result = {
            "test_name": "Screenshot and Description",
            "command": "go to google.com, take a screenshot, and describe what you see",
            "success": success and screenshot_taken,
            "screenshot_taken": screenshot_taken,
            "description_provided": description_provided,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Success: {success and screenshot_taken}")
        print(f"[RESULT] Screenshot taken: {screenshot_taken}")
        print(f"[RESULT] Description provided: {description_provided}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        
        return test_result
    
    async def test_file_output(self):
        """Test 5: File creation and output"""
        print("\n" + "="*50)
        print("TEST 5: File Output")
        print("="*50)
        
        # Clean up any existing test file
        test_file = "links.txt"
        if os.path.exists(test_file):
            os.remove(test_file)
        
        result = await self.send_message("go to google.com, extract the main links, and save them to links.txt", use_agents=True)
        
        success = any(r.get('type') == 'browser_automation_completed' for r in result['responses'])
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        # Check if file was created
        time.sleep(2)  # Give time for file creation
        file_info = self.check_file_creation(test_file)
        
        test_result = {
            "test_name": "File Output",
            "command": "go to google.com, extract the main links, and save them to links.txt",
            "success": success and file_info['exists'],
            "file_created": file_info['exists'],
            "file_info": file_info,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Success: {success and file_info['exists']}")
        print(f"[RESULT] File created: {file_info['exists']}")
        print(f"[RESULT] File info: {file_info}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        
        return test_result
    
    async def test_error_handling(self):
        """Test 6: Error handling"""
        print("\n" + "="*50)
        print("TEST 6: Error Handling")
        print("="*50)
        
        result = await self.send_message("navigate to an invalid website that does not exist: https://thisdoesnotexist12345.com", use_agents=True)
        
        # Look for error handling
        error_handled = False
        for response in result['responses']:
            response_type = response.get('type', '')
            if response_type in ['browser_automation_failed', 'browser_automation_error', 'error']:
                error_handled = True
                break
        
        panel_data = self.analyze_right_panel_functionality(result['responses'])
        
        test_result = {
            "test_name": "Error Handling",
            "command": "navigate to an invalid website",
            "success": error_handled,  # Success means error was properly handled
            "error_handled": error_handled,
            "completed": result['completed'],
            "duration": result['duration'],
            "responses_count": len(result['responses']),
            "right_panel_indicators": panel_data,
            "unicode_errors": len([e for e in self.unicode_errors if e['test'] == result['message']])
        }
        
        self.test_results.append(test_result)
        
        print(f"[RESULT] Error properly handled: {error_handled}")
        print(f"[RESULT] Duration: {result['duration']:.2f}s")
        
        return test_result
    
    def generate_comprehensive_report(self):
        """Generate final comprehensive test report"""
        print("\n" + "="*70)
        print("COMPREHENSIVE TEST REPORT")
        print("="*70)
        
        total_tests = len(self.test_results)
        successful_tests = sum(1 for test in self.test_results if test['success'])
        total_duration = sum(test['duration'] for test in self.test_results)
        total_responses = sum(test['responses_count'] for test in self.test_results)
        total_unicode_errors = len(self.unicode_errors)
        
        # Overall statistics
        print(f"""
OVERALL RESULTS:
[PASS] Tests Passed: {successful_tests}/{total_tests} ({successful_tests/total_tests*100:.1f}%)
[TIME] Total Duration: {total_duration:.2f} seconds
[MSGS] Total Responses: {total_responses}
[UNICODE] Unicode Errors: {total_unicode_errors}
[DATE] Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

DETAILED TEST RESULTS:
""")
        
        # Detailed results for each test
        for i, test in enumerate(self.test_results, 1):
            status = "[PASS]" if test['success'] else "[FAIL]"
            print(f"{i}. {test['test_name']}: {status}")
            print(f"   Command: {test['command']}")
            print(f"   Duration: {test['duration']:.2f}s")
            print(f"   Completed: {test['completed']}")
            print(f"   Responses: {test['responses_count']}")
            print(f"   Unicode Errors: {test['unicode_errors']}")
            
            # Right panel indicators
            panel = test['right_panel_indicators']
            panel_score = sum([
                panel.get('browser_automation_start', False),
                panel.get('browser_screenshot', False),
                panel.get('browser_automation_completed', False),
                bool(panel.get('progress_updates', 0))
            ])
            print(f"   Right Panel Score: {panel_score}/4")
            print()
        
        # Right panel functionality analysis
        print("RIGHT PANEL FUNCTIONALITY ANALYSIS:")
        panel_stats = {
            'browser_automation_start': 0,
            'browser_screenshot': 0,
            'browser_automation_completed': 0,
            'progress_updates': 0
        }
        
        for test in self.test_results:
            panel = test['right_panel_indicators']
            for key in panel_stats:
                if key == 'progress_updates':
                    panel_stats[key] += panel.get(key, 0)
                else:
                    panel_stats[key] += 1 if panel.get(key, False) else 0
        
        print(f"   Browser Start Events: {panel_stats['browser_automation_start']}/{total_tests}")
        print(f"   Screenshots Captured: {panel_stats['browser_screenshot']}/{total_tests}")
        print(f"   Completion Events: {panel_stats['browser_automation_completed']}/{total_tests}")
        print(f"   Total Progress Updates: {panel_stats['progress_updates']}")
        
        # Unicode error details
        if self.unicode_errors:
            print(f"\nUNICODE ERRORS ({len(self.unicode_errors)}):")
            for error in self.unicode_errors:
                print(f"   Test: {error['test']}")
                print(f"   Error: {error['error']}")
                print()
        else:
            print("\n[OK] NO UNICODE ERRORS DETECTED")
        
        # Performance metrics
        avg_duration = total_duration / total_tests if total_tests > 0 else 0
        avg_responses = total_responses / total_tests if total_tests > 0 else 0
        
        print(f"""
PERFORMANCE METRICS:
[STATS] Average Test Duration: {avg_duration:.2f} seconds
[STATS] Average Responses per Test: {avg_responses:.1f}
[PERF] System Responsiveness: {'Good' if avg_duration < 30 else 'Needs Improvement'}

SYSTEM ASSESSMENT:
""")
        
        # Final assessment
        if successful_tests == total_tests and total_unicode_errors == 0:
            assessment = "[EXCELLENT] All tests passed with no Unicode errors"
        elif successful_tests >= total_tests * 0.8 and total_unicode_errors == 0:
            assessment = "[GOOD] Most tests passed with no Unicode errors"
        elif total_unicode_errors == 0:
            assessment = "[NEEDS IMPROVEMENT] Some tests failed but no Unicode errors"
        else:
            assessment = "[CRITICAL] Tests failed and Unicode errors detected"
        
        print(assessment)
        print("="*70)
        
        return {
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "success_rate": successful_tests/total_tests*100 if total_tests > 0 else 0,
            "total_duration": total_duration,
            "unicode_errors": total_unicode_errors,
            "assessment": assessment,
            "detailed_results": self.test_results
        }
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("Starting Comprehensive Browser Automation Test Suite")
        print(f"Session ID: {self.session_id}")
        print(f"Test Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Connect to WebSocket
        if not await self.connect_websocket():
            print("[CRITICAL] Cannot connect to WebSocket. Ensure backend is running.")
            return False
        
        try:
            # Run all tests
            await self.test_basic_browser_automation()
            await self.test_page_title_extraction()
            await self.test_search_functionality()
            await self.test_screenshot_functionality()
            await self.test_file_output()
            await self.test_error_handling()
            
            # Generate final report
            report = self.generate_comprehensive_report()
            
            # Save report to file
            with open(f"test_report_{int(time.time())}.json", 'w') as f:
                json.dump(report, f, indent=2)
            
            return report
            
        finally:
            if self.websocket:
                await self.websocket.close()

async def main():
    """Main test runner"""
    tester = BrowserAutomationTester()
    report = await tester.run_all_tests()
    
    if report:
        print(f"\n[SUCCESS] Test suite completed successfully!")
        print(f"[RATE] Success Rate: {report['success_rate']:.1f}%")
        print(f"[UNICODE] Unicode Errors: {report['unicode_errors']}")
        return report['success_rate'] > 80 and report['unicode_errors'] == 0
    else:
        print("\n[ERROR] Test suite failed to run")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)