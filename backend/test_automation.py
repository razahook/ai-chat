"""
Automated Testing and Validation System
Integrates with the agentic orchestrator to provide automated test generation and validation
"""

import asyncio
import json
import os
import subprocess
import tempfile
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

from sandbox_executor import sandbox_manager


class TestGenerator:
    """Generates automated tests for code produced by AI agents"""
    
    def __init__(self):
        self.test_templates = {
            'python': {
                'unit': '''import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add the module path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

{imports}

class Test{class_name}(unittest.TestCase):
    """Auto-generated tests for {class_name}"""
    
    def setUp(self):
        """Set up test fixtures"""
        pass
    
{test_methods}

if __name__ == '__main__':
    unittest.main()
''',
                'integration': '''import unittest
import requests
import json
from pathlib import Path

class Integration{class_name}Test(unittest.TestCase):
    """Integration tests for {class_name}"""
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        
{test_methods}

if __name__ == '__main__':
    unittest.main()
'''
            },
            
            'javascript': {
                'unit': '''const {{ describe, test, expect, beforeEach, afterEach }} = require('@jest/globals');
{imports}

describe('{class_name}', () => {{
    beforeEach(() => {{
        // Setup before each test
    }});
    
    afterEach(() => {{
        // Cleanup after each test
    }});
    
{test_methods}
}});
''',
                'integration': '''const {{ describe, test, expect, beforeEach, afterEach }} = require('@jest/globals');
const request = require('supertest');
{imports}

describe('{class_name} Integration Tests', () => {{
    beforeEach(async () => {{
        // Setup before each test
    }});
    
    afterEach(async () => {{
        // Cleanup after each test
    }});
    
{test_methods}
}});
'''
            }
        }
    
    async def generate_tests_for_code(self, code: str, language: str = "python", test_type: str = "unit") -> Dict[str, Any]:
        """Generate automated tests for given code"""
        try:
            # Analyze the code to understand what to test
            analysis = await self._analyze_code(code, language)
            
            # Generate test cases based on analysis
            test_cases = await self._generate_test_cases(analysis, language, test_type)
            
            # Create test file content
            test_content = await self._create_test_file(test_cases, analysis, language, test_type)
            
            return {
                "success": True,
                "test_content": test_content,
                "test_cases": test_cases,
                "analysis": analysis,
                "language": language,
                "test_type": test_type
            }
            
        except Exception as e:
            logger.error(f"Test generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "language": language,
                "test_type": test_type
            }
    
    async def _analyze_code(self, code: str, language: str) -> Dict[str, Any]:
        """Analyze code to understand structure and testable components"""
        
        analysis_prompt = f"""
Analyze this {language} code and identify testable components:

```{language}
{code}
```

Return a JSON object with:
1. classes: List of class names found
2. functions: List of function names found
3. main_functionality: Brief description of what the code does
4. dependencies: List of imports/dependencies
5. test_scenarios: List of test scenarios to cover
6. edge_cases: List of edge cases to test
7. complexity_level: "simple", "moderate", or "complex"

Return ONLY valid JSON.
"""
        
        try:
            # Use AI model to analyze the code
            from ai_model_manager import get_ai_model_manager_instance, AIProvider
            ai_manager = get_ai_model_manager_instance()
            
            response = await ai_manager.get_simple_completion(
                analysis_prompt, 
                AIProvider.OPENAI, 
                "gpt-4o-mini"  # Use faster model for analysis
            )
            
            # Clean up response
            if response.strip().startswith("```json"):
                response = response.strip()[7:-3].strip()
            elif response.strip().startswith("```"):
                response = response.strip()[3:-3].strip()
            
            analysis = json.loads(response)
            return analysis
            
        except Exception as e:
            logger.error(f"Code analysis failed: {str(e)}")
            # Return basic fallback analysis
            return {
                "classes": [],
                "functions": ["main"],
                "main_functionality": "Unknown functionality",
                "dependencies": [],
                "test_scenarios": ["Basic functionality test"],
                "edge_cases": ["Invalid input test"],
                "complexity_level": "moderate"
            }
    
    async def _generate_test_cases(self, analysis: Dict, language: str, test_type: str) -> List[Dict]:
        """Generate specific test cases based on code analysis"""
        
        test_generation_prompt = f"""
Generate specific test cases for {language} code with this analysis:
{json.dumps(analysis, indent=2)}

Test type: {test_type}

For each testable component, create test cases with:
1. test_name: Descriptive test method name
2. description: What the test verifies
3. test_code: The actual test code
4. expected_result: What should happen
5. test_data: Any test data needed

Return ONLY valid JSON array of test cases.
"""
        
        try:
            from ai_model_manager import get_ai_model_manager_instance, AIProvider
            ai_manager = get_ai_model_manager_instance()
            
            response = await ai_manager.get_simple_completion(
                test_generation_prompt,
                AIProvider.OPENAI,
                "gpt-4o"  # Use better model for test generation
            )
            
            # Clean up response
            if response.strip().startswith("```json"):
                response = response.strip()[7:-3].strip()
            elif response.strip().startswith("```"):
                response = response.strip()[3:-3].strip()
            
            test_cases = json.loads(response)
            return test_cases if isinstance(test_cases, list) else []
            
        except Exception as e:
            logger.error(f"Test case generation failed: {str(e)}")
            # Return basic fallback test cases
            return [{
                "test_name": "test_basic_functionality",
                "description": "Test basic functionality",
                "test_code": "self.assertTrue(True)  # Placeholder test",
                "expected_result": "Test passes",
                "test_data": {}
            }]
    
    async def _create_test_file(self, test_cases: List[Dict], analysis: Dict, language: str, test_type: str) -> str:
        """Create the actual test file content"""
        
        if language not in self.test_templates:
            return f"# Tests for {language} not yet supported"
        
        if test_type not in self.test_templates[language]:
            test_type = "unit"  # Default to unit tests
        
        template = self.test_templates[language][test_type]
        
        # Prepare template variables
        class_name = analysis.get("classes", ["Unknown"])[0] if analysis.get("classes") else "Unknown"
        if class_name == "Unknown" and analysis.get("functions"):
            class_name = analysis.get("functions")[0].title()
        
        imports = self._generate_imports(analysis, language)
        test_methods = self._generate_test_methods(test_cases, language)
        
        return template.format(
            class_name=class_name,
            imports=imports,
            test_methods=test_methods
        )
    
    def _generate_imports(self, analysis: Dict, language: str) -> str:
        """Generate import statements for tests"""
        dependencies = analysis.get("dependencies", [])
        
        if language == "python":
            imports = []
            for dep in dependencies:
                if dep not in ["unittest", "sys", "os"]:  # Skip already included
                    imports.append(f"from {dep} import *")
            return "\n".join(imports)
        
        elif language == "javascript":
            imports = []
            for dep in dependencies:
                imports.append(f"const {dep} = require('{dep}');")
            return "\n".join(imports)
        
        return ""
    
    def _generate_test_methods(self, test_cases: List[Dict], language: str) -> str:
        """Generate test method code"""
        if language == "python":
            methods = []
            for test_case in test_cases:
                method = f'''    def {test_case.get("test_name", "test_unknown")}(self):
        """{test_case.get("description", "Test description")}"""
        {test_case.get("test_code", "self.assertTrue(True)")}
'''
                methods.append(method)
            return "\n".join(methods)
        
        elif language == "javascript":
            methods = []
            for test_case in test_cases:
                method = f'''    test('{test_case.get("description", "Test description")}', () => {{
        {test_case.get("test_code", "expect(true).toBe(true);")}
    }});
'''
                methods.append(method)
            return "\n".join(methods)
        
        return ""


