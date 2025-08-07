// API Service for backend integration
const API_BASE_URL = 'http://localhost:8000';

class ApiService {
  constructor() {
    this.baseURL = API_BASE_URL;
  }

  // Generic API call method
  async apiCall(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error(`API call failed for ${endpoint}:`, error);
      throw error;
    }
  }

  // Health check
  async healthCheck() {
    return this.apiCall('/health');
  }

  // Get available AI providers
  async getProviders() {
    return this.apiCall('/providers');
  }

  // Direct chat (non-streaming)
  async sendChatMessage(message, provider = 'openai', model = null) {
    return this.apiCall('/chat', {
      method: 'POST',
      body: JSON.stringify({
        message,
        provider,
        model,
      }),
    });
  }

  // Agent task creation
  async createAgentTask(description, taskType = 'general') {
    return this.apiCall('/agents/task', {
      method: 'POST',
      body: JSON.stringify({
        description,
        task_type: taskType,
      }),
    });
  }

  // Get agent status
  async getAgentStatus() {
    return this.apiCall('/agents/status');
  }

  // Enhanced agent task
  async createEnhancedAgentTask(description, mode = null, complexity = 'moderate', qualityLevel = 'production') {
    const params = new URLSearchParams({
      description,
      complexity,
      quality_level: qualityLevel,
    });
    if (mode) params.append('mode', mode);

    return this.apiCall(`/agents/enhanced/task?${params}`, {
      method: 'POST',
    });
  }

  // Get available agent modes
  async getAgentModes() {
    return this.apiCall('/agents/modes');
  }

  // Code execution
  async executeCode(code, language = 'python') {
    return this.apiCall('/execute/code', {
      method: 'POST',
      body: JSON.stringify({
        code,
        language,
      }),
    });
  }

  // AI code generation and execution
  async generateAndExecuteCode(taskDescription, language = 'python') {
    const params = new URLSearchParams({
      task_description: taskDescription,
      language,
    });
    return this.apiCall(`/execute/ai-generate?${params}`, {
      method: 'POST',
    });
  }

  // Browser automation
  async createBrowserSession() {
    return this.apiCall('/browser/session', {
      method: 'POST',
    });
  }

  async executeBrowserTask(task, sessionId) {
    const params = new URLSearchParams({
      task,
      session_id: sessionId,
    });
    return this.apiCall(`/browser/execute?${params}`, {
      method: 'POST',
    });
  }

  // Project creation
  async createProject(description, projectType = 'fullstack') {
    const params = new URLSearchParams({
      description,
      project_type: projectType,
    });
    return this.apiCall(`/projects/create?${params}`, {
      method: 'POST',
    });
  }

  // MCP (Model Context Protocol) endpoints
  async getMCPServers() {
    return this.apiCall('/mcp/servers');
  }

  async getMCPCapabilities() {
    return this.apiCall('/mcp/capabilities');
  }

  async callMCPTool(toolName, toolArguments) {
    const params = new URLSearchParams({
      tool_name: toolName,
      arguments: JSON.stringify(toolArguments),
    });
    return this.apiCall(`/mcp/tools/call?${params}`, {
      method: 'POST',
    });
  }

  // System stats
  async getSystemStats() {
    return this.apiCall('/stats');
  }

  // Session management
  async getSessionInfo(sessionId) {
    return this.apiCall(`/sessions/${sessionId}`);
  }

  async getSessionHistory(sessionId, limit = 50) {
    return this.apiCall(`/sessions/${sessionId}/history?limit=${limit}`);
  }
}

// Create and export a singleton instance
const apiService = new ApiService();
export default apiService;
