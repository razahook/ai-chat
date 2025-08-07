# Daytona Sandbox Pre-Spin Setup for AI Agents

This guide explains how to set up and use the pre-spun Daytona sandbox system for optimal AI agent performance.

## 🎯 Overview

The pre-spin system initializes a Daytona sandbox before AI agents need it, eliminating cold-start delays and ensuring immediate tool access for:
- File operations (create, read, update, delete)
- Code execution (Python, JavaScript, etc.)
- Development workspace management
- Package installation
- Git operations

## 🚀 Quick Start

### Option 1: Automatic Pre-Spin with Server Start

```bash
# Start server with automatic sandbox pre-spin
cd backend
python startup_with_sandbox.py
```

This will:
1. Pre-spin the Daytona sandbox with workspace setup
2. Start the FastAPI server 
3. Make AI agents immediately available with full tool access

### Option 2: Manual Pre-Spin

```bash
# Pre-spin sandbox manually
cd backend
python daytona_pre_spin.py
```

Then start the server normally:
```bash
python main.py
```

### Option 3: API-Based Pre-Spin

Start the server first, then trigger pre-spin via API:

```bash
# Start server
python main.py
```

```bash
# Pre-spin sandbox via API
curl -X POST "http://localhost:8000/sandbox/pre-spin?workspace_setup=true"
```

## 🔧 Configuration

### Environment Variables

Ensure these Daytona environment variables are set:

```bash
export DAYTONA_API_KEY="your-daytona-api-key"
export DAYTONA_API_URL="https://app.daytona.io/api"
export DAYTONA_ORG_ID="your-org-id"
export DAYTONA_TARGET="your-target"
```

### Workspace Structure

The pre-spin utility automatically creates this development workspace:

```
/
├── frontend/
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── styles/        # CSS files
│   │   └── __tests__/     # Frontend tests
├── backend/
│   ├── api_endpoints/     # API route files
│   ├── models/           # Database models
│   └── tests/           # Backend tests
├── docs/                # Documentation
├── scripts/             # Utility scripts
├── tmp/                 # Temporary files
└── README.md           # Workspace info
```

## 🤖 Using AI Agents with Pre-Spun Sandbox

### Example: Create React Component

```bash
curl -X POST "http://localhost:8000/agents/tools/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Create a new React component called UserProfile.jsx in the components folder with props for name, email, and avatar",
    "agent_type": "frontend-dev"
  }'
```

**Expected Result:**
- ✅ Component code generated via MCP tools
- ✅ File created at `frontend/src/components/UserProfile.jsx`
- ✅ Code validated for syntax and React best practices
- ✅ Success response with file details

### Example: Create API Endpoint

```bash
curl -X POST "http://localhost:8000/agents/tools/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Create a FastAPI endpoint for user authentication with POST /api/auth/login",
    "agent_type": "backend-dev"
  }'
```

### Example: Run Tests

```bash
curl -X POST "http://localhost:8000/agents/tools/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Run all frontend tests and report results",
    "agent_type": "test-runner"
  }'
```

## 📊 Monitoring Sandbox Status

### Check Sandbox Status

```bash
curl "http://localhost:8000/sandbox/status"
```

Response:
```json
{
  "ready": true,
  "sandbox_info": {
    "sandbox_id": "abc123-sandbox-id",
    "initialization_time": 2.45,
    "workspace_setup": true,
    "ready_timestamp": "2025-08-06T14:30:00Z"
  },
  "last_check": "2025-08-06T14:35:00Z",
  "responsive": true
}
```

### Server Health Check

```bash
curl "http://localhost:8000/health"
```

## 🔍 Troubleshooting

### Sandbox Not Ready

If agents report tool access issues:

1. **Check sandbox status:**
   ```bash
   curl "http://localhost:8000/sandbox/status"
   ```

2. **Re-spin if needed:**
   ```bash
   curl -X POST "http://localhost:8000/sandbox/pre-spin"
   ```

3. **Check logs:**
   Look for sandbox initialization messages in server logs

### API Key Issues

```bash
# Verify API key is set
echo $DAYTONA_API_KEY

# Test Daytona CLI access
daytona sandbox list
```

### Connectivity Issues

```bash
# Test network connectivity to Daytona
curl -H "Authorization: Bearer $DAYTONA_API_KEY" \
  "https://app.daytona.io/api/health"
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   AI Agents     │───▶│   Agent Toolkit  │───▶│  Pre-Spun       │
│                 │    │                  │    │  Daytona        │
│ • frontend-dev  │    │ • readFile()     │    │  Sandbox        │
│ • backend-dev   │    │ • writeFile()    │    │                 │
│ • test-runner   │    │ • runCommand()   │    │ • Workspace     │
└─────────────────┘    │ • generateCode() │    │ • File System   │
                       └──────────────────┘    │ • Python Env    │
                                              └─────────────────┘
```

### Flow:
1. **Pre-Spin**: Sandbox initialized with workspace structure
2. **Agent Request**: User requests task via API
3. **Tool Access**: Agent uses toolkit to perform operations
4. **Sandbox Execution**: Operations executed in pre-spun sandbox
5. **Response**: Results returned immediately (no cold start)

## 🚀 Performance Benefits

### Before Pre-Spin:
- 🐌 Cold start: 3-5 seconds per operation
- 🔄 Sandbox creation delay for each agent task
- ⏳ Tool initialization overhead

### After Pre-Spin:
- ⚡ Immediate execution: <100ms per operation
- 🏃‍♂️ Hot sandbox ready for all agents
- 🎯 Zero initialization overhead

## 🔗 API Endpoints Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/sandbox/pre-spin` | POST | Pre-initialize sandbox |
| `/sandbox/status` | GET | Check sandbox status |
| `/agents/tools/execute` | POST | Execute agent task with tools |
| `/health` | GET | Server health check |
| `/mcp/tools/list` | GET | List available MCP tools |

## 📝 Best Practices

1. **Pre-spin at startup** - Use `startup_with_sandbox.py` for production
2. **Monitor status** - Check `/sandbox/status` before heavy operations
3. **Workspace setup** - Always enable workspace setup for development tasks
4. **Error handling** - Agents gracefully fallback if sandbox unavailable
5. **Environment variables** - Secure and properly configure Daytona credentials

## 🎉 Ready to Use!

Your AI agents now have:
- ✅ **Immediate tool access** - No cold starts
- ✅ **Full file operations** - Create, read, update, delete
- ✅ **Code execution** - Python, JavaScript, shell commands
- ✅ **Workspace management** - Organized development structure
- ✅ **Persistent session** - Sandbox stays warm between tasks

The agents can now truly **create files, run code, and modify your project** in the Daytona sandbox environment!