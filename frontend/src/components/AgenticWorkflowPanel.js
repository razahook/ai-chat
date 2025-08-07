import React, { useState, useEffect } from 'react';
import './AgenticWorkflowPanel.css';

const AgenticWorkflowPanel = ({ isOpen, onClose, workflowUpdates, contextHistory, fileOperations }) => {
  const [activeTab, setActiveTab] = useState('workflow');
  const [filteredUpdates, setFilteredUpdates] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    if (workflowUpdates) {
      const filtered = workflowUpdates.filter(update =>
        JSON.stringify(update).toLowerCase().includes(searchTerm.toLowerCase())
      );
      setFilteredUpdates(filtered);
    }
  }, [workflowUpdates, searchTerm]);

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  const getUpdateIcon = (type) => {
    const icons = {
      'workflow_started': '🚀',
      'phase_started': '📋',
      'phase_completed': '✅',
      'subtask_started': '🔧',
      'subtask_completed': '✅',
      'subtask_failed': '❌',
      'tool_execution': '⚙️',
      'workflow_completed': '🎉',
      'workflow_failed': '💥',
      'decomposition': '🧠',
      'execution': '⚡',
      'testing': '🧪',
      'file_operation': '📁'
    };
    return icons[type] || '📢';
  };

  const getStatusColor = (type) => {
    const colors = {
      'completed': '#10b981',
      'failed': '#ef4444',
      'started': '#3b82f6',
      'in_progress': '#f59e0b',
      'testing': '#8b5cf6'
    };
    
    if (type.includes('completed')) return colors.completed;
    if (type.includes('failed')) return colors.failed;
    if (type.includes('started')) return colors.started;
    return colors.in_progress;
  };

  const renderWorkflowTab = () => (
    <div className="workflow-tab">
      <div className="search-bar">
        <input
          type="text"
          placeholder="Search workflow updates..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="search-input"
        />
      </div>
      
      <div className="workflow-timeline">
        {filteredUpdates.map((update, index) => (
          <div key={index} className="timeline-item" style={{ borderLeftColor: getStatusColor(update.type) }}>
            <div className="timeline-header">
              <span className="timeline-icon">{getUpdateIcon(update.type)}</span>
              <span className="timeline-type">{update.type.replace('_', ' ').toUpperCase()}</span>
              <span className="timeline-time">{formatTimestamp(update.timestamp)}</span>
            </div>
            
            <div className="timeline-content">
              {update.message && (
                <p className="timeline-message">{update.message}</p>
              )}
              
              {update.agent && (
                <div className="agent-info">
                  <span className="agent-badge">{update.agent}</span>
                  {update.model && <span className="model-badge">{update.model}</span>}
                </div>
              )}
              
              {update.subtask_id && (
                <div className="subtask-id">Subtask: {update.subtask_id}</div>
              )}
              
              {update.tool && (
                <div className="tool-execution">
                  <strong>Tool:</strong> {update.tool}
                  {update.result && (
                    <pre className="tool-result">{JSON.stringify(update.result, null, 2)}</pre>
                  )}
                </div>
              )}
              
              {update.error && (
                <div className="error-details">
                  <strong>Error:</strong> {update.error}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  const renderContextTab = () => (
    <div className="context-tab">
      <h3>Rolling Context Window</h3>
      {contextHistory && contextHistory.messages ? (
        <div className="context-messages">
          <div className="context-stats">
            <div className="stat-item">
              <span className="stat-label">Messages:</span>
              <span className="stat-value">{contextHistory.messages.length}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Tool Outputs:</span>
              <span className="stat-value">{contextHistory.tool_outputs?.length || 0}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Important Context:</span>
              <span className="stat-value">{contextHistory.important_context?.length || 0}</span>
            </div>
          </div>
          
          <div className="context-content">
            {contextHistory.important_context?.map((ctx, index) => (
              <div key={index} className="context-item important">
                <span className="context-type">⭐ Important</span>
                <div className="context-text">{ctx.content}</div>
              </div>
            ))}
            
            {contextHistory.messages.slice(-10).map((msg, index) => (
              <div key={index} className="context-item">
                <span className={`context-role ${msg.role}`}>{msg.role}</span>
                <span className="context-time">{formatTimestamp(msg.timestamp)}</span>
                <div className="context-text">{msg.content}</div>
                {msg.metadata && Object.keys(msg.metadata).length > 0 && (
                  <div className="context-metadata">
                    {JSON.stringify(msg.metadata, null, 2)}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="no-context">No context history available</div>
      )}
    </div>
  );

  const renderFilesTab = () => (
    <div className="files-tab">
      <h3>File Operations & Code Generation</h3>
      {fileOperations && fileOperations.length > 0 ? (
        <div className="file-operations">
          {fileOperations.map((op, index) => (
            <div key={index} className="file-operation">
              <div className="file-header">
                <span className="file-icon">📁</span>
                <span className="file-name">{op.file_path || op.name}</span>
                <span className="file-operation-type">{op.operation || op.type}</span>
                <span className="file-time">{formatTimestamp(op.timestamp)}</span>
              </div>
              
              {op.content && (
                <div className="file-content">
                  <pre><code>{op.content.substring(0, 500)}...</code></pre>
                </div>
              )}
              
              {op.message && (
                <div className="file-message">{op.message}</div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="no-files">No file operations recorded</div>
      )}
    </div>
  );

  const renderTestsTab = () => (
    <div className="tests-tab">
      <h3>Automated Testing & Validation</h3>
      <div className="test-info">
        <p>🧪 Enhanced agentic system includes automatic test generation and validation:</p>
        <ul>
          <li>Unit tests generated for new code</li>
          <li>Integration tests for full-stack features</li>
          <li>Code quality validation</li>
          <li>Performance testing</li>
          <li>Security scanning</li>
        </ul>
      </div>
      
      <div className="test-controls">
        <button className="test-btn" onClick={() => alert('Test runner integration coming soon!')}>
          🚀 Run All Tests
        </button>
        <button className="test-btn" onClick={() => alert('Coverage report coming soon!')}>
          📊 Coverage Report
        </button>
        <button className="test-btn" onClick={() => alert('Quality scan coming soon!')}>
          🔍 Quality Scan
        </button>
      </div>
    </div>
  );

  if (!isOpen) return null;

  return (
    <div className="agentic-workflow-panel">
      <div className="panel-header">
        <h2>🧠 Enhanced Agentic System</h2>
        <button className="close-btn" onClick={onClose}>✕</button>
      </div>
      
      <div className="panel-tabs">
        <button 
          className={`tab-btn ${activeTab === 'workflow' ? 'active' : ''}`}
          onClick={() => setActiveTab('workflow')}
        >
          🔄 Workflow
        </button>
        <button 
          className={`tab-btn ${activeTab === 'context' ? 'active' : ''}`}
          onClick={() => setActiveTab('context')}
        >
          🧠 Context
        </button>
        <button 
          className={`tab-btn ${activeTab === 'files' ? 'active' : ''}`}
          onClick={() => setActiveTab('files')}
        >
          📁 Files
        </button>
        <button 
          className={`tab-btn ${activeTab === 'tests' ? 'active' : ''}`}
          onClick={() => setActiveTab('tests')}
        >
          🧪 Tests
        </button>
      </div>
      
      <div className="panel-content">
        {activeTab === 'workflow' && renderWorkflowTab()}
        {activeTab === 'context' && renderContextTab()}
        {activeTab === 'files' && renderFilesTab()}
        {activeTab === 'tests' && renderTestsTab()}
      </div>
    </div>
  );
};

export default AgenticWorkflowPanel;