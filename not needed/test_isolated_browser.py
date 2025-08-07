#!/usr/bin/env python3
"""
Completely isolated browser test with aggressive Unicode prevention
"""

import os
import sys
import subprocess
import tempfile
import json

# Set environment to prevent Unicode issues
os.environ['PYTHONIOENCODING'] = 'ascii'
os.environ['PYTHONUTF8'] = '0'  # Disable UTF-8 mode
os.environ['LC_ALL'] = 'C'      # Use C locale
os.environ['LANG'] = 'C'

def create_minimal_browser_script():
    """Create a minimal browser script that avoids Unicode completely"""
    
    script_content = '''
import os
import sys
import json
import asyncio

# Force ASCII encoding
sys.stdout.reconfigure(encoding='ascii', errors='replace')
sys.stderr.reconfigure(encoding='ascii', errors='replace')

# Disable rich and other fancy output libraries
os.environ['TERM'] = 'dumb'
os.environ['NO_COLOR'] = '1'

def sanitize_text(text):
    """Convert any text to safe ASCII"""
    if isinstance(text, str):
        return text.encode('ascii', 'replace').decode('ascii')
    return str(text).encode('ascii', 'replace').decode('ascii')

async def minimal_browser_test():
    try:
        # Try to import browser-use with minimal setup
        from browser_use import Agent
        from browser_use.browser import BrowserConfig
        
        # Check OpenAI key
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            return {
                "success": False,
                "error": "No API key found",
                "status": "no_api_key"
            }
        
        # Create minimal LLM - try OpenAI first
        try:
            if os.getenv("OPENROUTER_API_KEY"):
                from openrouter_llm import create_openrouter_llm
                llm = create_openrouter_llm(
                    model_name="openrouter/horizon-beta",
                    api_key=os.getenv("OPENROUTER_API_KEY")
                )
            else:
                from browser_use.llm import ChatOpenAI
                llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key)
        except Exception as e:
            return {
                "success": False,
                "error": sanitize_text(f"LLM setup failed: {str(e)}"),
                "status": "llm_failed"
            }
        
        # Create browser config
        browser_config = BrowserConfig(
            headless=True,
            window_size={"width": 1280, "height": 720}
        )
        
        # Create agent with minimal task
        agent = Agent(
            task="go to google.com",
            llm=llm,
            browser_config=browser_config,
            max_failures=1,
            delay_between_actions=2,
            use_vision=False  # Disable vision to reduce complexity
        )
        
        # Run with minimal steps
        result = await agent.run(max_steps=3)
        
        return {
            "success": True,
            "status": "completed",
            "steps_executed": len(result.history) if result and hasattr(result, 'history') else 0,
            "task": "go to google.com"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": sanitize_text(str(e))[:200],  # Limit error length
            "status": "execution_failed"
        }

if __name__ == "__main__":
    try:
        result = asyncio.run(minimal_browser_test())
        # Sanitize all output
        sanitized = {}
        for k, v in result.items():
            sanitized[k] = sanitize_text(str(v))
        
        print(json.dumps(sanitized))
    except Exception as e:
        print(json.dumps({
            "success": False,
            "error": sanitize_text(str(e))[:200],
            "status": "script_failed"
        }))
'''
    
    return script_content

def test_isolated_browser():
    """Test browser automation in completely isolated environment"""
    
    print("Creating isolated browser test...")
    
    # Create script
    script_content = create_minimal_browser_script()
    
    # Write to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='ascii', errors='replace') as f:
        f.write(script_content)
        script_path = f.name
    
    try:
        # Set up completely clean environment
        clean_env = {
            'PATH': os.environ.get('PATH', ''),
            'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
            'OPENAI_API_KEY': os.environ.get('OPENAI_API_KEY', ''),
            'OPENROUTER_API_KEY': os.environ.get('OPENROUTER_API_KEY', ''),
            'GOOGLE_API_KEY': os.environ.get('GOOGLE_API_KEY', ''),
            'PYTHONIOENCODING': 'ascii',
            'PYTHONUTF8': '0',
            'LC_ALL': 'C',
            'LANG': 'C',
            'TERM': 'dumb',
            'NO_COLOR': '1'
        }
        
        # Clean out None values
        clean_env = {k: v for k, v in clean_env.items() if v}
        
        print("Running isolated browser test...")
        
        # Execute with completely controlled environment
        result = subprocess.run([
            sys.executable,
            script_path
        ],
        capture_output=True,
        text=True,
        encoding='ascii',
        errors='replace',
        timeout=120,
        env=clean_env
        )
        
        print(f"Return code: {result.returncode}")
        print(f"stdout length: {len(result.stdout)}")
        print(f"stderr length: {len(result.stderr)}")
        
        if result.returncode == 0:
            try:
                output_data = json.loads(result.stdout)
                print(f"Success: {output_data.get('success', False)}")
                print(f"Status: {output_data.get('status', 'unknown')}")
                if not output_data.get('success'):
                    print(f"Error: {output_data.get('error', 'Unknown')}")
                return output_data.get('success', False)
            except json.JSONDecodeError as e:
                print(f"Failed to parse JSON output: {e}")
                print(f"Raw stdout: {result.stdout[:500]}")
                return False
        else:
            print(f"Script failed with return code {result.returncode}")
            print(f"stderr: {result.stderr[:500]}")
            return False
            
    except subprocess.TimeoutExpired:
        print("Test timed out")
        return False
    except Exception as e:
        print(f"Test execution failed: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(script_path)
        except:
            pass

if __name__ == "__main__":
    success = test_isolated_browser()
    print(f"Isolated test result: {'SUCCESS' if success else 'FAILED'}")