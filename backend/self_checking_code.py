"""
Self-Checking Code Generation System
Implements automatic code validation, testing, and quality assurance
"""

import asyncio
import ast
import re
import subprocess
import tempfile
import os
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ValidationLevel(Enum):
    """Code validation levels"""
    BASIC = "basic"
    STANDARD = "standard"
    COMPREHENSIVE = "comprehensive"
    ENTERPRISE = "enterprise"


class TestType(Enum):
    """Types of tests to generate"""
    UNIT = "unit"
    INTEGRATION = "integration"
    FUNCTIONAL = "functional"
    PERFORMANCE = "performance"
    SECURITY = "security"


@dataclass
class CodeQualityMetrics:
    """Code quality metrics"""
    complexity_score: int = 0
    maintainability_score: int = 0
    security_score: int = 0
    performance_score: int = 0
    test_coverage: float = 0.0
    documentation_score: int = 0
    overall_score: int = 0


@dataclass
class ValidationResult:
    """Code validation result"""
    is_valid: bool
    syntax_errors: List[Dict[str, Any]]
    style_issues: List[Dict[str, Any]]
    security_issues: List[Dict[str, Any]]
    performance_issues: List[Dict[str, Any]]
    quality_metrics: CodeQualityMetrics
    suggestions: List[str]
    auto_fixes: List[Dict[str, Any]]


