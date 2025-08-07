import { useState, useEffect, useRef } from 'react';
import websocketService from '../services/websocket';

const ChatInterface = ({ sessionId, selectedModel, onMessageSent, onResponseReceived }) => {
  const [messages, setMessages] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [notification, setNotification] = useState(null);
  const [showScrollButton, setShowScrollButton] = useState(false);
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);

  // Scroll to bottom when new messages arrive
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const showNotification = (message, type = 'info') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const handleScroll = () => {
    if (messagesContainerRef.current) {
      const { scrollTop, scrollHeight, clientHeight } = messagesContainerRef.current;
      const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
      setShowScrollButton(!isNearBottom);
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const container = messagesContainerRef.current;
    if (container) {
      container.addEventListener('scroll', handleScroll);
      return () => container.removeEventListener('scroll', handleScroll);
    }
  }, []);

  // Initialize WebSocket connection
  useEffect(() => {
    if (!sessionId) return;

    // Set up message handler
    const unsubscribeMessage = websocketService.onMessage((data) => {
      
      switch (data.type) {
        case 'ai_response':
        case 'agent_response':
        case 'response':
          // Removed console.log for performance
          setMessages(prev => [...prev, {
            id: Date.now(),
            type: 'assistant',
            content: data.message || data.content || data.response,
            timestamp: new Date(),
            metadata: data.metadata || {}
          }]);
          setIsTyping(false);
          if (onResponseReceived) onResponseReceived(data);
          break;

        case 'message_start':
          console.log('ChatInterface: Processing message_start');
          setIsTyping(true);
          break;

        case 'ai_response_chunk':
        case 'streaming_chunk':
        case 'chunk':
        case 'message_chunk':
          const chunkContent = data.data?.chunk || data.chunk || data.content || data.token || '';
          // Handle streaming responses
          setMessages(prev => {
            const lastMessage = prev[prev.length - 1];
            if (lastMessage && lastMessage.type === 'assistant' && lastMessage.streaming) {
              // Update the last streaming message
              return prev.map((msg, index) =>
                index === prev.length - 1
                  ? { ...msg, content: msg.content + chunkContent }
                  : msg
              );
            } else {
              // Create new streaming message
              return [...prev, {
                id: data.data?.id || Date.now(),
                type: 'assistant',
                content: chunkContent,
                timestamp: new Date(),
                streaming: true,
                metadata: data.metadata || {}
              }];
            }
          });
          break;

        case 'ai_response_complete':
        case 'streaming_complete':
        case 'complete':
        case 'message_complete':
          console.log('ChatInterface: Processing message_complete');
          // Mark streaming as complete and update final content
          const finalContent = data.data?.content || data.content || '';
          setMessages(prev => prev.map((msg, index) => 
            index === prev.length - 1 && msg.type === 'assistant'
              ? { ...msg, streaming: false, content: finalContent }
              : { ...msg, streaming: false }
          ));
          setIsTyping(false);
          if (onResponseReceived) onResponseReceived(data);
          break;

        case 'typing_start':
        case 'thinking':
          setIsTyping(true);
          break;

        case 'typing_stop':
        case 'ready':
          setIsTyping(false);
          break;

        case 'message':
          // Handle regular message type
          console.log('ChatInterface: Processing message:', data.data);
          if (data.data && data.data.type === 'user') {
            // Skip user messages as they are added optimistically in sendMessage
            // This prevents duplicate messages when the server echoes back user messages
            console.log('ChatInterface: Skipping user message echo to prevent duplication');
          } else if (data.data && data.data.type === 'assistant') {
            // Assistant message
            setMessages(prev => [...prev, {
              id: data.data.id || Date.now(),
              type: 'assistant',
              content: data.data.content,
              timestamp: new Date(),
              metadata: data.data.metadata || {}
            }]);
          }
          break;

        case 'error':
          setMessages(prev => [...prev, {
            id: Date.now(),
            type: 'error',
            content: data.message || data.error || 'An error occurred',
            timestamp: new Date()
          }]);
          setIsTyping(false);
          break;

        case 'pong':
          // Handle ping/pong for connection health
          console.log('Received pong:', data.timestamp);
          break;

        case 'system':
        case 'welcome':
          // Handle system/welcome messages (usually connection confirmations)
          console.log('ChatInterface: System message received:', data.message || data.content);
          // Optionally add system messages to chat or just log them
          break;

        case 'agent_update':
          // Handle agent system updates
          console.log('ChatInterface: Agent update received:', data.data);
          if (data.data && data.data.type) {
            setMessages(prev => [...prev, {
              id: Date.now(),
              type: 'agent',
              content: `[AGENT] ${data.data.type}: ${JSON.stringify(data.data, null, 2)}`,
              timestamp: new Date(),
              metadata: data.data
            }]);
          }
          break;

        case 'agent_error':
          // Handle agent system errors
          console.log('ChatInterface: Agent error received:', data.error);
          setMessages(prev => [...prev, {
            id: Date.now(),
            type: 'error',
            content: `[AGENT ERROR] ${data.error}`,
            timestamp: new Date()
          }]);
          setIsTyping(false);
          break;

        case 'agent_processing_complete':
          // Handle agent processing completion
          console.log('ChatInterface: Agent processing complete:', data.message);
          setIsTyping(false);
          break;

        case 'agent_processing_start':
          console.log(`ChatInterface: Agent processing started`, data);
          // Add a processing indicator message
          setMessages(prevMessages => [...prevMessages, {
            id: Date.now(),
            type: 'system',
            message: data.message || 'AI agent is processing your request...',
            timestamp: data.timestamp || new Date().toISOString()
          }]);
          break;

        case 'task_plan_created':
        case 'step_started':
        case 'step_update':
        case 'step_completed':
          console.log(`ChatInterface: Multi-agent message: ${data.type}`, data);
          break;

        default:
          console.log('ChatInterface: Unhandled message type:', data.type, data);
          break;
      }
    });

    // Set up connection handler
    const unsubscribeConnection = websocketService.onConnection((event) => {
      console.log('ChatInterface: Connection event received:', event);
      if (event.type === 'connected') {
        setIsConnected(true);
        setConnectionStatus('connected');
        console.log('ChatInterface: Connection status set to connected');
      } else if (event.type === 'disconnected') {
        setIsConnected(false);
        setConnectionStatus('disconnected');
        console.log('ChatInterface: Connection status set to disconnected');
      }
    });

    // Set up error handler
    const unsubscribeError = websocketService.onError((event) => {
      console.error('WebSocket error:', event);
      setConnectionStatus('error');
      setIsConnected(false);
    });

    // Now connect after all handlers are set up
    const connectWebSocket = async () => {
      try {
        console.log('ChatInterface: Attempting to connect WebSocket for session:', sessionId);
        setConnectionStatus('connecting');
        await websocketService.connect(sessionId);
        console.log('ChatInterface: WebSocket connect call completed');
        // Connection status will be set by the connection event handler
      } catch (error) {
        console.error('ChatInterface: Failed to connect WebSocket:', error);
        setConnectionStatus('error');
        setIsConnected(false);
      }
    };

    // Debounce connection attempts to prevent rapid reconnections
    const timeoutId = setTimeout(() => {
      connectWebSocket();
    }, 100); // 100ms debounce

    // Cleanup on unmount
    return () => {
      clearTimeout(timeoutId);
      unsubscribeMessage();
      unsubscribeConnection();
      unsubscribeError();
      // Don't disconnect here as it might be used by other components
    };  }, [sessionId, onResponseReceived]);

  // Copy to clipboard function
  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text).then(() => {
      showNotification('Copied to clipboard', 'success');
    }).catch(() => {
      showNotification('Failed to copy to clipboard', 'error');
    });
  };

  // Send message function
  const sendMessage = async (message, messageType = 'chat_message', provider = 'openrouter', model = null) => {
    if (!message.trim()) return false;
    
    if (!isConnected) {
      showNotification('Not connected to server. Please check your connection.', 'error');
      return false;
    }

    try {
      // Use the selectedModel prop if no model is explicitly provided
      const modelToUse = model || selectedModel || 'openrouter/horizon-beta';

      // Add user message to chat
      const userMessage = {
        id: Date.now(),
        type: 'user',
        content: message,
        timestamp: new Date()
      };

      setMessages(prev => [...prev, userMessage]);
      setIsTyping(true);

      // Send via WebSocket
      const sent = websocketService.sendMessage(message, messageType, provider, true, modelToUse);

      if (sent) {
        showNotification('Message sent successfully', 'success');
        if (onMessageSent) {
          onMessageSent(message);
        }
      } else {
        showNotification('Failed to send message. Please try again.', 'error');
      }

      return sent;
    } catch (error) {
      showNotification('Failed to send message. Please try again.', 'error');
      return false;
    }
  };

  // Clear chat
  const clearChat = () => {
    setMessages([]);
  };

  // Get connection status indicator
  const getConnectionStatusColor = () => {
    switch (connectionStatus) {
      case 'connected': return 'bg-green-400';
      case 'connecting': return 'bg-yellow-400';
      case 'error': return 'bg-red-400';
      default: return 'bg-gray-400';
    }
  };

  return {
    messages,
    isConnected,
    isTyping,
    connectionStatus,
    sendMessage,
    clearChat,
    getConnectionStatusColor,
    messagesEndRef,
    messagesContainerRef,
    notification,
    showScrollButton,
    scrollToBottom,
    copyToClipboard
  };
};

export default ChatInterface;