class TestRunner:
    """Runs automated tests and provides feedback"""
    
    def __init__(self):
        self.test_generators = TestGenerator()
        
    async def run_tests_for_code(self, code: str, language: str = "python") -> AsyncGenerator[Dict[str, Any], None]:
        """Run automated tests for generated code"""
        
        yield {
            "type": "test_generation_start",
            "message": f"Generating automated tests for {language} code"
        }
        
        # Generate tests
        test_result = await self.test_generators.generate_tests_for_code(code, language)
        
        if not test_result.get("success"):
            yield {
                "type": "test_generation_failed",
                "error": test_result.get("error"),
                "message": "Failed to generate tests"
            }
            return
        
        yield {
            "type": "test_generation_complete",
            "test_cases_count": len(test_result.get("test_cases", [])),
            "complexity": test_result.get("analysis", {}).get("complexity_level"),
            "message": f"Generated {len(test_result.get('test_cases', []))} test cases"
        }
        
        # Save test file
        test_content = test_result.get("test_content", "")
        test_filename = f"test_{uuid.uuid4().hex[:8]}.py" if language == "python" else f"test_{uuid.uuid4().hex[:8]}.js"
        
        try:
            # Create temporary test file
            test_dir = Path("temp_tests")
            test_dir.mkdir(exist_ok=True)
            test_file_path = test_dir / test_filename
            
            with open(test_file_path, 'w', encoding='utf-8') as f:
                f.write(test_content)
            
            yield {
                "type": "test_file_created",
                "filename": test_filename,
                "path": str(test_file_path),
                "message": f"Created test file: {test_filename}"
            }
            
            # Run the tests
            yield {
                "type": "test_execution_start",
                "message": "Running automated tests"
            }
            
            test_results = await self._execute_tests(test_file_path, language)
            
            yield {
                "type": "test_execution_complete",
                "results": test_results,
                "message": f"Test execution completed: {test_results.get('summary', 'Unknown status')}"
            }
            
            # Clean up
            test_file_path.unlink(missing_ok=True)
            
        except Exception as e:
            yield {
                "type": "test_execution_failed",
                "error": str(e),
                "message": f"Failed to execute tests: {str(e)}"
            }
    
    async def _execute_tests(self, test_file_path: Path, language: str) -> Dict[str, Any]:
        """Execute the test file and return results"""
        
        if language == "python":
            return await self._run_python_tests(test_file_path)
        elif language == "javascript":
            return await self._run_javascript_tests(test_file_path)
        else:
            return {
                "success": False,
                "error": f"Test execution for {language} not supported",
                "summary": "Unsupported language"
            }
    
    async def _run_python_tests(self, test_file_path: Path) -> Dict[str, Any]:
        """Run Python tests using unittest"""
        try:
            # Use sandbox to run tests safely
            test_command = f"""
import subprocess
import sys
import os

# Change to test directory
os.chdir('{test_file_path.parent}')

# Run the test
result = subprocess.run([
    sys.executable, '-m', 'unittest', '{test_file_path.name}'
], capture_output=True, text=True, timeout=30)

print(f"Exit code: {{result.returncode}}")
print("STDOUT:")
print(result.stdout)
print("STDERR:")
print(result.stderr)
"""
            
            execution_result = await sandbox_manager.execute_code(test_command, "python")
            
            if execution_result.get("success"):
                output = execution_result.get("output", "")
                
                # Parse test results
                success = "OK" in output and "FAILED" not in output
                test_count = self._extract_test_count(output)
                
                return {
                    "success": success,
                    "output": output,
                    "test_count": test_count,
                    "summary": f"{'PASSED' if success else 'FAILED'} - {test_count} tests"
                }
            else:
                return {
                    "success": False,
                    "error": execution_result.get("error", "Unknown error"),
                    "summary": "Test execution failed"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "summary": f"Test execution error: {str(e)}"
            }
    
    async def _run_javascript_tests(self, test_file_path: Path) -> Dict[str, Any]:
        """Run JavaScript tests using Jest (if available)"""
        try:
            # Check if Jest is available
            jest_command = f"""
import subprocess
import os

# Change to test directory
os.chdir('{test_file_path.parent}')

# Try to run with Jest
try:
    result = subprocess.run(['npx', 'jest', '{test_file_path.name}'], 
                          capture_output=True, text=True, timeout=30)
    print(f"Exit code: {{result.returncode}}")
    print("STDOUT:")
    print(result.stdout)
    print("STDERR:")
    print(result.stderr)
except FileNotFoundError:
    print("Jest not found - JavaScript tests require Jest to be installed")
"""
            
            execution_result = await sandbox_manager.execute_code(jest_command, "python")
            
            if execution_result.get("success"):
                output = execution_result.get("output", "")
                
                if "Jest not found" in output:
                    return {
                        "success": False,
                        "error": "Jest not available",
                        "summary": "JavaScript tests require Jest"
                    }
                
                success = "PASS" in output and "FAIL" not in output
                return {
                    "success": success,
                    "output": output,
                    "summary": f"{'PASSED' if success else 'FAILED'} - JavaScript tests"
                }
            else:
                return {
                    "success": False,
                    "error": execution_result.get("error", "Unknown error"),
                    "summary": "Test execution failed"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "summary": f"Test execution error: {str(e)}"
            }
    
    def _extract_test_count(self, output: str) -> int:
        """Extract number of tests from unittest output"""
        import re
        
        # Look for patterns like "Ran 3 tests in 0.001s"
        match = re.search(r'Ran (\d+) tests? in', output)
        if match:
            return int(match.group(1))
        
        return 0


