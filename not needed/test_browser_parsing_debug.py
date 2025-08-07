#!/usr/bin/env python3
"""
Browser Task Parsing Debug Test
Investigates why browser tasks are failing to parse results
"""

import os
import sys
import asyncio
import subprocess
import tempfile
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def setup_api_key():
    """Set up the OpenAI API key"""
    api_key = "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"
    os.environ["OPENAI_API_KEY"] = api_key
    return True

async def test_browser_task_debug():
    """Test browser task with detailed debugging"""
    print("🔍 Testing browser task with detailed debugging...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Set API key in the agent
        autonomous_browser.env_vars["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
        
        # Create a simple test script to debug the issue
        debug_script = '''
import asyncio
import os
import sys
import json
import traceback
from datetime import datetime

async def main():
    try:
        from browser_use import Agent
        from browser_use.browser import BrowserConfig
        from browser_use.llm import ChatOpenAI
        
        print("[DEBUG] All imports successful")
        
        # Check API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("[ERROR] OPENAI_API_KEY not found")
            return {"success": False, "error": "No API key"}
        
        print(f"[DEBUG] API key found: {api_key[:20]}...")
        
        # Create minimal browser config
        browser_config = BrowserConfig(
            headless=True,
            disable_security=True
        )
        
        print("[DEBUG] Browser config created")
        
        # Create browser-use LLM client
        llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key)
        print("[DEBUG] Browser-use LLM client created")
        
        # Create agent with minimal configuration
        agent = Agent(
            task="go to https://httpbin.org/get",
            llm=llm,
            browser_config=browser_config,
            max_failures=1,
            max_steps=2
        )
        
        print("[DEBUG] Agent created")
        
        # Run the task
        print("[DEBUG] Starting task execution...")
        history = await agent.run(max_steps=2)
        
        print(f"[DEBUG] Task completed, history type: {type(history)}")
        
        if history and hasattr(history, 'history'):
            steps = len(history.history)
            print(f"[DEBUG] Steps executed: {steps}")
            
            # Extract results
            results = []
            actions_taken = []
            
            for i, step in enumerate(history.history):
                print(f"[DEBUG] Step {i}: {type(step)}")
                if step.result:
                    print(f"[DEBUG] Step {i} has results: {len(step.result)}")
                    for result in step.result:
                        if hasattr(result, 'extracted_content') and result.extracted_content:
                            results.append(result.extracted_content)
                        if hasattr(result, 'action'):
                            actions_taken.append(str(result.action))
            
            result = {
                "success": True,
                "steps_executed": steps,
                "results": results,
                "actions_taken": actions_taken,
                "status": "completed"
            }
        else:
            result = {
                "success": False,
                "error": "No history returned",
                "status": "no_history"
            }
        
    except Exception as e:
        print(f"[ERROR] Exception: {str(e)}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        result = {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc(),
            "status": "exception"
        }

    # Print the result as JSON
    print("[DEBUG] Final result:")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
'''
        
        # Write the debug script to a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(debug_script)
            script_path = f.name
        
        try:
            # Set up environment
            env = os.environ.copy()
            env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
            
            # Run the debug script
            print("Running debug script...")
            result = subprocess.run([
                str(autonomous_browser.python_exe), 
                script_path
            ], capture_output=True, text=True, timeout=120, env=env)
            
            print("STDOUT:")
            print(result.stdout)
            
            if result.stderr:
                print("STDERR:")
                print(result.stderr)
            
            print(f"Exit code: {result.returncode}")
            
            # Try to parse the JSON result
            try:
                # Find the JSON result in the output
                lines = result.stdout.strip().split('\n')
                json_result = None
                
                for line in reversed(lines):
                    if line.strip().startswith('{') and line.strip().endswith('}'):
                        try:
                            json_result = json.loads(line)
                            break
                        except json.JSONDecodeError:
                            continue
                
                if json_result:
                    print("\n✅ Successfully parsed JSON result:")
                    print(json.dumps(json_result, indent=2))
                    return json_result.get("success", False)
                else:
                    print("\n❌ Could not find JSON result in output")
                    return False
                    
            except Exception as parse_error:
                print(f"\n❌ JSON parsing failed: {parse_error}")
                return False
                
        finally:
            # Clean up
            try:
                os.unlink(script_path)
            except:
                pass
        
    except Exception as e:
        print(f"❌ Debug test failed: {str(e)}")
        return False

async def main():
    """Main debug runner"""
    print("🔧 BROWSER TASK PARSING DEBUG")
    print("=" * 50)
    
    # Setup API key
    if not setup_api_key():
        print("❌ Failed to setup API key")
        return 1
    
    # Run debug test
    success = await test_browser_task_debug()
    
    if success:
        print("\n🎉 Browser task debug successful!")
        return 0
    else:
        print("\n⚠️ Browser task debug failed. Check the output above.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code) 