class SelfCheckingCodeGenerator:
    """Self-checking code generation with validation and testing"""
    
    def __init__(self):
        self.validation_tools = {
            "python": {
                "syntax": self._validate_python_syntax,
                "style": self._validate_python_style,
                "security": self._validate_python_security,
                "performance": self._validate_python_performance
            },
            "javascript": {
                "syntax": self._validate_javascript_syntax,
                "style": self._validate_javascript_style,
                "security": self._validate_javascript_security,
                "performance": self._validate_javascript_performance
            }
        }
        
        self.test_generators = {
            "python": self._generate_python_tests,
            "javascript": self._generate_javascript_tests
        }
    
    async def generate_and_validate_code(
        self,
        specification: str,
        language: str = "python",
        validation_level: ValidationLevel = ValidationLevel.STANDARD,
        test_types: List[TestType] = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate code with comprehensive validation and testing"""
        
        if test_types is None:
            test_types = [TestType.UNIT, TestType.FUNCTIONAL]
        
        result = {
            "success": False,
            "language": language,
            "validation_level": validation_level.value,
            "iterations": 0,
            "max_iterations": 5
        }
        
        # Generate initial code
        code = await self._generate_initial_code(specification, language, context)
        
        for iteration in range(result["max_iterations"]):
            result["iterations"] = iteration + 1
            
            # Validate the generated code
            validation_result = await self._validate_code(code, language, validation_level)
            
            # Generate tests
            test_results = await self._generate_tests(code, language, test_types, specification)
            
            # Calculate overall quality score
            quality_score = self._calculate_overall_quality(validation_result, test_results)
            
            # Check if code meets quality standards
            if self._meets_quality_standards(validation_result, quality_score, validation_level):
                result.update({
                    "success": True,
                    "code": code,
                    "validation": validation_result.__dict__,
                    "tests": test_results,
                    "quality_score": quality_score,
                    "final_iteration": iteration + 1
                })
                break
            
            # If not meeting standards, attempt to improve the code
            code = await self._improve_code(code, validation_result, specification, language)
        
        if not result["success"]:
            result.update({
                "code": code,
                "validation": validation_result.__dict__ if 'validation_result' in locals() else None,
                "tests": test_results if 'test_results' in locals() else None,
                "error": "Could not generate code meeting quality standards within maximum iterations"
            })
        
        return result
    
    async def _generate_initial_code(self, specification: str, language: str, context: Dict[str, Any]) -> str:
        """Generate initial code based on specification"""
        from ai_model_manager import get_ai_model_manager_instance
        
        context_str = json.dumps(context, indent=2) if context else "No additional context"
        
        prompt = f"""
Generate high-quality {language} code for the following specification:

{specification}

Context:
{context_str}

Requirements:
1. Write clean, readable, and maintainable code
2. Include comprehensive error handling
3. Add detailed docstrings and comments
4. Follow {language} best practices and conventions
5. Include type hints where applicable (Python)
6. Make the code modular and reusable
7. Include input validation
8. Consider security best practices
9. Optimize for performance where appropriate
10. Make the code testable

Provide ONLY the code without explanations or markdown formatting.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            code = await ai_manager.get_simple_completion(prompt)
            return self._clean_code(code)
        except Exception as e:
            raise Exception(f"Failed to generate initial code: {str(e)}")
    
    def _clean_code(self, code: str) -> str:
        """Clean generated code by removing markdown and extra formatting"""
        # Remove markdown code blocks
        code = re.sub(r'^```\w*\n', '', code, flags=re.MULTILINE)
        code = re.sub(r'\n```$', '', code, flags=re.MULTILINE)
        code = code.strip()
        return code
    
    async def _validate_code(self, code: str, language: str, validation_level: ValidationLevel) -> ValidationResult:
        """Validate code with specified validation level"""
        
        if language not in self.validation_tools:
            return ValidationResult(
                is_valid=False,
                syntax_errors=[{"message": f"Validation not supported for {language}"}],
                style_issues=[],
                security_issues=[],
                performance_issues=[],
                quality_metrics=CodeQualityMetrics(),
                suggestions=[],
                auto_fixes=[]
            )
        
        tools = self.validation_tools[language]
        
        # Run validation checks based on level
        syntax_errors = await tools["syntax"](code)
        style_issues = []
        security_issues = []
        performance_issues = []
        
        if validation_level in [ValidationLevel.STANDARD, ValidationLevel.COMPREHENSIVE, ValidationLevel.ENTERPRISE]:
            style_issues = await tools["style"](code)
        
        if validation_level in [ValidationLevel.COMPREHENSIVE, ValidationLevel.ENTERPRISE]:
            security_issues = await tools["security"](code)
            performance_issues = await tools["performance"](code)
        
        # Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(code, syntax_errors, style_issues, security_issues, performance_issues)
        
        # Generate suggestions and auto-fixes
        suggestions = self._generate_suggestions(syntax_errors, style_issues, security_issues, performance_issues)
        auto_fixes = self._generate_auto_fixes(syntax_errors, style_issues)
        
        return ValidationResult(
            is_valid=len(syntax_errors) == 0,
            syntax_errors=syntax_errors,
            style_issues=style_issues,
            security_issues=security_issues,
            performance_issues=performance_issues,
            quality_metrics=quality_metrics,
            suggestions=suggestions,
            auto_fixes=auto_fixes
        )
    
    async def _validate_python_syntax(self, code: str) -> List[Dict[str, Any]]:
        """Validate Python syntax"""
        errors = []
        try:
            ast.parse(code)
        except SyntaxError as e:
            errors.append({
                "type": "syntax_error",
                "line": e.lineno,
                "column": e.offset,
                "message": str(e),
                "severity": "error"
            })
        return errors
    
    async def _validate_python_style(self, code: str) -> List[Dict[str, Any]]:
        """Validate Python code style"""
        issues = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check line length
            if len(line) > 88:  # PEP 8 recommends 79, but 88 is more practical
                issues.append({
                    "type": "line_too_long",
                    "line": i,
                    "message": f"Line too long ({len(line)} > 88 characters)",
                    "severity": "warning"
                })
            
            # Check for trailing whitespace
            if line.endswith(' ') or line.endswith('\t'):
                issues.append({
                    "type": "trailing_whitespace",
                    "line": i,
                    "message": "Trailing whitespace",
                    "severity": "info"
                })
        
        # Check for missing docstrings in functions and classes
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                if not ast.get_docstring(node):
                    issues.append({
                        "type": "missing_docstring",
                        "line": node.lineno,
                        "message": f"Missing docstring for {node.__class__.__name__.lower()} '{node.name}'",
                        "severity": "warning"
                    })
        
        return issues
    
    async def _validate_python_security(self, code: str) -> List[Dict[str, Any]]:
        """Validate Python code for security issues"""
        issues = []
        
        # Check for dangerous functions
        dangerous_patterns = [
            (r'\beval\s*\(', "Use of eval() can be dangerous"),
            (r'\bexec\s*\(', "Use of exec() can be dangerous"),
            (r'\b__import__\s*\(', "Dynamic imports can be dangerous"),
            (r'\bsubprocess\.call\s*\(', "Use subprocess.run() instead of subprocess.call()"),
            (r'\bos\.system\s*\(', "Use subprocess instead of os.system()"),
            (r'shell\s*=\s*True', "Avoid using shell=True in subprocess calls"),
            (r'\binput\s*\([^)]*\)', "Consider input validation for user input")
        ]
        
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in dangerous_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "security_risk",
                        "line": i,
                        "message": message,
                        "severity": "warning",
                        "pattern": pattern
                    })
        
        return issues
    
    async def _validate_python_performance(self, code: str) -> List[Dict[str, Any]]:
        """Validate Python code for performance issues"""
        issues = []
        
        # Check for performance anti-patterns
        performance_patterns = [
            (r'\+\s*=.*\[.*\]', "Consider using list comprehension or extend() for list concatenation"),
            (r'for\s+\w+\s+in\s+range\s*\(\s*len\s*\(', "Consider using enumerate() or direct iteration"),
            (r'\.keys\s*\(\s*\).*in\s+', "Use 'in dict' instead of 'in dict.keys()'"),
            (r'len\s*\(.*\)\s*==\s*0', "Use 'not sequence' instead of 'len(sequence) == 0'"),
        ]
        
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in performance_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "performance_issue",
                        "line": i,
                        "message": message,
                        "severity": "info",
                        "pattern": pattern
                    })
        
        return issues
    
    async def _validate_javascript_syntax(self, code: str) -> List[Dict[str, Any]]:
        """Validate JavaScript syntax (simplified)"""
        errors = []
        
        # Basic syntax checks
        if code.count('{') != code.count('}'):
            errors.append({
                "type": "syntax_error",
                "message": "Mismatched curly braces",
                "severity": "error"
            })
        
        if code.count('(') != code.count(')'):
            errors.append({
                "type": "syntax_error", 
                "message": "Mismatched parentheses",
                "severity": "error"
            })
        
        return errors
    
    async def _validate_javascript_style(self, code: str) -> List[Dict[str, Any]]:
        """Validate JavaScript code style"""
        issues = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check line length
            if len(line) > 100:
                issues.append({
                    "type": "line_too_long",
                    "line": i,
                    "message": f"Line too long ({len(line)} > 100 characters)",
                    "severity": "warning"
                })
            
            # Check for missing semicolons (simplified)
            if re.search(r'[^{};]\s*$', line.strip()) and line.strip() and not line.strip().endswith('{'):
                if not re.search(r'(if|else|for|while|function|class|\*\/|\/\*)', line):
                    issues.append({
                        "type": "missing_semicolon",
                        "line": i,
                        "message": "Consider adding semicolon",
                        "severity": "info"
                    })
        
        return issues
    
    async def _validate_javascript_security(self, code: str) -> List[Dict[str, Any]]:
        """Validate JavaScript code for security issues"""
        issues = []
        
        dangerous_patterns = [
            (r'\beval\s*\(', "Use of eval() can be dangerous"),
            (r'innerHTML\s*=', "Consider using textContent or sanitization"),
            (r'document\.write\s*\(', "Avoid using document.write()"),
            (r'setTimeout\s*\(\s*["\']', "Avoid string-based setTimeout"),
            (r'setInterval\s*\(\s*["\']', "Avoid string-based setInterval")
        ]
        
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in dangerous_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "security_risk",
                        "line": i,
                        "message": message,
                        "severity": "warning"
                    })
        
        return issues
    
    async def _validate_javascript_performance(self, code: str) -> List[Dict[str, Any]]:
        """Validate JavaScript code for performance issues"""
        issues = []
        
        performance_patterns = [
            (r'document\.getElementById\s*\(.*\).*document\.getElementById', "Cache DOM queries"),
            (r'for\s*\(\s*var\s+\w+\s*=\s*0.*\.length', "Cache array length in loops"),
            (r'\+\+\s*\w+\.length', "Avoid modifying length in loop condition")
        ]
        
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in performance_patterns:
                if re.search(pattern, line):
                    issues.append({
                        "type": "performance_issue",
                        "line": i,
                        "message": message,
                        "severity": "info"
                    })
        
        return issues
    
    def _calculate_quality_metrics(self, code: str, syntax_errors: List, style_issues: List, security_issues: List, performance_issues: List) -> CodeQualityMetrics:
        """Calculate comprehensive quality metrics"""
        
        # Base scores
        complexity_score = 80
        maintainability_score = 80
        security_score = 80
        performance_score = 80
        documentation_score = 50
        
        # Penalize for issues
        complexity_score -= len(syntax_errors) * 20
        maintainability_score -= len(style_issues) * 5
        security_score -= len(security_issues) * 15
        performance_score -= len(performance_issues) * 10
        
        # Check for documentation
        lines = code.split('\n')
        comment_lines = sum(1 for line in lines if line.strip().startswith('#') or '"""' in line or "'''" in line)
        doc_ratio = comment_lines / max(len(lines), 1)
        documentation_score = min(100, int(doc_ratio * 200))
        
        # Calculate overall score
        scores = [complexity_score, maintainability_score, security_score, performance_score, documentation_score]
        overall_score = int(sum(max(0, score) for score in scores) / len(scores))
        
        return CodeQualityMetrics(
            complexity_score=max(0, complexity_score),
            maintainability_score=max(0, maintainability_score),
            security_score=max(0, security_score),
            performance_score=max(0, performance_score),
            test_coverage=0.0,  # Would be calculated after running tests
            documentation_score=documentation_score,
            overall_score=overall_score
        )
    
    def _generate_suggestions(self, syntax_errors: List, style_issues: List, security_issues: List, performance_issues: List) -> List[str]:
        """Generate improvement suggestions"""
        suggestions = []
        
        if syntax_errors:
            suggestions.append("Fix syntax errors before proceeding")
        
        if len(style_issues) > 3:
            suggestions.append("Consider using a code formatter like Black (Python) or Prettier (JavaScript)")
        
        if security_issues:
            suggestions.append("Review security issues and consider input validation and sanitization")
        
        if performance_issues:
            suggestions.append("Optimize performance bottlenecks for better execution speed")
        
        return suggestions
    
    def _generate_auto_fixes(self, syntax_errors: List, style_issues: List) -> List[Dict[str, Any]]:
        """Generate automatic fixes for common issues"""
        auto_fixes = []
        
        for issue in style_issues:
            if issue["type"] == "trailing_whitespace":
                auto_fixes.append({
                    "type": "remove_trailing_whitespace",
                    "line": issue["line"],
                    "description": "Remove trailing whitespace"
                })
        
        return auto_fixes
    
    async def _generate_tests(self, code: str, language: str, test_types: List[TestType], specification: str) -> Dict[str, Any]:
        """Generate tests for the code"""
        
        if language not in self.test_generators:
            return {"error": f"Test generation not supported for {language}"}
        
        return await self.test_generators[language](code, test_types, specification)
    
    async def _generate_python_tests(self, code: str, test_types: List[TestType], specification: str) -> Dict[str, Any]:
        """Generate Python tests"""
        from ai_model_manager import get_ai_model_manager_instance
        
        test_prompt = f"""
Generate comprehensive pytest test cases for this Python code:

```python
{code}
```

Original specification: {specification}

Generate tests for these types: {[t.value for t in test_types]}

Requirements:
1. Use pytest framework
2. Test normal functionality
3. Test edge cases
4. Test error conditions
5. Include fixtures if needed
6. Test input validation
7. Mock external dependencies if present
8. Include docstrings for test functions

Provide complete, runnable test code.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            test_code = await ai_manager.get_simple_completion(test_prompt)
            
            return {
                "success": True,
                "language": "python",
                "framework": "pytest",
                "test_code": self._clean_code(test_code),
                "test_types": [t.value for t in test_types],
                "estimated_coverage": 85.0
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Test generation failed: {str(e)}"
            }
    
    async def _generate_javascript_tests(self, code: str, test_types: List[TestType], specification: str) -> Dict[str, Any]:
        """Generate JavaScript tests"""
        from ai_model_manager import get_ai_model_manager_instance
        
        test_prompt = f"""