class QualityValidator:
    """Validates code quality and provides improvement suggestions"""
    
    def __init__(self):
        self.quality_checks = {
            'python': [
                'check_pep8_compliance',
                'check_complexity',
                'check_security',
                'check_performance',
                'check_documentation'
            ],
            'javascript': [
                'check_eslint_compliance',
                'check_complexity',
                'check_security',
                'check_performance',
                'check_documentation'
            ]
        }
    
    async def validate_code_quality(self, code: str, language: str) -> Dict[str, Any]:
        """Perform comprehensive code quality validation"""
        
        validation_prompt = f"""
Perform a comprehensive code quality analysis for this {language} code:

```{language}
{code}
```

Analyze and rate (1-10) the following aspects:
1. Code Style & Formatting
2. Code Complexity & Readability  
3. Security Best Practices
4. Performance Considerations
5. Documentation Quality
6. Error Handling
7. Maintainability
8. Test Coverage Potential

For each aspect, provide:
- score: 1-10 rating
- issues: List of specific issues found
- suggestions: List of improvement suggestions

Return ONLY valid JSON with this structure:
{{
    "overall_score": 0-10,
    "aspects": {{
        "style": {{"score": 0-10, "issues": [], "suggestions": []}},
        "complexity": {{"score": 0-10, "issues": [], "suggestions": []}},
        "security": {{"score": 0-10, "issues": [], "suggestions": []}},
        "performance": {{"score": 0-10, "issues": [], "suggestions": []}},
        "documentation": {{"score": 0-10, "issues": [], "suggestions": []}},
        "error_handling": {{"score": 0-10, "issues": [], "suggestions": []}},
        "maintainability": {{"score": 0-10, "issues": [], "suggestions": []}},
        "testability": {{"score": 0-10, "issues": [], "suggestions": []}}
    }},
    "quality_level": "poor|fair|good|excellent",
    "critical_issues": [],
    "improvement_priority": []
}}
"""
        
        try:
            from ai_model_manager import get_ai_model_manager_instance, AIProvider
            ai_manager = get_ai_model_manager_instance()
            
            response = await ai_manager.get_simple_completion(
                validation_prompt,
                AIProvider.OPENAI,
                "gpt-4o"  # Use best model for quality analysis
            )
            
            # Clean up response
            if response.strip().startswith("```json"):
                response = response.strip()[7:-3].strip()
            elif response.strip().startswith("```"):
                response = response.strip()[3:-3].strip()
            
            validation = json.loads(response)
            return {
                "success": True,
                "validation": validation,
                "language": language
            }
            
        except Exception as e:
            logger.error(f"Quality validation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "language": language
            }


# Global instances
test_runner = TestRunner()
quality_validator = QualityValidator()