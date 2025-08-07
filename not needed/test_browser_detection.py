#!/usr/bin/env python3
"""Test browser command detection"""
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from browser_integration import is_browser_command, BrowserCommandDetector

def test_browser_detection():
    """Test if browser commands are properly detected"""
    
    test_commands = [
        "go to google.com",
        "navigate to google.com", 
        "go to google.com and scrape the page title",
        "go to google.com, scrape the main search suggestions, and save them to a file called google_suggestions.txt",
        "hello world",
        "what is the weather like?"
    ]
    
    detector = BrowserCommandDetector()
    
    print("Testing Browser Command Detection:")
    print("=" * 50)
    
    for cmd in test_commands:
        is_browser = is_browser_command(cmd)
        command_type = detector.get_command_type(cmd) if is_browser else "not_browser"
        
        print(f"Command: '{cmd}'")
        print(f"  Is Browser Command: {is_browser}")
        print(f"  Command Type: {command_type}")
        print()

if __name__ == "__main__":
    test_browser_detection()