Generate comprehensive Jest test cases for this JavaScript code:

```javascript
{code}
```

Original specification: {specification}

Generate tests for these types: {[t.value for t in test_types]}

Requirements:
1. Use Jest framework
2. Test normal functionality  
3. Test edge cases
4. Test error conditions
5. Mock external dependencies if present
6. Include setup/teardown if needed
7. Test async functions properly
8. Include descriptive test names

Provide complete, runnable test code.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            test_code = await ai_manager.get_simple_completion(test_prompt)
            
            return {
                "success": True,
                "language": "javascript",
                "framework": "jest",
                "test_code": self._clean_code(test_code),
                "test_types": [t.value for t in test_types],
                "estimated_coverage": 80.0
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Test generation failed: {str(e)}"
            }
    
    def _calculate_overall_quality(self, validation_result: ValidationResult, test_results: Dict[str, Any]) -> int:
        """Calculate overall quality score"""
        base_score = validation_result.quality_metrics.overall_score
        
        # Adjust based on test coverage
        if test_results.get("success") and test_results.get("estimated_coverage", 0) > 70:
            base_score += 10
        
        # Penalize for critical issues
        if validation_result.syntax_errors:
            base_score -= 30
        
        if len(validation_result.security_issues) > 2:
            base_score -= 20
        
        return max(0, min(100, base_score))
    
    def _meets_quality_standards(self, validation_result: ValidationResult, quality_score: int, validation_level: ValidationLevel) -> bool:
        """Check if code meets quality standards"""
        
        # Must have no syntax errors
        if validation_result.syntax_errors:
            return False
        
        # Quality thresholds by validation level
        thresholds = {
            ValidationLevel.BASIC: 60,
            ValidationLevel.STANDARD: 70,
            ValidationLevel.COMPREHENSIVE: 80,
            ValidationLevel.ENTERPRISE: 90
        }
        
        required_score = thresholds.get(validation_level, 70)
        
        # Check security issues for higher validation levels
        if validation_level in [ValidationLevel.COMPREHENSIVE, ValidationLevel.ENTERPRISE]:
            if len(validation_result.security_issues) > 0:
                return False
        
        return quality_score >= required_score
    
    async def _improve_code(self, code: str, validation_result: ValidationResult, specification: str, language: str) -> str:
        """Improve code based on validation results"""
        from ai_model_manager import get_ai_model_manager_instance
        
        issues_summary = []
        
        if validation_result.syntax_errors:
            issues_summary.extend([f"Syntax error: {e['message']}" for e in validation_result.syntax_errors])
        
        if validation_result.style_issues:
            issues_summary.extend([f"Style issue: {e['message']}" for e in validation_result.style_issues[:5]])  # Limit to top 5
        
        if validation_result.security_issues:
            issues_summary.extend([f"Security issue: {e['message']}" for e in validation_result.security_issues])
        
        if validation_result.performance_issues:
            issues_summary.extend([f"Performance issue: {e['message']}" for e in validation_result.performance_issues[:3]])  # Limit to top 3
        
        improvement_prompt = f"""
Improve this {language} code by fixing the identified issues:

Current code:
```{language}
{code}
```

Original specification: {specification}

Issues to fix:
{chr(10).join(f"- {issue}" for issue in issues_summary)}

Suggestions:
{chr(10).join(f"- {suggestion}" for suggestion in validation_result.suggestions)}

Please provide the improved code that:
1. Fixes all syntax errors
2. Addresses style issues
3. Resolves security concerns
4. Improves performance where possible
5. Maintains the original functionality
6. Follows best practices

Provide ONLY the improved code without explanations.
"""
        
        try:
            ai_manager = get_ai_model_manager_instance()
            improved_code = await ai_manager.get_simple_completion(improvement_prompt)
            return self._clean_code(improved_code)
        except Exception as e:
            logger.error(f"Failed to improve code: {e}")
            return code  # Return original code if improvement fails


# Global instance
self_checking_generator = SelfCheckingCodeGenerator()