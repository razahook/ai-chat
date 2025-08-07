#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive test suite for browser automation with right panel functionality
"""
import asyncio
import websockets
import json
import time
import sys
import os
from datetime import datetime

# Fix Unicode output issues on Windows
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())

class BrowserAutomationTester:
    def __init__(self):
        self.ws_url = "ws://localhost:8000/ws/streaming/test_session"
        self.test_results = []
        self.start_time = time.time()
        
    async def connect_websocket(self):
        """Establish WebSocket connection"""
        try:
            self.websocket = await websockets.connect(self.ws_url)
            print("✅ WebSocket connection established")
            return True
        except Exception as e:
            print(f"❌ WebSocket connection failed: {e}")
            return False
    
    async def send_command(self, command, timeout=60):
        """Send command and collect all responses"""
        print(f"\n🚀 Sending command: '{command}'")
        responses = []
        
        try:
            # Send command as a chat message for browser automation
            message = {
                "type": "chat_message",
                "content": command,  # Fixed: use "content" not "message"
                "provider": "openrouter",
                "timestamp": datetime.now().isoformat()
            }
            await self.websocket.send(json.dumps(message))
            print("📤 Command sent")
            
            # Collect responses with timeout
            start_time = time.time()
            while time.time() - start_time < timeout:
                try:
                    response = await asyncio.wait_for(self.websocket.recv(), timeout=5.0)
                    data = json.loads(response)
                    responses.append(data)
                    
                    # Print real-time updates
                    msg_type = data.get('type', 'unknown')
                    if msg_type == 'browser_automation_start':
                        print(f"🚀 Browser automation started: {data.get('message', '')}")
                    elif msg_type == 'browser_automation_completed':
                        print(f"✅ Browser automation completed!")
                        break
                    elif msg_type == 'browser_automation_failed':
                        print(f"❌ Browser automation failed: {data.get('error', 'Unknown')}")
                        break
                    elif msg_type == 'browser_automation_error':
                        print(f"💥 Browser automation error: {data.get('error', 'Unknown')}")
                        break
                    elif msg_type in ['progress', 'result', 'completion']:
                        print(f"📊 {msg_type}: {data.get('message', data.get('result', 'Processing...'))}")
                        if msg_type == 'completion':
                            break
                    elif msg_type == 'message_complete':
                        print(f"🤖 AI Response completed")
                        break
                    else:
                        # Print any other message types for debugging
                        print(f"🔍 {msg_type}: {str(data)[:80]}...")
                        
                except asyncio.TimeoutError:
                    # No more messages, task might be complete
                    break
                except Exception as e:
                    print(f"⚠️ Response parsing error: {e}")
                    break
                    
        except Exception as e:
            print(f"❌ Command execution failed: {e}")
            responses.append({"type": "error", "error": str(e)})
            
        return responses
    
    async def test_basic_navigation(self):
        """Test 1: Basic navigation to Google"""
        print("\n" + "="*60)
        print("🧪 TEST 1: Basic Navigation - 'go to google.com'")
        print("="*60)
        
        responses = await self.send_command("go to google.com")
        
        # Analyze responses
        has_browser_start = any(r.get('type') == 'browser_automation_start' for r in responses)
        has_browser_completion = any(r.get('type') == 'browser_automation_completed' for r in responses)
        has_browser_errors = any(r.get('type') in ['browser_automation_failed', 'browser_automation_error'] for r in responses)
        
        result = {
            "test": "Basic Navigation",
            "command": "go to google.com",
            "responses_count": len(responses),
            "has_browser_start": has_browser_start,
            "has_browser_completion": has_browser_completion,
            "has_browser_errors": has_browser_errors,
            "success": has_browser_start and not has_browser_errors  # Success if it started and no errors
        }
        
        self.test_results.append(result)
        print(f"📋 Test Result: {'✅ PASS' if result['success'] else '❌ FAIL'}")
        return result
    
    async def test_data_extraction(self):
        """Test 2: Data extraction - scrape page title"""
        print("\n" + "="*60)
        print("🧪 TEST 2: Data Extraction - 'go to google.com and scrape the page title'")
        print("="*60)
        
        responses = await self.send_command("go to google.com and scrape the page title")
        
        # Look for scraped data
        scraped_data = None
        for response in responses:
            if response.get('type') == 'result' and 'title' in str(response).lower():
                scraped_data = response
                break
        
        has_data = scraped_data is not None
        has_errors = any(r.get('type') == 'error' for r in responses)
        
        result = {
            "test": "Data Extraction",
            "command": "go to google.com and scrape the page title",
            "responses_count": len(responses),
            "has_scraped_data": has_data,
            "scraped_content": str(scraped_data) if scraped_data else None,
            "has_errors": has_errors,
            "success": has_data and not has_errors
        }
        
        self.test_results.append(result)
        print(f"📋 Test Result: {'✅ PASS' if result['success'] else '❌ FAIL'}")
        if has_data:
            print(f"📄 Scraped Data: {scraped_data}")
        return result
    
    async def test_complete_workflow(self):
        """Test 3: Complete workflow - browse, scrape, save to file"""
        print("\n" + "="*60)
        print("🧪 TEST 3: Complete Workflow - 'go to google.com, scrape the main search suggestions, and save them to a file called google_suggestions.txt'")
        print("="*60)
        
        # First remove any existing file
        test_file = "google_suggestions.txt"
        if os.path.exists(test_file):
            os.remove(test_file)
            print(f"🗑️ Removed existing {test_file}")
        
        responses = await self.send_command("go to google.com, scrape the main search suggestions, and save them to a file called google_suggestions.txt")
        
        # Check if file was created
        file_created = os.path.exists(test_file)
        file_content = None
        if file_created:
            try:
                with open(test_file, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                print(f"📁 File created: {test_file}")
                print(f"📄 File content length: {len(file_content)} characters")
            except Exception as e:
                print(f"⚠️ Could not read file: {e}")
        
        has_errors = any(r.get('type') == 'error' for r in responses)
        
        result = {
            "test": "Complete Workflow",
            "command": "go to google.com, scrape suggestions, save to file",
            "responses_count": len(responses),
            "file_created": file_created,
            "file_content_length": len(file_content) if file_content else 0,
            "has_errors": has_errors,
            "success": file_created and not has_errors
        }
        
        self.test_results.append(result)
        print(f"📋 Test Result: {'✅ PASS' if result['success'] else '❌ FAIL'}")
        return result
    
    async def test_error_handling(self):
        """Test error handling with invalid command"""
        print("\n" + "="*60)
        print("🧪 TEST 4: Error Handling - Invalid command")
        print("="*60)
        
        responses = await self.send_command("invalid browser command that should fail")
        
        has_error_response = any(r.get('type') == 'error' for r in responses)
        
        result = {
            "test": "Error Handling",
            "command": "invalid browser command",
            "responses_count": len(responses),
            "has_error_response": has_error_response,
            "success": has_error_response  # Success means it properly handled the error
        }
        
        self.test_results.append(result)
        print(f"📋 Test Result: {'✅ PASS' if result['success'] else '❌ FAIL'}")
        return result
    
    async def run_all_tests(self):
        """Run all test cases"""
        print("🔧 Starting Comprehensive Browser Automation Tests")
        print("=" * 60)
        
        if not await self.connect_websocket():
            return False
        
        try:
            # Run all tests
            await self.test_basic_navigation()
            await asyncio.sleep(2)  # Brief pause between tests
            
            await self.test_data_extraction()
            await asyncio.sleep(2)
            
            await self.test_complete_workflow()
            await asyncio.sleep(2)
            
            await self.test_error_handling()
            
        except Exception as e:
            print(f"❌ Test execution failed: {e}")
            return False
        finally:
            await self.websocket.close()
            print("🔌 WebSocket connection closed")
        
        # Generate final report
        self.generate_report()
        return True
    
    def generate_report(self):
        """Generate comprehensive test report"""
        print("\n" + "="*80)
        print("📊 COMPREHENSIVE TEST REPORT")
        print("="*80)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['success'])
        
        print(f"📈 Test Summary: {passed_tests}/{total_tests} tests passed")
        print(f"⏱️ Total execution time: {time.time() - self.start_time:.2f} seconds")
        print()
        
        for i, result in enumerate(self.test_results, 1):
            status = "✅ PASS" if result['success'] else "❌ FAIL"
            print(f"{i}. {result['test']}: {status}")
            print(f"   Command: {result['command']}")
            print(f"   Responses: {result['responses_count']}")
            
            if 'has_scraped_data' in result:
                print(f"   Data extracted: {'Yes' if result['has_scraped_data'] else 'No'}")
            
            if 'file_created' in result:
                print(f"   File created: {'Yes' if result['file_created'] else 'No'}")
                if result['file_created']:
                    print(f"   File size: {result['file_content_length']} characters")
            
            if result['has_errors']:
                print(f"   ⚠️ Errors detected")
            print()
        
        # Overall assessment
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED - Browser automation is working correctly!")
        elif passed_tests > total_tests / 2:
            print("⚠️ PARTIALLY SUCCESSFUL - Some issues detected")
        else:
            print("❌ MAJOR ISSUES - Browser automation needs attention")
        
        print("="*80)

async def main():
    tester = BrowserAutomationTester()
    success = await tester.run_all_tests()
    return success

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
        sys.exit(1)