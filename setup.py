#!/usr/bin/env python3
"""
Local Setup Script for AI Multi-Model Web Application
Handles backend dependencies, environment setup, and initial configuration
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(command, cwd=None, check=True):
    """Run a command and return the result"""
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            cwd=cwd, 
            capture_output=True, 
            text=True,
            check=check
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr, e.returncode

def check_python_version():
    """Ensure Python 3.9+ is installed"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9+ required. Current version:", sys.version)
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_node_version():
    """Check if Node.js is installed"""
    stdout, stderr, code = run_command("node --version", check=False)
    if code != 0:
        print("❌ Node.js not found. Please install Node.js 18+")
        return False
    
    version = stdout.strip().replace('v', '')
    major_version = int(version.split('.')[0])
    if major_version < 18:
        print(f"❌ Node.js 18+ required. Current version: {version}")
        return False
    
    print(f"✅ Node.js {version}")
    return True

# Docker check removed - using local execution only

def setup_backend():
    """Set up Python backend dependencies"""
    print("\n🔧 Setting up backend...")
    
    backend_dir = Path("backend")
    if not backend_dir.exists():
        print("❌ Backend directory not found")
        return False
    
    # Create virtual environment
    print("Creating virtual environment...")
    stdout, stderr, code = run_command("py -m venv venv", cwd=backend_dir)
    if code != 0:
        print(f"❌ Failed to create virtual environment: {stderr}")
        return False
    
    # Determine activation script based on OS
    if platform.system() == "Windows":
        activate_script = "venv\\Scripts\\activate"
        pip_command = "venv\\Scripts\\pip"
        python_command = "venv\\Scripts\\python"
    else:
        activate_script = "venv/bin/activate"
        pip_command = "venv/bin/pip"
        python_command = "venv/bin/python"
    
    # Install dependencies
    print("Installing Python dependencies...")
    stdout, stderr, code = run_command(f"{pip_command} install -r requirements.txt", cwd=backend_dir)
    if code != 0:
        print(f"❌ Failed to install dependencies: {stderr}")
        return False
    
    print("✅ Backend setup complete")
    return True

def setup_frontend():
    """Set up React frontend dependencies"""
    print("\n🔧 Setting up frontend...")
    
    frontend_dir = Path("Scraper-v1/frontend")
    if not frontend_dir.exists():
        print("❌ Frontend directory not found")
        return False
    
    # Install npm dependencies
    print("Installing npm dependencies...")
    stdout, stderr, code = run_command("npm install", cwd=frontend_dir)
    if code != 0:
        print(f"❌ Failed to install npm dependencies: {stderr}")
        return False
    
    print("✅ Frontend setup complete")
    return True

def create_env_file():
    """Create sample .env file"""
    print("\n📝 Creating environment configuration...")
    
    env_content = """# AI Provider API Keys (Required)
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Database (Optional - will use in-memory if not provided)
MONGO_URL=mongodb://localhost:27017
DB_NAME=agentic_ai

# Browser Automation (Optional)
BROWSERLESS_API_KEY=your_browserless_api_key_here
BROWSER_USE_WEBUI_URL=http://localhost:7788

# Cloud Sandbox (Optional)
CLOUD_SANDBOX_URL=
CLOUD_SANDBOX_API_KEY=

# Server Configuration
HOST=0.0.0.0
PORT=8000
"""
    
    env_file = Path("backend/.env")
    if not env_file.exists():
        with open(env_file, 'w') as f:
            f.write(env_content)
        print(f"✅ Created {env_file}")
        print("📝 Please edit backend/.env with your actual API keys")
    else:
        print("✅ .env file already exists")

def create_start_scripts():
    """Create convenient start scripts"""
    print("\n📜 Creating start scripts...")
    
    # Windows batch script
    if platform.system() == "Windows":
        start_backend_content = """@echo off
cd backend
call venv\\Scripts\\activate
py main.py
"""
        
        start_frontend_content = """@echo off
cd Scraper-v1\\frontend
npm start
"""
        
        with open("start-backend.bat", 'w') as f:
            f.write(start_backend_content)
        
        with open("start-frontend.bat", 'w') as f:
            f.write(start_frontend_content)
        
        print("✅ Created start-backend.bat and start-frontend.bat")
    
    # Unix shell scripts
    start_backend_content = """#!/bin/bash
cd backend
source venv/bin/activate
py main.py
"""
    
    start_frontend_content = """#!/bin/bash
cd Scraper-v1/frontend
npm start
"""
    
    with open("start-backend.sh", 'w') as f:
        f.write(start_backend_content)
    
    with open("start-frontend.sh", 'w') as f:
        f.write(start_frontend_content)
    
    # Make scripts executable on Unix
    if platform.system() != "Windows":
        os.chmod("start-backend.sh", 0o755)
        os.chmod("start-frontend.sh", 0o755)
    
    print("✅ Created start-backend.sh and start-frontend.sh")

def main():
    """Main setup function"""
    print("🚀 AI Multi-Model Web Application - Local Setup")
    print("=" * 50)
    
    # Check prerequisites
    print("\n📋 Checking prerequisites...")
    if not check_python_version():
        return False
    
    if not check_node_version():
        return False
    
    # Docker check removed - using local execution only
    
    # Setup components
    if not setup_backend():
        return False
    
    if not setup_frontend():
        return False
    
    # Create configuration
    create_env_file()
    create_start_scripts()
    
    print("\n🎉 Setup Complete!")
    print("\n📋 Next Steps:")
    print("1. Edit backend/.env with your API keys")
    print("2. Start backend: py start-backend.py (or run start-backend.bat/.sh)")
    print("3. Start frontend: py start-frontend.py (or run start-frontend.bat/.sh)")
    print("4. Open http://localhost:3000 in your browser")
    print("\n💡 For testing: Run 'py test.py' after starting the servers")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)