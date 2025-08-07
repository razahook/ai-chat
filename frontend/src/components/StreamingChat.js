
import React, { useState, useEffect, useRef, useCallback } from 'react';
import './StreamingChat.css';
import websocketService from '../services/websocket';
import DirectoryListing from './DirectoryListing';

const StreamingChat = ({ backendUrl = 'ws://localhost:8000', sessionId: propSessionId }) => {
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [currentProvider, setCurrentProvider] = useState('openrouter');
  const [availableProviders, setAvailableProviders] = useState(['openai', 'openrouter', 'gemini', 'glm']);
  const [availableModels, setAvailableModels] = useState([]);
  const [currentModel, setCurrentModel] = useState('');
  
  // Agent mode definitions
  const agentModeOptions = [
    { value: 'auto-detect', label: '[AUTO] Auto-detect', description: 'Automatically detect the best agent for your task' },
    { value: 'architect', label: '🏗️ Architect', description: 'System design and architecture planning' },
    { value: 'coder', label: '👨‍💻 Coder', description: 'Code generation with quality control' },
    { value: 'debugger', label: '🐛 Debugger', description: 'Error analysis and debugging assistance' },
    { value: 'browser', label: '🌐 Browser', description: 'Web automation and browsing tasks' },
    { value: 'chat', label: '[CHAT] Chat', description: 'General conversation and assistance' }
  ];
  
  const qualityLevelOptions = [
    { value: 'draft', label: '📝 Draft', description: 'Quick prototype code' },
    { value: 'review', label: '👀 Review', description: 'Reviewed and tested code' },
    { value: 'production', label: '🚀 Production', description: 'Production-ready code' },
    { value: 'enterprise', label: '🏢 Enterprise', description: 'Enterprise-grade with full documentation' }
  ];
  const [workflowSteps, setWorkflowSteps] = useState([]);
  const [useAgents, setUseAgents] = useState(false);
  const [sessionId] = useState(() => propSessionId || `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [hasReceivedWelcome, setHasReceivedWelcome] = useState(false);
  const [canStop, setCanStop] = useState(false);
  const [taskMode, setTaskMode] = useState('auto'); // 'auto', 'chat', 'automated' - Legacy support
  const [isSending, setIsSending] = useState(false); // Prevent double sends
  
  // New agent mode state
  const [agentMode, setAgentMode] = useState('auto-detect'); // 'auto-detect', 'architect', 'coder', 'debugger', 'browser', 'chat'
  const [qualityLevel, setQualityLevel] = useState('review'); // 'draft', 'review', 'production', 'enterprise'
  const [detectedMode, setDetectedMode] = useState(null); // Shows what mode was auto-detected
  const [availableAgentModes, setAvailableAgentModes] = useState([]);
  const [isUsingAgentSystem, setIsUsingAgentSystem] = useState(false);
  
  // Output panel state
  const [showOutputPanel, setShowOutputPanel] = useState(false);
  const [outputContent, setOutputContent] = useState(null);
  const [outputType, setOutputType] = useState('placeholder'); // 'placeholder', 'screenshot', 'code', 'file', 'generic'
  
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const streamingMessageRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const [showJumpButton, setShowJumpButton] = useState(false);
  const chatMessagesRef = useRef(null);

  const scrollToBottom = useCallback((immediate = false) => {
    // Method 1: Direct DOM scroll (most reliable)
    const chatMessages = document.querySelector('.chat-messages');
    if (chatMessages) {
      console.log(`Scroll attempt: scrollHeight=${chatMessages.scrollHeight}, scrollTop=${chatMessages.scrollTop}, immediate=${immediate}`);
      
      if (immediate) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
      } else {
        chatMessages.scrollTo({
          top: chatMessages.scrollHeight,
          behavior: 'smooth'
        });
      }
      
      // Verify scroll after attempt
      setTimeout(() => {
        console.log(`After scroll: scrollTop=${chatMessages.scrollTop}, scrollHeight=${chatMessages.scrollHeight}`);
      }, 100);
    } else {
      console.log('Chat messages container not found');
    }
    
    // Method 2: Using ref as fallback
    if (messagesEndRef.current) {
      try {
        messagesEndRef.current.scrollIntoView({ 
          behavior: immediate ? 'instant' : 'smooth',
          block: 'end',
          inline: 'nearest'
        });
      } catch (e) {
        console.log('Scroll error:', e);
        // Fallback to parent container
        const container = messagesEndRef.current.parentElement;
        if (container) {
          container.scrollTop = container.scrollHeight;
        }
      }
    }
  }, []);

  // Force immediate scroll for new messages
  const forceScrollToBottom = useCallback(() => {
    // Immediate scroll first
    scrollToBottom(true);
    
    // Follow up with animated scroll after DOM updates
    requestAnimationFrame(() => {
      scrollToBottom(false);
      // Final check after another frame
      setTimeout(() => {
        scrollToBottom(true);
      }, 100);
    });
  }, [scrollToBottom]);

  // Output panel helper functions
  const showOutputPanelWithContent = useCallback((type, content) => {
    setOutputType(type);
    setOutputContent(content);
    setShowOutputPanel(true);
  }, []);

  const hideOutputPanel = useCallback(() => {
    setShowOutputPanel(false);
    setOutputContent(null);
    setOutputType('placeholder');
  }, []);

  const updateOutputContent = useCallback((content) => {
    setOutputContent(content);
  }, []);

  // Jump to bottom function
  const jumpToBottom = useCallback(() => {
    scrollToBottom(true);
    setShowJumpButton(false);
  }, [scrollToBottom]);

  // Copy output content to clipboard
  const copyOutputContent = useCallback(async () => {
    if (!outputContent) return;
    
    try {
      let textToCopy = '';
      if (typeof outputContent === 'string') {
        textToCopy = outputContent;
      } else if (typeof outputContent === 'object') {
        textToCopy = JSON.stringify(outputContent, null, 2);
      }
      
      await navigator.clipboard.writeText(textToCopy);
      // Could add a toast notification here
    } catch (error) {
      console.error('Failed to copy content:', error);
    }
  }, [outputContent]);

  // Clear chat messages
  const clearChat = useCallback(() => {
    setMessages([]);
    localStorage.removeItem(`chat_messages_${sessionId}`);
  }, [sessionId]);

  // Message persistence with localStorage
  useEffect(() => {
    const savedMessages = localStorage.getItem(`chat_messages_${sessionId}`);
    if (savedMessages) {
      try {
        const parsedMessages = JSON.parse(savedMessages);
        setMessages(parsedMessages);
      } catch (error) {
        console.error('Failed to load saved messages:', error);
      }
    }
  }, [sessionId]);

  // Save messages to localStorage
  useEffect(() => {
    if (messages.length > 0) {
      localStorage.setItem(`chat_messages_${sessionId}`, JSON.stringify(messages));
    }
  }, [messages, sessionId]);

  // Enhanced scroll effect that triggers on message changes
  useEffect(() => {
    forceScrollToBottom();
  }, [messages, forceScrollToBottom]);

  // Additional scroll trigger for when content is streaming
  useEffect(() => {
    if (isTyping) {
      const timer = setTimeout(() => {
        forceScrollToBottom();
      }, 100);
      
      return () => clearTimeout(timer);
    }
  }, [isTyping, forceScrollToBottom]);

  // Force scroll when new messages arrive
  useEffect(() => {
    if (messages.length > 0) {
      forceScrollToBottom();
    }
  }, [messages.length, forceScrollToBottom]);

  // Mutation observer to watch for content changes and auto-scroll
  useEffect(() => {
    const chatMessages = document.querySelector('.chat-messages');
    if (!chatMessages) return;

    const observer = new MutationObserver((mutations) => {
      let shouldScroll = false;
      mutations.forEach((mutation) => {
        if (mutation.type === 'childList' || mutation.type === 'subtree') {
          shouldScroll = true;
        }
      });
      
      if (shouldScroll) {
        // Small delay to ensure content is rendered
        setTimeout(() => {
          scrollToBottom(true); // Immediate scroll for content changes
        }, 10);
      }
    });

    observer.observe(chatMessages, {
      childList: true,
      subtree: true,
      characterData: true
    });

    return () => observer.disconnect();
  }, [scrollToBottom]);





  // Set default model for OpenAI on initial load
        useEffect(() => {
          if (currentProvider === 'openrouter') {
            setCurrentModel('openrouter/horizon-beta');
          }
        }, [currentProvider]);
  
  // Fetch available agent modes on component mount
  useEffect(() => {
    const fetchAgentModes = async () => {
      try {
        const response = await fetch(`${backendUrl.replace('ws://', 'http://').replace('wss://', 'https://')}/api/agents/modes`);
        if (response.ok) {
          const data = await response.json();
          setAvailableAgentModes(data.modes || []);
          setIsUsingAgentSystem(true);
        }
      } catch (error) {
        console.log('Agent system not available, using legacy mode');
        setIsUsingAgentSystem(false);
      }
    };
    
    fetchAgentModes();
  }, [backendUrl]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      if (websocket && websocket.readyState === WebSocket.OPEN) {
        websocket.close(1000, 'Component unmounting');
      }
    };
  }, [websocket]);

  const addSystemMessage = useCallback((content, subtype = 'info') => {
    const message = {
      id: `system_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      type: 'system',
      subtype,
      content,
      timestamp: new Date().toISOString(),
      is_complete: true
    };
    setMessages(prev => [...prev, message]);
  }, []);

  const addAgentMessage = useCallback((content, subtype = 'info') => {
    const message = {
      id: `agent_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      type: 'agent',
      subtype,
      content,
      timestamp: new Date().toISOString(),
      is_complete: true
    };
    setMessages(prev => [...prev, message]);
  }, []);

  const handleAgentUpdate = useCallback((update) => {
    let content = '';
    let subtype = 'info';

    switch (update.type) {
      case 'task_started':
        content = `🎯 Task Started: ${update.description}`;
        subtype = 'info';
        break;
      case 'plan_created':
        content = `📋 Plan Created: ${update.subtasks} subtasks identified\n${update.analysis}`;
        subtype = 'success';
        break;
      case 'subtask_started':
        content = `⚙️ ${update.agent}: ${update.description}`;
        subtype = 'progress';
        break;
      case 'subtask_completed':
        content = `✅ Subtask Completed: ${JSON.stringify(update.result, null, 2)}`;
        subtype = 'success';
        break;
      case 'subtask_failed':
        content = `❌ Subtask Failed: ${update.error}`;
        subtype = 'error';
        break;
      case 'task_completed':
        content = `🎉 Task Completed! ${update.completed_subtasks}/${update.completed_subtasks + update.failed_subtasks} subtasks successful`;
        subtype = 'success';
        break;
      default:
        content = JSON.stringify(update, null, 2);
    }

    addAgentMessage(content, subtype);
  }, [addAgentMessage]);

  const handleWebSocketMessage = useCallback((data) => {
    switch (data.type) {
      case 'system':
        if (data.available_providers?.length > 0) {
          setAvailableProviders(data.available_providers);
          // Only set provider if it's not already set or if current provider is not available
          if (!currentProvider || !data.available_providers.includes(currentProvider)) {
            const defaultProvider = data.available_providers.includes('openrouter') ? 'openrouter' : data.available_providers[0];
            setCurrentProvider(defaultProvider);
          }
        }
        if (!hasReceivedWelcome && data.message && data.message.includes('Connected')) {
          setHasReceivedWelcome(true);
          addSystemMessage(data.message);
        } else if (!data.message.includes('Connected')) {
          addSystemMessage(data.message);
        }
        break;

      case 'message':
        setMessages(prev => [...prev, data.data]);
        break;

      case 'message_start':
        setIsTyping(true);
        setCanStop(true);
        const startMessage = {
          ...data.data,
          content: '',
          streaming: true
        };
        setMessages(prev => [...prev, startMessage]);
        streamingMessageRef.current = startMessage.id;
        
        // Check if this might be a task requiring output panel
        const lastUserMessage = messages.filter(m => m.type === 'user').slice(-1)[0];
        const isLikelyComplexTask = lastUserMessage && (
          (isUsingAgentSystem && ['architect', 'coder', 'debugger', 'browser'].includes(lastUserMessage.actualMode)) ||
          (!isUsingAgentSystem && (lastUserMessage.actualMode === 'automated' || 
           /\b(code|build|create|develop|implement|browser|automation|task|website|search|navigate|design|debug|error)\b/i.test(lastUserMessage.content)))
        );
        
        if (isLikelyComplexTask && !showOutputPanel) {
          const agentType = isUsingAgentSystem ? lastUserMessage.actualMode : 'automated';
          let panelMessage = 'AI is processing your request...\n\n';
          
          switch (agentType) {
            case 'architect':
              panelMessage += 'Architect agent is analyzing your system design requirements and will provide architectural diagrams and recommendations.';
              break;
            case 'coder':
              panelMessage += 'Coder agent is generating high-quality code with built-in review and testing processes.';
              break;
            case 'debugger':
              panelMessage += 'Debugger agent is analyzing errors and providing detailed debugging assistance.';
              break;
            case 'browser':
              panelMessage += 'Browser agent is preparing web automation - screenshots and real-time updates will appear here.';
              break;
            default:
              panelMessage += 'This panel will show real-time updates, screenshots, and code output.';
          }
          
          showOutputPanelWithContent('generic', panelMessage);
        }
        break;

      case 'message_chunk':
        if (streamingMessageRef.current === data.data.id) {
          setMessages(prev => prev.map(msg => 
            msg.id === data.data.id 
              ? { ...msg, content: data.data.content }
              : msg
          ));
        }
        break;

      case 'message_complete':
        setIsTyping(false);
        setCanStop(false);
        setMessages(prev => prev.map(msg => 
          msg.id === data.data.id 
            ? { ...data.data, streaming: false }
            : msg
        ));
        streamingMessageRef.current = null;
        
        // Hide output panel if this was just a chat message (not a complex task)
        const latestUserMessage = messages.filter(m => m.type === 'user').slice(-1)[0];
        const wasChatOnly = latestUserMessage && (
          (isUsingAgentSystem && latestUserMessage.actualMode === 'chat') ||
          (!isUsingAgentSystem && (latestUserMessage.actualMode === 'chat' || (taskMode === 'chat' && !latestUserMessage.actualMode)))
        );
        
        if (wasChatOnly && showOutputPanel && outputType === 'generic' && 
            outputContent && outputContent.includes('AI is processing your request')) {
          // Only hide if it was showing the generic processing message
          setTimeout(() => hideOutputPanel(), 2000);
        }
        break;

      case 'agent_processing_start':
        addAgentMessage('[SYSTEM] Multi-Agent System Activated', 'system');
        addAgentMessage(data.message, 'info');
        showOutputPanelWithContent('generic', '[SYSTEM] Multi-Agent System Processing...\n\n' + data.message);
        break;

      case 'agent_update':
        handleAgentUpdate(data.data);
        const workflowStep = {
          id: `workflow_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
          type: data.data.type,
          content: data.data.description || JSON.stringify(data.data),
          timestamp: new Date().toISOString(),
          status: data.data.type.includes('failed') ? 'error' : data.data.type.includes('completed') ? 'success' : 'running'
        };
        setWorkflowSteps(prev => [...prev, workflowStep]);
        
        // Update output panel with current agent progress
        if (showOutputPanel) {
          const formattedUpdate = `${data.data.type}: ${data.data.description || JSON.stringify(data.data)}`;
          updateOutputContent(prev => prev ? `${prev}\n\n${formattedUpdate}` : formattedUpdate);
        }
        break;

      case 'agent_processing_complete':
        addAgentMessage(data.message, 'success');
        break;

      case 'provider_switched':
        setCurrentProvider(data.provider);
        setAvailableModels(data.available_models || []);
        addSystemMessage(`Switched to ${data.provider}`);
        break;

      case 'model_switched':
        setCurrentModel(data.model);
        addSystemMessage(`Switched to model: ${data.model}`);
        break;

      case 'browser_automation_start':
        addSystemMessage(`[BROWSER] Browser Automation: ${data.message}`, 'info');
        showOutputPanelWithContent('generic', `[BROWSER] Browser Automation Started\n\n${data.message}\n\nWaiting for screenshots and updates...`);
        break;

      case 'browser_automation_completed':
        addSystemMessage(`✅ Browser task completed: ${data.message}`, 'success');
        if (data.data) {
          addSystemMessage(`📄 Result: ${JSON.stringify(data.data, null, 2)}`, 'info');
        }
        // Update output panel with completion status
        if (showOutputPanel) {
          updateOutputContent(prev => `${prev}\n\n✅ Task Completed: ${data.message}\n\nResult: ${JSON.stringify(data.data, null, 2)}`);
        }
        break;

      case 'browser_automation_failed':
        addSystemMessage(`❌ Browser automation failed: ${data.message}`, 'error');
        if (showOutputPanel) {
          updateOutputContent(prev => `${prev}\n\n❌ Task Failed: ${data.message}`);
        }
        break;

      case 'browser_automation_error':
        addSystemMessage(`[ERROR] Browser automation error: ${data.message}`, 'error');
        if (showOutputPanel) {
          updateOutputContent(prev => `${prev}\n\n[ERROR] Error: ${data.message}`);
        }
        break;
        
      case 'browser_screenshot':
        if (data.screenshot) {
          showOutputPanelWithContent('screenshot', data.screenshot);
        }
        break;
        
      case 'code_execution_start':
        showOutputPanelWithContent('code', { code: data.code || 'Code execution started...', status: 'running' });
        break;
        
      case 'code_execution_result':
        if (showOutputPanel) {
          updateOutputContent({ 
            code: outputContent?.code || data.code || 'Code executed',
            result: data.result || data.output,
            status: data.success ? 'success' : 'error'
          });
        } else {
          showOutputPanelWithContent('code', { 
            code: data.code || 'Code executed',
            result: data.result || data.output,
            status: data.success ? 'success' : 'error'
          });
        }
        break;

      case 'error':
        addSystemMessage(`Error: ${data.message}`, 'error');
        setIsTyping(false);
        break;

      case 'file_operation':
        // Trigger FileBrowser refresh when files are created/modified
        if (data.operation === 'create' && data.file_path) {
          // Dispatch a custom event that FileBrowser can listen to
          window.dispatchEvent(new CustomEvent('fileOperationNotification', {
            detail: {
              operation: data.operation,
              filePath: data.file_path,
              message: data.message
            }
          }));
        }
        break;

      case 'pong':
        break;

      default:
        // Unknown message type - silently ignore for performance
    }
  }, [currentProvider, availableProviders, hasReceivedWelcome, setWorkflowSteps, setIsTyping, setCanStop, setMessages, streamingMessageRef, setCurrentProvider, setAvailableModels, setCurrentModel, addSystemMessage, addAgentMessage, handleAgentUpdate, showOutputPanelWithContent, showOutputPanel, updateOutputContent, outputContent, messages, taskMode, outputType, hideOutputPanel]);

  const connectWebSocket = useCallback(async () => {
    if (connecting || connected) return;
    
    setConnecting(true);
    
    try {
      await websocketService.connect(sessionId);
      setConnected(true);
      setConnecting(false);
      
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
    } catch (error) {
      console.error('Failed to connect WebSocket:', error);
      setConnected(false);
      setConnecting(false);
      
      // Schedule reconnect
      if (!reconnectTimeoutRef.current) {
        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectTimeoutRef.current = null;
          connectWebSocket();
        }, 3000);
      }
    }
  }, [sessionId, connecting, connected]);

  // Set up WebSocket event handlers
  useEffect(() => {
    const messageHandler = (data) => {
      handleWebSocketMessage(data);
    };
    
    const connectionHandler = (event) => {
      if (event.type === 'connected') {
        setConnected(true);
        setConnecting(false);
      } else if (event.type === 'disconnected') {
        setConnected(false);
        setConnecting(false);
        setIsTyping(false);
        
        // Schedule reconnect if it wasn't a normal closure
        if (event.code !== 1000 && !reconnectTimeoutRef.current) {
          reconnectTimeoutRef.current = setTimeout(() => {
            reconnectTimeoutRef.current = null;
            connectWebSocket();
          }, 3000);
        }
      }
    };
    
    const errorHandler = (event) => {
      setConnected(false);
      setConnecting(false);
    };
    
    // Register handlers
    websocketService.onMessage(messageHandler);
    websocketService.onConnection(connectionHandler);
    websocketService.onError(errorHandler);
    
    return () => {
      // Cleanup handlers
      websocketService.offMessage(messageHandler);
      websocketService.offConnection(connectionHandler);
      websocketService.offError(errorHandler);
    };
  }, [handleWebSocketMessage, connectWebSocket]);
  
  // Connect WebSocket on component mount
  useEffect(() => {
    // Only connect if not already connected
    if (!connected && !connecting) {
      const timer = setTimeout(() => {
        connectWebSocket();
      }, 100);
      
      return () => {
        clearTimeout(timer);
      };
    }
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      websocketService.disconnect();
    };
  }, [connected, connecting, connectWebSocket]);

  const sendMessage = () => {
    if (!input.trim() || !connected || isTyping || isSending) return;
    
    setIsSending(true); // Prevent double sends

    // Determine the actual mode based on agent mode selection
    let actualUseAgents = useAgents;
    let actualAgentMode = agentMode;
    
    if (isUsingAgentSystem) {
      // New agent system logic
      if (agentMode === 'auto-detect') {
        // Auto-detect agent mode based on input content
        const architectKeywords = ['design', 'architecture', 'system', 'plan', 'structure', 'diagram', 'blueprint'];
        const coderKeywords = ['code', 'build', 'create', 'develop', 'implement', 'function', 'class', 'variable'];
        const debuggerKeywords = ['debug', 'error', 'bug', 'fix', 'issue', 'problem', 'exception', 'crash'];
        const browserKeywords = ['go to', 'search for', 'click', 'navigate', 'visit', 'open', 'browse', 'find', 'look up', 'google', 'website', 'webpage', 'url'];
        
        const inputLower = input.toLowerCase();
        if (architectKeywords.some(keyword => inputLower.includes(keyword))) {
          actualAgentMode = 'architect';
        } else if (debuggerKeywords.some(keyword => inputLower.includes(keyword))) {
          actualAgentMode = 'debugger';
        } else if (coderKeywords.some(keyword => inputLower.includes(keyword))) {
          actualAgentMode = 'coder';
        } else if (browserKeywords.some(keyword => inputLower.includes(keyword))) {
          actualAgentMode = 'browser';
        } else {
          actualAgentMode = 'chat';
        }
        
        setDetectedMode(actualAgentMode);
      }
      
      actualUseAgents = actualAgentMode !== 'chat';
    } else {
      // Legacy task mode logic for backward compatibility
      if (taskMode === 'auto') {
        const browserKeywords = ['go to', 'search for', 'click', 'navigate', 'visit', 'open', 'browse', 'find', 'look up', 'google', 'website', 'webpage', 'url'];
        const hasBrowserKeywords = browserKeywords.some(keyword => input.toLowerCase().includes(keyword));
        actualUseAgents = hasBrowserKeywords;
      } else if (taskMode === 'chat') {
        actualUseAgents = false;
      } else if (taskMode === 'architect' || taskMode === 'coder' || taskMode === 'debugger' || taskMode === 'browser') {
        actualUseAgents = true;
      }
    }

    const userMessage = {
      id: `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      type: 'user',
      content: input.trim(),
      timestamp: new Date().toISOString(),
      is_complete: true,
      mode: isUsingAgentSystem ? agentMode : taskMode,
      actualMode: isUsingAgentSystem ? actualAgentMode : (actualUseAgents ? 'automated' : 'chat'),
      detectedMode: isUsingAgentSystem ? detectedMode : null,
      qualityLevel: agentMode === 'coder' ? qualityLevel : null
    };

    setMessages(prev => [...prev, userMessage]);

    if (connected) {
      const payload = {
        type: 'chat_message',
        content: input.trim(),
        provider: currentProvider,
        model: currentModel,
        use_agents: actualUseAgents,
        agent_mode: isUsingAgentSystem ? actualAgentMode : null,
        quality_level: (isUsingAgentSystem && actualAgentMode === 'coder') ? qualityLevel : null,
        // Enhanced agentic mode is now handled automatically by the backend
        // No need to explicitly set use_enhanced_agentic - it's intelligently detected
      };
      
      websocketService.ws.send(JSON.stringify(payload));
    }

    setInput('');
    setIsTyping(true);
    setCanStop(true);
    setIsSending(false); // Reset sending flag
  };

  const stopChat = () => {
    if (connected && websocketService.ws && websocketService.ws.readyState === WebSocket.OPEN) {
      websocketService.ws.send(JSON.stringify({ type: 'stop_chat' }));
    }
    setIsTyping(false);
    setCanStop(false);
    streamingMessageRef.current = null;
  };

  const switchProvider = (provider) => {
    setCurrentProvider(provider);
    
    // Set default model for OpenRouter
        if (provider === 'openrouter') {
          setCurrentModel('openrouter/horizon-beta');
        } else {
          setCurrentModel(''); // Reset to default for other providers
        }
    
    if (connected && websocketService.ws) {
      websocketService.ws.send(JSON.stringify({
        type: 'switch_provider',
        provider: provider
      }));
    }
  };

  const switchModel = (model) => {
    if (connected && websocketService.ws) {
      websocketService.ws.send(JSON.stringify({
        type: 'switch_model',
        model: model
      }));
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', { 
      hour12: false, 
      hour: '2-digit', 
      minute: '2-digit', 
      second: '2-digit' 
    });
  };

  // Helper function to check if content is a directory listing
  const isDirectoryListing = (text) => {
    if (!text) return false;
    const trimmed = text.trim();
    // Check if it starts with Directory: or contains directory listing patterns
    return trimmed.startsWith('Directory:') || 
           (trimmed.includes('Directory:') && (trimmed.includes('[DIR]') || trimmed.includes('[FILE]')));
  };

  const renderMessage = (content) => {
    if (!content) return null;
    
    console.log('DEBUG renderMessage received:', typeof content, content);
    let displayContent = content;
    
    // Enhanced JSON parsing logic to handle tool results and nested structures
    try {
      // Handle case where content is already an object with the tool result structure
      if (typeof content === 'object' && content !== null && content.content && Array.isArray(content.content)) {
        const textContent = content.content.find(item => item.type === 'text' && item.text);
        if (textContent) {
          displayContent = textContent.text;
        }
      }
      // Check if content is a string that looks like JSON
      else if (typeof content === 'string' && (content.includes('"content"') || content.includes("'content'"))) {
        let extracted = content;
        let maxIterations = 5; // Prevent infinite loops
        
        // Keep extracting until we find the actual content or hit max iterations
        while (maxIterations > 0 && (extracted.includes('"content"') || extracted.includes("'content'"))) {
          let newExtracted = null;
          
          // Pattern 1: Handle tool result format { "content": [{ "type": "text", "text": "..." }] }
          try {
            const jsonMatch = extracted.match(/\{.*\}/s);
            if (jsonMatch) {
              const parsed = JSON.parse(jsonMatch[0]);
              if (parsed.content && Array.isArray(parsed.content)) {
                // Find the first text content
                const textContent = parsed.content.find(item => item.type === 'text' && item.text);
                if (textContent) {
                  newExtracted = textContent.text;
                }
              }
            }
          } catch (e) {
            // JSON parsing failed, try other patterns
          }
          
          // Pattern 2: Find the deepest "text": "content" (handles escaped JSON)
          if (!newExtracted) {
            const deepTextMatch = extracted.match(/"text":\s*"([^"]+(?:\\.[^"]*)*)"/g);
            if (deepTextMatch && deepTextMatch.length > 0) {
              // Take the last (deepest) match
              const lastMatch = deepTextMatch[deepTextMatch.length - 1];
              const contentMatch = lastMatch.match(/"text":\s*"([^"]+(?:\\.[^"]*)*)"/);
              if (contentMatch) {
                newExtracted = contentMatch[1];
              }
            }
          }
          
          // Pattern 3: Python dict style 'text': 'content'
          if (!newExtracted) {
            const pyTextMatch = extracted.match(/'text':\s*'([^']+(?:\\.[^']*)*)'/);
            if (pyTextMatch) {
              newExtracted = pyTextMatch[1];
            }
          }
          
          // Pattern 4: Handle "Tool Result:" prefix followed by JSON
          if (!newExtracted && extracted.includes('Tool Result:')) {
            const toolResultMatch = extracted.match(/Tool Result:\s*(.+)/s);
            if (toolResultMatch) {
              try {
                // First, try to parse as Python dict (single quotes)
                let jsonStr = toolResultMatch[1].replace(/'/g, '"');
                const toolJson = JSON.parse(jsonStr);
                if (toolJson.content && Array.isArray(toolJson.content)) {
                  const textContent = toolJson.content.find(item => item.type === 'text' && item.text);
                  if (textContent) {
                    // Handle nested escaped JSON in the text field
                    let finalText = textContent.text;
                    try {
                      // Try to parse the text field as JSON if it looks like JSON
                      if (finalText.includes('"content"') && finalText.includes('"text"')) {
                        const nestedJson = JSON.parse(finalText);
                        if (nestedJson.content && Array.isArray(nestedJson.content)) {
                          const nestedTextContent = nestedJson.content.find(item => item.type === 'text' && item.text);
                          if (nestedTextContent) {
                            finalText = nestedTextContent.text;
                          }
                        }
                      }
                    } catch (e) {
                      // If nested parsing fails, keep the original text
                    }
                    // Unescape newlines and other escaped characters
                    finalText = finalText.replace(/\\n/g, '\n').replace(/\\"/g, '"').replace(/\\\\/g, '\\');
                    newExtracted = finalText;
                  }
                }
              } catch (e) {
                // If JSON parsing fails, try to extract text directly
                newExtracted = toolResultMatch[1];
              }
            }
          }
          
          // Pattern 5: Handle objects that are already parsed (not strings)
          if (!newExtracted && typeof extracted === 'object' && extracted !== null) {
            if (extracted.content && Array.isArray(extracted.content)) {
              const textContent = extracted.content.find(item => item.type === 'text' && item.text);
              if (textContent) {
                newExtracted = textContent.text;
              }
            } else if (extracted.text) {
              newExtracted = extracted.text;
            } else if (extracted.message) {
              newExtracted = extracted.message;
            }
          }
          
          // Pattern 6: Handle raw JSON string without additional wrapping
          if (!newExtracted && typeof extracted === 'string' && extracted.trim().startsWith('{')) {
            try {
              const directJson = JSON.parse(extracted);
              if (directJson.content && Array.isArray(directJson.content)) {
                const textContent = directJson.content.find(item => item.type === 'text' && item.text);
                if (textContent) {
                  newExtracted = textContent.text;
                }
              }
            } catch (e) {
              // Not valid JSON, continue with other patterns
            }
          }
          
          if (newExtracted && newExtracted !== extracted) {
            // Unescape the string content
            extracted = newExtracted
              .replace(/\\n/g, '\n')
              .replace(/\\"/g, '"')
              .replace(/\\'/g, "'")
              .replace(/\\\\/g, '\\')
              .replace(/\\t/g, '\t');
            maxIterations--;
          } else {
            break; // No more extraction possible
          }
        }
        
        // If we successfully extracted content, use it
        if (extracted !== content && extracted.length > 0) {
          displayContent = extracted;
        }
      }
    } catch (e) {
      // Only log if this seems like a parsing error rather than expected non-JSON content
      if (typeof content === 'string' && (content.includes('"content"') || content.includes("'content'"))) {
        console.log('Failed to parse structured message content, using original:', e);
      }
      // Continue with original content
    }
    
    console.log('DEBUG renderMessage final displayContent:', displayContent);
    
    // Check if this is a directory listing and use the DirectoryListing component
    if (isDirectoryListing(displayContent)) {
      return <DirectoryListing textContent={displayContent} />;
    }
    
    // For non-directory content, use the existing rendering logic
    const lines = displayContent.split('\n');
    const renderedLines = [];
    
    lines.forEach((line, index) => {
      if (line.startsWith('**') && line.endsWith('**')) {
        renderedLines.push(<div key={index} className="message-header">{line.slice(2, -2)}</div>);
      } else if (line.startsWith('- ') || line.startsWith('• ')) {
        renderedLines.push(<div key={index} className="message-bullet">• {line.slice(2)}</div>);
      } else if (line.startsWith('```')) {
        renderedLines.push(<div key={index} className="message-code">```</div>);
      } else if (line.trim() === '') {
        renderedLines.push(<br key={index} />);
      } else {
        renderedLines.push(<div key={index} className="message-line">{line}</div>);
      }
    });
    
    return renderedLines;
  };



  return (
    <div className="chat-interface">
      {/* Header */}
      <div className="chat-header">
        <div className="header-left">
          <span className="terminal-icon">⚡</span>
          <h1>AI Multi-Model Developer + Browser Agent</h1>
        </div>
        <div className="header-right">
          {/* Provider Controls */}
          <div className="provider-controls">
            <select 
              value={currentProvider} 
              onChange={(e) => switchProvider(e.target.value)}
              className="provider-select"
              disabled={isTyping}
            >
              {availableProviders.map(provider => (
                <option key={provider} value={provider}>
                  {provider === 'openrouter' ? 'OpenRouter (Horizon Beta)' : 
                   provider.charAt(0).toUpperCase() + provider.slice(1)}
                </option>
              ))}
            </select>
            
            {availableModels.length > 0 && (
              <select 
                value={currentModel} 
                onChange={(e) => switchModel(e.target.value)}
                className="model-select"
                disabled={isTyping}
              >
                <option value="">Default</option>
                {availableModels.map(model => (
                  <option key={model} value={model}>{model}</option>
                ))}
              </select>
            )}
          </div>
          
          {/* Agent Mode Controls */}
          <div className="agent-mode-controls">
            {isUsingAgentSystem ? (
              <>
                <select 
                  value={agentMode} 
                  onChange={(e) => {
                    setAgentMode(e.target.value);
                    if (e.target.value !== 'auto-detect') {
                      setDetectedMode(null); // Clear detection when manually selected
                    }
                  }}
                  className="agent-mode-select"
                  disabled={isTyping}
                  title={agentModeOptions.find(option => option.value === agentMode)?.description}
                >
                  {agentModeOptions.map(option => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
                
                {/* Quality Level Selector - Only show for Coder mode */}
                {agentMode === 'coder' && (
                  <select 
                    value={qualityLevel} 
                    onChange={(e) => setQualityLevel(e.target.value)}
                    className="quality-level-select"
                    disabled={isTyping}
                    title={qualityLevelOptions.find(option => option.value === qualityLevel)?.description}
                  >
                    {qualityLevelOptions.map(option => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                )}
              </>
            ) : (
              // Legacy task mode selector for backward compatibility
              <select 
                value={taskMode} 
                onChange={(e) => setTaskMode(e.target.value)}
                className="task-mode-select"
                disabled={isTyping}
              >
                <option value="auto">[AUTO] Smart Detection</option>
                <option value="architect">[ARCHITECT] System Design</option>
                <option value="coder">[CODER] Code Generation</option>
                <option value="debugger">[DEBUGGER] Error Analysis</option>
                <option value="browser">[BROWSER] Web Automation</option>
                <option value="chat">[CHAT] Conversation Only</option>
              </select>
            )}
          </div>
          
          <div className="connection-indicator">
            <span className={`status-dot ${connected ? 'connected' : connecting ? 'connecting' : 'disconnected'}`}></span>
            {connected ? 'Connected' : connecting ? 'Connecting' : 'Disconnected'}
          </div>
          
          {/* Debug: Output Panel Toggle */}
          <button 
            onClick={() => showOutputPanel ? hideOutputPanel() : showOutputPanelWithContent('generic', 'Test output panel content')}
            className="minimize-btn"
            style={{marginLeft: '0.5rem'}}
            title="Toggle output panel (debug)"
          >
            {showOutputPanel ? '[PANEL]' : '[TASKS]'}
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className={`chat-body ${showOutputPanel ? 'split-view' : 'full-view'}`}>
        
        {/* Left Panel - Chat */}
        <div className="chat-panel">
          <div className="terminal-container">
            <div className="terminal-header">
              <div className="terminal-title">
                <span className="terminal-prompt">$</span>
                AI Multi-Model Terminal
              </div>
              <div className="session-info">
                Session: {sessionId.substring(8, 16)}
              </div>
            </div>
            
            <div 
              className="chat-messages"
              ref={chatMessagesRef}
              onScroll={(e) => {
                const { scrollTop, scrollHeight, clientHeight } = e.target;
                const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
                setShowJumpButton(!isNearBottom && messages.length > 0);
              }}
            >
              {messages.length === 0 && (
                <div className="welcome-message">
                  <span className="prompt">$</span> Welcome to AI Multi-Model Developer with Browser Agent
                  <br />
                  <span className="prompt">$</span> ✨ Multi-provider AI chat with real-time streaming
                  <br />
                  <span className="prompt">$</span> Try: "Create a todo app" or "Help me debug this code"
                  <br />
                  <span className="prompt">$</span> 🔴 Agent mode available for complex tasks!
                </div>
              )}
              
              {messages.map((msg, index) => (
                <div key={msg.id || index} className="message-group">
                  {msg.type === 'user' && (
                    <div className="user-message">
                      <span className="prompt user-prompt">user@terminal:~$</span>
                      <span className="message-content">{msg.content}</span>
                      <span className="timestamp">
                        {formatTimestamp(msg.timestamp)}
                      </span>
                      {/* Agent mode badges */}
                      {isUsingAgentSystem ? (
                        <>
                          {msg.actualMode === 'architect' && <span className="agent-badge architect-badge">🏗️</span>}
                          {msg.actualMode === 'coder' && <span className="agent-badge coder-badge">👨‍💻</span>}
                          {msg.actualMode === 'debugger' && <span className="agent-badge debugger-badge">🐛</span>}
                          {msg.actualMode === 'browser' && <span className="agent-badge browser-badge">🌐</span>}
                          {msg.actualMode === 'chat' && <span className="agent-badge chat-badge">[CHAT]</span>}
                          {msg.detectedMode && msg.mode === 'auto-detect' && (
                            <span className="detected-badge" title={`Auto-detected: ${msg.detectedMode}`}>🎯</span>
                          )}
                          {msg.qualityLevel && msg.actualMode === 'coder' && (
                            <span className="quality-badge" title={`Quality: ${msg.qualityLevel}`}>
                              {msg.qualityLevel === 'draft' ? '📝' : 
                               msg.qualityLevel === 'review' ? '👀' : 
                               msg.qualityLevel === 'production' ? '🚀' : '🏢'}
                            </span>
                          )}
                        </>
                      ) : (
                        // Legacy badges
                        <>
                          {msg.actualMode === 'automated' && <span className="browser-badge">[BROWSER]</span>}
                          {msg.actualMode === 'chat' && <span className="chat-badge">[CHAT]</span>}
                          {msg.mode === 'auto' && <span className="auto-badge">[AUTO]</span>}
                        </>
                      )}
                    </div>
                  )}
                  
                  {(msg.type === 'assistant' || msg.type === 'system' || msg.type === 'agent') && (
                    <div className="ai-response">
                      <span className="prompt ai-prompt">
                        {msg.type === 'system' ? 'system@ai:~$' : 
                         msg.type === 'agent' ? 'agent@ai:~$' : 'ai@developer:~$'}
                      </span>
                      <div className="message-content enhanced">
                        {renderMessage(msg.content)}
                      </div>
                      <div className="response-meta">
                        <span className="provider-badge">{msg.provider || currentProvider}</span>
                        {msg.model && <span className="model-badge">{msg.model}</span>}
                      </div>
                    </div>
                  )}
                </div>
              ))}
              
              {isTyping && (
                <div className="loading-message">
                  <span className="prompt ai-prompt">ai@developer:~$</span>
                  <span className="loading-dots">Processing your request with real-time execution</span>
                </div>
              )}

              <div ref={messagesEndRef} />
              
              {/* Jump to bottom button */}
              {showJumpButton && (
                <button 
                  onClick={jumpToBottom}
                  className="jump-bottom-btn"
                  title="Jump to bottom"
                >
                  ↓ Bottom
                </button>
              )}
            </div>
            
            <div className="terminal-input">
              <span className="input-prompt">user@terminal:~$</span>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder={
                  isUsingAgentSystem ? (
                    agentMode === 'auto-detect' ? "Ask anything - I'll automatically detect the best agent for your task..." :
                    agentMode === 'architect' ? "Describe your system design or architecture needs..." :
                    agentMode === 'coder' ? "Describe the code you want me to create or modify..." :
                    agentMode === 'debugger' ? "Describe the error or issue you need help debugging..." :
                    agentMode === 'browser' ? "Describe a web automation task (e.g., 'go to google.com and search for...')" :
                    "Ask me anything about development, coding, or general questions..."
                  ) : (
                    taskMode === 'auto' ? "Ask anything - I'll automatically detect if you need browser automation..." :
                    taskMode === 'chat' ? "Ask me anything about development, coding, or general questions..." :
                    "Describe a task for browser automation (e.g., 'go to google.com and search for...')"
                  )
                }
                disabled={isTyping || !connected}
                className="terminal-text-input"
              />
              <label style={{display: 'flex', alignItems: 'center', gap: '0.3rem', fontSize: '0.75rem', color: '#8b949e'}}>
                <input
                  type="checkbox"
                  checked={useAgents}
                  onChange={(e) => setUseAgents(e.target.checked)}
                  disabled={!connected}
                />
                Agents
              </label>
              {canStop && (
                <button 
                  onClick={stopChat} 
                  className="stop-button"
                  title="Stop AI processing"
                >
                  ⏹
                </button>
              )}
              <button 
                onClick={sendMessage} 
                disabled={isTyping || !input?.trim() || !connected}
                className="send-button"
              >
                ▶
              </button>
            </div>
          </div>
        </div>

        {/* Right Panel - Output */}
        {showOutputPanel && (
          <div className="output-panel">
            <div className="output-view">
              <div className="output-header">
                <div className="output-title">
                  <span className="terminal-icon">
                {outputType === 'screenshot' ? '[SCREEN]' :
                 outputType === 'code' ? '💻' :
                 outputType === 'architect' ? '🏗️' :
                 outputType === 'debugger' ? '🐛' :
                 outputType === 'file' ? '📄' : '📋'}
              </span>
                  {outputType === 'screenshot' && 'Browser View'}
                  {outputType === 'code' && 'Code Execution'}
                  {outputType === 'file' && 'File Output'}
                  {outputType === 'architect' && 'System Design'}
                  {outputType === 'debugger' && 'Debug Analysis'}
                  {outputType === 'generic' && 'Task Progress'}
                  {outputType === 'placeholder' && 'Output'}
                </div>
                <div className="output-controls-right">
                  <button 
                    onClick={copyOutputContent}
                    className="copy-btn"
                    title="Copy output content"
                    disabled={!outputContent}
                  >
                    📋
                  </button>
                  <button 
                    onClick={clearChat}
                    className="clear-btn"
                    title="Clear chat history"
                  >
                    🗑️
                  </button>
                  <button 
                    onClick={hideOutputPanel}
                    className="minimize-btn"
                    title="Hide output panel"
                  >
                    ✕
                  </button>
                </div>
              </div>
              
              <div className="output-content">
                {outputType === 'placeholder' && (
                  <div className="output-placeholder">
                    <div className="placeholder-icon">📋</div>
                    <div className="placeholder-text">
                      Output will appear here when AI performs coding tasks or browser automation.
                    </div>
                  </div>
                )}
                
                {outputType === 'screenshot' && outputContent && (
                  <img 
                    src={`data:image/png;base64,${outputContent}`}
                    alt="Browser Screenshot"
                    className="browser-screenshot"
                  />
                )}
                
                {outputType === 'code' && outputContent && (
                  <div className="code-output">
                    {outputContent.quality_level && (
                      <div className="code-quality-indicator">
                        <span className={`quality-indicator ${outputContent.quality_level}`}>
                          Quality: {outputContent.quality_level.charAt(0).toUpperCase() + outputContent.quality_level.slice(1)}
                        </span>
                        {outputContent.iteration && (
                          <span className="iteration-indicator">
                            Iteration: {outputContent.iteration}
                          </span>
                        )}
                      </div>
                    )}
                    {outputContent.code && (
                      <div className={`code-block ${outputContent.status || 'running'}`}>
                        <strong>Code:</strong>
                        <br />
                        {outputContent.code}
                      </div>
                    )}
                    {outputContent.result && (
                      <div className={`code-block ${outputContent.status || 'success'}`}>
                        <strong>Output:</strong>
                        <br />
                        {outputContent.result}
                      </div>
                    )}
                    {outputContent.improvements && (
                      <div className="code-improvements">
                        <strong>Improvements Made:</strong>
                        <br />
                        {outputContent.improvements}
                      </div>
                    )}
                  </div>
                )}
                
                {outputType === 'file' && outputContent && (
                  <div className="file-output">
                    <div className="file-header">
                      <div className="file-name">{outputContent.name || 'File'}</div>
                      <div className="file-size">{outputContent.size || 'Unknown size'}</div>
                    </div>
                    <div className="file-content">
                      {outputContent.content}
                    </div>
                  </div>
                )}
                
                {outputType === 'generic' && outputContent && (
                  <div className="generic-output">
                    <pre>{typeof outputContent === 'string' ? outputContent.replace(/\\n/g, '\n') : outputContent}</pre>
                  </div>
                )}
                
                {outputType === 'architect' && outputContent && (
                  <div className="architect-output">
                    <div className="design-content">
                      {typeof outputContent === 'string' ? (
                        <pre>{outputContent}</pre>
                      ) : (
                        <>
                          {outputContent.diagram && (
                            <div className="design-diagram">
                              <h4>System Diagram</h4>
                              <pre>{outputContent.diagram}</pre>
                            </div>
                          )}
                          {outputContent.analysis && (
                            <div className="design-analysis">
                              <h4>Analysis</h4>
                              <pre>{outputContent.analysis}</pre>
                            </div>
                          )}
                          {outputContent.recommendations && (
                            <div className="design-recommendations">
                              <h4>Recommendations</h4>
                              <pre>{outputContent.recommendations}</pre>
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  </div>
                )}
                
                {outputType === 'debugger' && outputContent && (
                  <div className="debugger-output">
                    <div className="debug-content">
                      {typeof outputContent === 'string' ? (
                        <pre>{outputContent}</pre>
                      ) : (
                        <>
                          {outputContent.error_analysis && (
                            <div className="error-analysis">
                              <h4>Error Analysis</h4>
                              <pre>{outputContent.error_analysis}</pre>
                            </div>
                          )}
                          {outputContent.debugging_steps && (
                            <div className="debugging-steps">
                              <h4>Debugging Steps</h4>
                              <pre>{outputContent.debugging_steps}</pre>
                            </div>
                          )}
                          {outputContent.solution && (
                            <div className="solution">
                              <h4>Proposed Solution</h4>
                              <pre>{outputContent.solution}</pre>
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default StreamingChat;