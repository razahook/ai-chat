#!/usr/bin/env python3
"""
Test to explore browser-use package structure
"""

import sys
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

def explore_browser_use():
    """Explore the browser-use package structure"""
    print("🔍 Exploring browser-use package structure...")
    
    try:
        from autonomous_browser_agent import autonomous_browser
        
        # Test script to explore the package
        test_script = '''
import browser_use
import inspect

print("=== browser_use package info ===")
print("Package:", browser_use)
print("Version:", getattr(browser_use, '__version__', 'unknown'))

print("\\n=== Available modules ===")
for name in dir(browser_use):
    if not name.startswith('_'):
        obj = getattr(browser_use, name)
        if inspect.ismodule(obj):
            print(f"Module: {name}")

print("\\n=== browser_use.browser module ===")
try:
    import browser_use.browser
    print("browser module:", browser_use.browser)
    
    print("\\n--- browser submodules ---")
    for name in dir(browser_use.browser):
        if not name.startswith('_'):
            obj = getattr(browser_use.browser, name)
            if inspect.ismodule(obj):
                print(f"  Submodule: {name}")
                
    print("\\n--- browser.views module ---")
    try:
        import browser_use.browser.views
        print("views module:", browser_use.browser.views)
        
        print("\\n--- views contents ---")
        for name in dir(browser_use.browser.views):
            if not name.startswith('_'):
                obj = getattr(browser_use.browser.views, name)
                print(f"  {name}: {type(obj).__name__}")
                
    except ImportError as e:
        print(f"  Error importing views: {e}")
        
except ImportError as e:
    print(f"Error importing browser module: {e}")

print("\\n=== Agent class info ===")
try:
    from browser_use import Agent
    print("Agent class:", Agent)
    print("Agent init signature:", inspect.signature(Agent.__init__))
    
    # Check what parameters Agent expects
    if hasattr(Agent, '__init__'):
        sig = inspect.signature(Agent.__init__)
        print("\\n--- Agent __init__ parameters ---")
        for param_name, param in sig.parameters.items():
            if param_name != 'self':
                print(f"  {param_name}: {param.default}")
                
except ImportError as e:
    print(f"Error importing Agent: {e}")

print("\\n=== Alternative imports ===")
# Try different possible import paths
possible_imports = [
    'browser_use.browser',
    'browser_use.browser.views', 
    'browser_use.views',
    'browser_use.config',
    'browser_use.browser.config',
    'browser_use.browser_use',
]

for import_path in possible_imports:
    try:
        module = __import__(import_path, fromlist=['*'])
        print(f"[SUCCESS] {import_path}: {module}")
        
        # List contents
        for name in dir(module):
            if not name.startswith('_') and 'config' in name.lower():
                obj = getattr(module, name)
                print(f"  Found config-like object: {name} ({type(obj).__name__})")
                
    except ImportError as e:
        print(f"[FAIL] {import_path}: {e}")
'''
        
        # Run the exploration script
        result = subprocess.run([
            str(autonomous_browser.python_exe), 
            '-c', 
            test_script
        ], capture_output=True, text=True, timeout=60)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ Exploration failed: {str(e)}")
        return False

if __name__ == "__main__":
    import subprocess
    explore_browser_use() 