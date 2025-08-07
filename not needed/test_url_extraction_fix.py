#!/usr/bin/env python3
"""
Quick test to verify URL extraction fix
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from browser_integration import BrowserCommandDetector

def test_url_extraction():
    """Test URL extraction with the problematic case"""
    test_cases = [
        ("visit www.example.com", "https://www.example.com"),
        ("go to https://google.com", "https://google.com"),
        ("navigate to github.com", "https://github.com"),
        ("open facebook.com", "https://facebook.com"),
        ("Hello, how are you?", None),
    ]
    
    print("🧪 Testing URL extraction fix...")
    
    for message, expected in test_cases:
        result = BrowserCommandDetector.extract_url(message)
        status = "✅" if result == expected else "❌"
        print(f"{status} '{message}' -> {result} (expected: {expected})")

if __name__ == "__main__":
    test_url_extraction() 