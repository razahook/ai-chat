#!/usr/bin/env python3
"""
Simple browser automation test without emoji characters
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the current directory to path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

async def test_browser_simple():
    """Simple browser test"""
    
    print("[TEST] Testing browser automation functionality...")
    
    try:
        # Try to import the autonomous browser agent
        print("[TEST] Importing autonomous browser agent...")
        from autonomous_browser_agent import autonomous_browser
        
        if autonomous_browser is None:
            print("[ERROR] Browser agent is None")
            return False
            
        print("[OK] Browser agent imported successfully")
        
        # Get browser status
        print("[TEST] Getting browser status...")
        status = autonomous_browser.get_status()
        print(f"[INFO] Browser status: {status}")
        
        # Test simple execution
        print("[TEST] Testing simple browser execution...")
        result = await autonomous_browser.execute_browser_task(
            task="go to google.com", 
            model="gpt-4o-mini",
            session_id="test_session_simple",
            max_steps=5,
            headless=True
        )
        
        print(f"[RESULT] Browser execution result: {result}")
        return result.get("success", False)
        
    except ImportError as e:
        print(f"[ERROR] Import error: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Browser test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_browser_simple())
    print(f"[FINAL] Test result: {result}")