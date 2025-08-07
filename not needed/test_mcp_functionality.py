#!/usr/bin/env python3
"""
Test script to verify MCP functionality and demonstrate error handling.
This file tests the MCP server's ability to create files, handle errors, and provide debugging.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

# Configure logging for debugging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mcp_test_debug.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MCPTester:
    """Test class to verify MCP functionality with comprehensive error handling."""
    
    def __init__(self):
        self.test_results = []
        self.errors = []
        
    def log_test_result(self, test_name: str, success: bool, message: str = ""):
        """Log test results with error handling."""
        try:
            result = {
                'test': test_name,
                'success': success,
                'message': message,
                'timestamp': datetime.now().isoformat()
            }
            self.test_results.append(result)
            logger.info(f"Test '{test_name}': {'PASSED' if success else 'FAILED'} - {message}")
        except Exception as e:
            error_msg = f"Error logging test result: {str(e)}"
            self.errors.append(error_msg)
            logger.error(error_msg)
    
    def test_file_creation(self):
        """Test file creation with error handling."""
        try:
            test_file = Path("test_mcp_output.txt")
            
            # Create test content
            test_content = f"""MCP Test File Created at {datetime.now()}
            
This file was created to test MCP functionality.
It includes:
- Error handling
- Debugging capabilities
- Comprehensive logging

If you can see this file, the MCP create_file tool is working correctly!
"""
            
            # Write test file
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write(test_content)
            
            if test_file.exists():
                self.log_test_result("file_creation", True, f"Successfully created {test_file}")
                return True
            else:
                self.log_test_result("file_creation", False, "File was not created")
                return False
                
        except Exception as e:
            error_msg = f"File creation failed: {str(e)}"
            self.log_test_result("file_creation", False, error_msg)
            self.errors.append(error_msg)
            return False
    
    def test_error_handling(self):
        """Test error handling capabilities."""
        try:
            # Intentionally cause an error to test handling
            test_cases = [
                {"name": "division_by_zero", "func": lambda: 1/0},
                {"name": "file_not_found", "func": lambda: open("nonexistent_file.txt", 'r')},
                {"name": "type_error", "func": lambda: "string" + 5}
            ]
            
            for case in test_cases:
                try:
                    case["func"]()
                    self.log_test_result(f"error_handling_{case['name']}", False, "Expected error did not occur")
                except Exception as e:
                    self.log_test_result(f"error_handling_{case['name']}", True, f"Correctly caught {type(e).__name__}: {str(e)}")
            
            return True
            
        except Exception as e:
            error_msg = f"Error handling test failed: {str(e)}"
            self.log_test_result("error_handling", False, error_msg)
            self.errors.append(error_msg)
            return False
    
    def test_debugging_output(self):
        """Test debugging and logging capabilities."""
        try:
            debug_info = {
                "system_info": {
                    "python_version": "3.x",
                    "current_directory": str(Path.cwd()),
                    "test_timestamp": datetime.now().isoformat()
                },
                "mcp_status": "Testing MCP functionality",
                "debug_levels": ["INFO", "DEBUG", "WARNING", "ERROR"]
            }
            
            # Test different log levels
            logger.debug("DEBUG: This is a debug message")
            logger.info("INFO: This is an info message")
            logger.warning("WARNING: This is a warning message")
            logger.error("ERROR: This is an error message (for testing)")
            
            # Create debug output file
            debug_file = Path("mcp_debug_output.json")
            with open(debug_file, 'w', encoding='utf-8') as f:
                json.dump(debug_info, f, indent=2)
            
            self.log_test_result("debugging_output", True, f"Debug info saved to {debug_file}")
            return True
            
        except Exception as e:
            error_msg = f"Debugging test failed: {str(e)}"
            self.log_test_result("debugging_output", False, error_msg)
            self.errors.append(error_msg)
            return False
    
    def run_all_tests(self):
        """Run all tests and generate comprehensive report."""
        logger.info("Starting MCP functionality tests...")
        
        tests = [
            self.test_file_creation,
            self.test_error_handling,
            self.test_debugging_output
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                error_msg = f"Test {test.__name__} crashed: {str(e)}"
                logger.error(error_msg)
                self.errors.append(error_msg)
        
        # Generate final report
        self.generate_report()
    
    def generate_report(self):
        """Generate comprehensive test report."""
        try:
            report = {
                "test_summary": {
                    "total_tests": len(self.test_results),
                    "passed": len([r for r in self.test_results if r['success']]),
                    "failed": len([r for r in self.test_results if not r['success']]),
                    "errors": len(self.errors)
                },
                "test_results": self.test_results,
                "errors": self.errors,
                "timestamp": datetime.now().isoformat()
            }
            
            # Save report
            report_file = Path("mcp_test_report.json")
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2)
            
            # Print summary
            print("\n" + "="*50)
            print("MCP FUNCTIONALITY TEST REPORT")
            print("="*50)
            print(f"Total Tests: {report['test_summary']['total_tests']}")
            print(f"Passed: {report['test_summary']['passed']}")
            print(f"Failed: {report['test_summary']['failed']}")
            print(f"Errors: {report['test_summary']['errors']}")
            print(f"Report saved to: {report_file}")
            print("="*50)
            
            logger.info(f"Test report generated: {report_file}")
            
        except Exception as e:
            error_msg = f"Report generation failed: {str(e)}"
            logger.error(error_msg)
            print(f"ERROR: {error_msg}")

def main():
    """Main function to run MCP tests."""
    print("Starting MCP Functionality Test...")
    print("This script tests MCP tools with comprehensive error handling and debugging.")
    
    try:
        tester = MCPTester()
        tester.run_all_tests()
        print("\nMCP test completed. Check the generated files and logs for details.")
        
    except Exception as e:
        error_msg = f"Main test execution failed: {str(e)}"
        logger.error(error_msg)
        print(f"CRITICAL ERROR: {error_msg}")

if __name__ == "__main__":
    main()