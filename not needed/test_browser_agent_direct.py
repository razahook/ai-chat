#!/usr/bin/env python3
"""
Direct test of browser agent to isolate Unicode issue
"""

import sys
import os
import asyncio
from pathlib import Path

# Add the current directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Set up environment for Unicode handling
if sys.platform == "win32":
    import codecs
    import io
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    os.environ['PYTHONUTF8'] = '1'
    
    try:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, 
            encoding='utf-8', 
            errors='replace',
            newline='',
            line_buffering=True
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, 
            encoding='utf-8', 
            errors='replace',
            newline='',
            line_buffering=True
        )
    except (AttributeError, OSError):
        try:
            sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
            sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())
        except Exception:
            pass

async def test_browser_agent_direct():
    """Test browser agent directly"""
    
    try:
        from autonomous_browser_agent import AutonomousBrowserAgent
        
        print("Creating browser agent...")
        agent = AutonomousBrowserAgent()
        
        print("Setting up environment...")
        agent.setup_environment()
        
        print("Testing browser task execution...")
        
        # Simple test task
        task = "go to google.com"
        
        print(f"Executing task: {task}")
        result = await agent.execute_browser_task(
            task=task,
            model="openrouter/horizon-beta",
            headless=True,
            max_steps=5,
            session_id="test_direct"
        )
        
        print("Task completed!")
        print(f"Success: {result.get('success', False)}")
        print(f"Status: {result.get('status', 'unknown')}")
        
        if result.get('success'):
            print(f"Results: {result.get('results', [])}")
            print(f"Actions: {result.get('actions_taken', [])}")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
            
        return result.get('success', False)
        
    except Exception as e:
        print(f"Direct test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    print("Starting direct browser agent test...")
    success = asyncio.run(test_browser_agent_direct())
    print(f"Direct test result: {'SUCCESS' if success else 'FAILED'}")