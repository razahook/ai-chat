#!/usr/bin/env python3
"""
Comprehensive API Endpoint Testing for Enhanced AI System
Tests all new API endpoints as specified in the requirements
"""

import asyncio
import subprocess
import time
import sys
import os
import requests
import json
from typing import Dict, Any

class APITester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.server_process = None
        self.test_results = []
    
    def start_server(self) -> bool:
        """Start the enhanced backend server"""
        print("Starting enhanced backend server...")
        try:
            self.server_process = subprocess.Popen(
                [sys.executable, 'main.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            # Wait for server to start
            time.sleep(5)
            
            # Check if server is running
            if self.server_process.poll() is None:
                # Test basic connectivity
                response = requests.get(f"{self.base_url}/health", timeout=10)
                if response.status_code == 200:
                    print("[OK] Enhanced backend server started successfully")
                    return True
                else:
                    print(f"[ERROR] Server health check failed: {response.status_code}")
                    return False
            else:
                print("[ERROR] Server process terminated unexpectedly")
                return False
                
        except Exception as e:
            print(f"[ERROR] Failed to start server: {e}")
            return False
    
    def stop_server(self):
        """Stop the enhanced backend server"""
        if self.server_process:
            self.server_process.terminate()
            time.sleep(2)
            if self.server_process.poll() is None:
                self.server_process.kill()
            print("[OK] Server stopped")
    
    def test_endpoint(self, method: str, endpoint: str, data: Dict[Any, Any] = None, expected_status: int = 200) -> Dict[str, Any]:
        """Test a single API endpoint"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, timeout=30)
            else:
                return {"success": False, "error": f"Unsupported method: {method}"}
            
            result = {
                "endpoint": endpoint,
                "method": method,
                "status_code": response.status_code,
                "success": response.status_code == expected_status,
                "response_size": len(response.content),
                "content_type": response.headers.get("content-type", "")
            }
            
            # Try to parse JSON response
            try:
                result["response_data"] = response.json()
            except:
                result["response_text"] = response.text[:200]
            
            return result
            
        except requests.exceptions.Timeout:
            return {"endpoint": endpoint, "method": method, "success": False, "error": "Request timeout"}
        except Exception as e:
            return {"endpoint": endpoint, "method": method, "success": False, "error": str(e)}
    
    def run_all_tests(self):
        """Run all API endpoint tests"""
        print("\n" + "="*60)
        print("ENHANCED AI SYSTEM - API ENDPOINT TESTING")
        print("="*60)
        
        # Test basic endpoints
        print("\n1. BASIC SYSTEM ENDPOINTS")
        basic_endpoints = [
            ("GET", "/", {}),
            ("GET", "/health", {}),
            ("GET", "/providers", {}),
            ("GET", "/stats", {})
        ]
        
        for method, endpoint, data in basic_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
        
        # Test MCP endpoints
        print("\n2. MCP INTEGRATION ENDPOINTS")
        mcp_endpoints = [
            ("GET", "/mcp/servers", {}),
            ("GET", "/mcp/capabilities", {}), 
            ("GET", "/mcp/tools/list", {}),
            ("GET", "/mcp/server/status", {}),
            ("GET", "/mcp/server/start", {})
        ]
        
        for method, endpoint, data in mcp_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
        
        # Test enhanced agent endpoints
        print("\n3. ENHANCED AGENT ENDPOINTS")
        agent_endpoints = [
            ("GET", "/agents/modes", {}),
            ("GET", "/agents/enhanced/status", {}),
            ("GET", "/agents/status", {})
        ]
        
        for method, endpoint, data in agent_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
        
        # Test code generation endpoints
        print("\n4. CODE GENERATION ENDPOINTS")
        code_endpoints = [
            ("GET", "/code/validation-levels", {}),
            ("POST", "/code/validate", {
                "code": "def hello(): return 'world'",
                "language": "python",
                "validation_level": "standard"
            })
        ]
        
        for method, endpoint, data in code_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
        
        # Test marketplace endpoints
        print("\n5. MARKETPLACE ENDPOINTS")
        marketplace_endpoints = [
            ("GET", "/marketplace/servers", {}),
            ("GET", "/marketplace/categories", {}),
            ("GET", "/marketplace/stats", {}),
            ("GET", "/marketplace/featured", {})
        ]
        
        for method, endpoint, data in marketplace_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
        
        # Test configuration endpoints
        print("\n6. CONFIGURATION ENDPOINTS")
        config_endpoints = [
            ("GET", "/config", {}),
            ("GET", "/config/validate", {})
        ]
        
        for method, endpoint, data in config_endpoints:
            result = self.test_endpoint(method, endpoint, data)
            self.test_results.append(result)
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {method} {endpoint} - {result.get('status_code', 'ERROR')}")
    
    def generate_report(self):
        """Generate comprehensive test report"""
        print("\n" + "="*60)
        print("TEST RESULTS SUMMARY")
        print("="*60)
        
        total_tests = len(self.test_results)
        successful_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - successful_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print(f"\nFAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    error = result.get("error", f"Status {result.get('status_code', 'unknown')}")
                    print(f"  - {result['method']} {result['endpoint']}: {error}")
        
        return {
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "failed_tests": failed_tests,
            "success_rate": (successful_tests/total_tests)*100,
            "results": self.test_results
        }

def main():
    """Main test execution"""
    tester = APITester()
    
    try:
        # Start server
        if not tester.start_server():
            print("[ERROR] Failed to start server. Exiting.")
            return False
        
        # Run tests
        tester.run_all_tests()
        
        # Generate report
        report = tester.generate_report()
        
        # Save report
        with open("api_test_report.json", "w") as f:
            json.dump(report, f, indent=2)
        
        print(f"\n[OK] Test report saved to api_test_report.json")
        
        return report["success_rate"] > 80
        
    except Exception as e:
        print(f"[ERROR] Test execution failed: {e}")
        return False
    
    finally:
        # Always stop server
        tester.stop_server()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)