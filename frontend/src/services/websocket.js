// WebSocket service for real-time streaming chat
const WS_BASE_URL = 'ws://localhost:8000';

class WebSocketService {
  constructor() {
    this.ws = null;
    this.sessionId = null;
    this.isConnected = false;
    this.isConnecting = false; // Add connection state flag
    this.messageHandlers = new Set();
    this.errorHandlers = new Set();
    this.connectionHandlers = new Set();
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000; // Start with 1 second
    this.connectionPromise = null; // Track ongoing connection attempts
  }

  // Connect to WebSocket
  connect(sessionId) {
    // If already connected to the same session, return existing connection
    if (this.ws && this.ws.readyState === WebSocket.OPEN && this.sessionId === sessionId) {
      console.log('WebSocket already connected to session:', sessionId);
      return Promise.resolve();
    }

    // If already connecting to the same session, return the existing promise
    if (this.isConnecting && this.sessionId === sessionId && this.connectionPromise) {
      console.log('WebSocket connection already in progress for session:', sessionId);
      return this.connectionPromise;
    }

    // Close existing connection if any
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }

    this.isConnecting = true;
    this.sessionId = sessionId;
    const wsUrl = `${WS_BASE_URL}/ws/streaming/${sessionId}`;
    console.log('Connecting to WebSocket:', wsUrl);

    this.connectionPromise = new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(wsUrl);

        // Set a connection timeout
        const connectionTimeout = setTimeout(() => {
          if (this.ws && this.ws.readyState !== WebSocket.OPEN) {
            console.error('WebSocket connection timeout');
            this.isConnecting = false;
            this.connectionPromise = null;
            this.ws.close();
            reject(new Error('WebSocket connection timeout'));
          }
        }, 10000); // 10 second timeout

        this.ws.onopen = () => {
          clearTimeout(connectionTimeout);
          console.log('WebSocket connected to:', wsUrl);
          this.isConnected = true;
          this.isConnecting = false;
          this.connectionPromise = null;
          this.reconnectAttempts = 0;
          this.reconnectDelay = 1000;

          // Notify connection handlers
          this.connectionHandlers.forEach(handler => {
            try {
              handler({ type: 'connected', sessionId });
            } catch (error) {
              console.error('Connection handler error:', error);
            }
          });

          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            console.log('WebSocket message received:', data);
            
            // Notify message handlers
            this.messageHandlers.forEach(handler => {
              try {
                handler(data);
              } catch (error) {
                console.error('Message handler error:', error);
              }
            });
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error);
          }
        };

        this.ws.onerror = (error) => {
          clearTimeout(connectionTimeout);
          console.error('WebSocket error:', error);
          this.isConnected = false;
          this.isConnecting = false;
          this.connectionPromise = null;

          // Notify error handlers
          this.errorHandlers.forEach(handler => {
            try {
              handler({ type: 'error', error });
            } catch (handlerError) {
              console.error('Error handler error:', handlerError);
            }
          });

          reject(error);
        };

        this.ws.onclose = (event) => {
          console.log('WebSocket closed:', event.code, event.reason);
          this.isConnected = false;
          this.isConnecting = false;
          this.connectionPromise = null;

          // Notify connection handlers
          this.connectionHandlers.forEach(handler => {
            try {
              handler({ type: 'disconnected', code: event.code, reason: event.reason });
            } catch (error) {
              console.error('Connection handler error:', error);
            }
          });

          // Don't auto-reconnect for now to prevent connection storms
          // Let the component handle reconnection manually if needed
          console.log('WebSocket closed, not auto-reconnecting to prevent connection storms');
        };

      } catch (error) {
        console.error('Failed to create WebSocket:', error);
        this.isConnecting = false;
        this.connectionPromise = null;
        reject(error);
      }
    });

    return this.connectionPromise;
  }

  // Attempt to reconnect
  attemptReconnect() {
    this.reconnectAttempts++;
    console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
    
    setTimeout(() => {
      if (this.sessionId) {
        this.connect(this.sessionId).catch(error => {
          console.error('Reconnection failed:', error);
        });
      }
    }, this.reconnectDelay);
    
    // Exponential backoff
    this.reconnectDelay = Math.min(this.reconnectDelay * 2, 30000); // Max 30 seconds
  }

  // Send message
  sendMessage(message, messageType = 'chat_message', provider = 'openrouter', useAgents = true, model = null) {
    if (!this.isConnected || !this.ws) {
      console.error('WebSocket not connected');
      return false;
    }

    try {
      const payload = {
        type: messageType,
        content: message,
        provider: provider || 'openrouter',
        use_agents: useAgents,
        model: model || 'openrouter/horizon-beta',
        timestamp: new Date().toISOString(),
      };

      this.ws.send(JSON.stringify(payload));
      console.log('Message sent:', payload);
      return true;
    } catch (error) {
      console.error('Failed to send message:', error);
      return false;
    }
  }

  // Disconnect
  disconnect() {
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
    }
    this.isConnected = false;
    this.isConnecting = false;
    this.connectionPromise = null;
    this.sessionId = null;
  }

  // Event handlers
  onMessage(handler) {
    this.messageHandlers.add(handler);
    return () => this.messageHandlers.delete(handler);
  }

  onError(handler) {
    this.errorHandlers.add(handler);
    return () => this.errorHandlers.delete(handler);
  }

  onConnection(handler) {
    this.connectionHandlers.add(handler);
    return () => this.connectionHandlers.delete(handler);
  }

  // Remove event handlers
  offMessage(handler) {
    this.messageHandlers.delete(handler);
  }

  offError(handler) {
    this.errorHandlers.delete(handler);
  }

  offConnection(handler) {
    this.connectionHandlers.delete(handler);
  }

  // Get connection status
  getStatus() {
    return {
      isConnected: this.isConnected,
      sessionId: this.sessionId,
      readyState: this.ws ? this.ws.readyState : WebSocket.CLOSED,
      reconnectAttempts: this.reconnectAttempts,
    };
  }
}

// Create and export a singleton instance
const websocketService = new WebSocketService();
export default websocketService;
