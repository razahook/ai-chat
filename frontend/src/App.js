import React, { useState, useEffect, useRef, useCallback } from 'react';
import ChatInterface from './components/ChatInterface';
import FileBrowser from './components/FileBrowser';
import apiService from './services/api';

// --- Message Processing Function ---
const processMessageContent = (content) => {
  if (!content) return content;
  
  let displayContent = content;
  
  try {
    // Handle **Tool Result:** format with nested escaped JSON
    if (typeof content === 'string' && content.includes('Tool Result:')) {
      const toolResultMatch = content.match(/\*\*Tool Result:\*\*\s*\n(.+)/s);
      if (toolResultMatch) {
        try {
          let pythonDict = toolResultMatch[1].trim();
          
          // Use Function constructor as a safer eval alternative for parsing Python-like syntax
          let parsedData;
          try {
            // Replace Python dict syntax with proper JSON
            let jsonStr = pythonDict
              .replace(/'/g, '"')  // Convert single quotes to double quotes
              .replace(/True/g, 'true')  // Convert Python boolean
              .replace(/False/g, 'false')  // Convert Python boolean
              .replace(/None/g, 'null');  // Convert Python None
            
            // Try to fix nested quotes by escaping them properly
            // This is a complex nested structure, so let's try a simpler approach
            parsedData = JSON.parse(jsonStr);
          } catch (e1) {
            // If JSON parsing fails, try to extract the text content directly with regex
            const textMatch = pythonDict.match(/'text':\s*'([^']+(?:\\'[^']*)*?)'/);
            if (textMatch) {
              const extractedText = textMatch[1];
              // Try to parse this as JSON if it looks like JSON
              if (extractedText.includes('"content"')) {
                try {
                  const nestedJson = JSON.parse(extractedText);
                  if (nestedJson.content && Array.isArray(nestedJson.content)) {
                    const nestedTextContent = nestedJson.content.find(item => item.type === 'text' && item.text);
                    if (nestedTextContent) {
                      let finalText = nestedTextContent.text.replace(/\\n/g, '\n').replace(/\\"/g, '"').replace(/\\\\/g, '\\');
                      displayContent = finalText;
                      return displayContent;
                    }
                  }
                } catch (e2) {
                  // Nested JSON parsing failed, continue with text as-is
                }
              }
              // If it's not JSON, use the text as-is
              let finalText = extractedText.replace(/\\n/g, '\n').replace(/\\"/g, '"').replace(/\\\\/g, '\\');
              displayContent = finalText;
              return displayContent;
            }
            throw e1; // Re-throw original error if regex extraction fails
          }
          
          if (parsedData.content && Array.isArray(parsedData.content)) {
            const textContent = parsedData.content.find(item => item.type === 'text' && item.text);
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
              displayContent = finalText;
            }
          }
        } catch (e) {
          // If parsing fails, keep original content
        }
      }
    }
  } catch (error) {
    // If any error occurs, return original content
  }
  
  return displayContent;
};

// --- Helper Components ---

const Tooltip = ({ text, children }) => {
  return (
    <div className="relative group flex items-center">
      {children}
      <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-max px-2 py-1 bg-gray-900 text-white text-xs rounded-md opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none">
        {text}
      </div>
    </div>
  );
};


// --- SVG Icon Components ---

const SearchIcon = (props) => (
  <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5 text-gray-400"} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
  </svg>
);

const PlusIcon = (props) => (
  <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
  </svg>
);

const BellIcon = (props) => (
  <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-6 w-6"} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6 6 0 10-12 0v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
  </svg>
);

const UserCircleIcon = (props) => (
  <svg xmlns="http://www.w3.org/2000/svg" className={props.className} fill="currentColor" viewBox="0 0 24 24">
    <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-6-3a2 2 0 11-4 0 2 2 0 014 0zm-2 4a5 5 0 00-4.546 2.916A5.986 5.986 0 0010 17a5.986 5.986 0 004.546-2.084A5 5 0 0012 11z" clipRule="evenodd" />
  </svg>
);

const PaperclipIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" /></svg>
);

const WandIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
);

const CommentIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" /></svg>
);



const ImageIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
);

const SlidesIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>
);

const WebpageIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9V3m0 18a9 9 0 009-9M3 12a9 9 0 019-9m-9 9h18" /></svg>
);

const SpreadsheetIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2M5 3a2 2 0 00-2 2v1h16V5a2 2 0 00-2-2H5zM17 3H5a2 2 0 00-2 2v1h16V5a2 2 0 00-2-2zM9 11h6m-3-3v6" /></svg>
);

const VisualizationIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z" /></svg>
);

const MoreIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 12h.01M12 12h.01M19 12h.01M6 12a1 1 0 11-2 0 1 1 0 012 0zm7 0a1 1 0 11-2 0 1 1 0 012 0zm7 0a1 1 0 11-2 0 1 1 0 012 0z" /></svg>
);

const ArrowUpIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-4 w-4"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 10l7-7m0 0l7 7m-7-7v18" /></svg>
);

const HomeIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-6 w-6"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" /></svg>
);

const ShareIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-6 w-6"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8.684 13.342A6 6 0 018 12a6 6 0 01.684-1.342m5.632 2.684A6 6 0 0116 12a6 6 0 01-.684-1.342m-5.632 2.684l5.632-2.684" /></svg>
);

const BoxIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-6 w-6"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" /></svg>
);

const ChevronRightIcon = (props) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-5 w-5"} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7" /></svg>
);

const MenuIcon = (props) => (
  <svg xmlns="http://www.w3.org/2000/svg" className={props.className || "h-6 w-6"} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
  </svg>
);

// --- Main App Component ---
export default function App() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [shareText, setShareText] = useState("Share Petra with a friend");
  const [greeting, setGreeting] = useState("Hello");
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const [selectedModel, setSelectedModel] = useState('gpt-4o');
  const [isFileBrowserOpen, setIsFileBrowserOpen] = useState(false);
  const mainTextareaRef = useRef(null);

  // Memoize callback functions to prevent unnecessary re-renders
  const onMessageSent = useCallback((message) => {
    console.log('Message sent:', message);
    setCurrentMessage('');
    setIsLoading(true);
  }, []);

  const onResponseReceived = useCallback((response) => {
    console.log('Response received:', response);
    setIsLoading(false);
  }, []);

  // Initialize chat interface
  const chatInterface = ChatInterface({
    sessionId,
    selectedModel,
    onMessageSent,
    onResponseReceived
  });



  // QoL: Auto-focus on the main textarea on load
  useEffect(() => {
    mainTextareaRef.current?.focus();
  }, []);

  // Check system status on load
  useEffect(() => {
    const checkSystemStatus = async () => {
      try {
        const health = await apiService.healthCheck();
        setSystemStatus(health);
        console.log('System status:', health);
      } catch (error) {
        console.error('Failed to check system status:', error);
        setSystemStatus({ status: 'error', message: 'Backend unavailable' });
      }
    };

    checkSystemStatus();
  }, []);

  // QoL: Dynamic Greeting based on time of day
  useEffect(() => {
    const hour = new Date().getHours();
    if (hour < 12) {
      setGreeting("Good morning");
    } else if (hour < 18) {
      setGreeting("Good afternoon");
    } else {
      setGreeting("Good evening");
    }
  }, []);

  // QoL: Keyboard shortcut to toggle sidebar
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.ctrlKey && event.key === 'b') {
        event.preventDefault();
        setIsSidebarOpen(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  // QoL: "Copied!" feedback for share button
  const handleShareClick = () => {
    // In a real app, you'd copy a link to the clipboard here.
    // e.g., navigator.clipboard.writeText('https://petra.app/share');
    setShareText("Copied!");
    setTimeout(() => {
      setShareText("Share Petra with a friend");
    }, 2000);
  };

  // Handle message sending
  const handleSendMessage = async () => {
    if (!currentMessage.trim() || isLoading) return;

    const success = await chatInterface.sendMessage(currentMessage);
    if (!success) {
      console.error('Failed to send message');
      setIsLoading(false);
    }
  };

  // Handle Enter key press
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  // Handle feature button clicks
  const handleFeatureClick = async (feature) => {
    let message = '';
    switch (feature) {
      case 'image':
        message = 'Generate an image for me';
        break;
      case 'slides':
        message = 'Create a presentation/slides';
        break;
      case 'webpage':
        message = 'Create a webpage';
        break;
      case 'spreadsheet':
        message = 'Create a spreadsheet';
        break;
      case 'visualization':
        message = 'Create a data visualization';
        break;
      default:
        message = `Help me with ${feature}`;
    }

    setCurrentMessage(message);
    await chatInterface.sendMessage(message);
  };

  return (
    <div className="flex h-screen bg-[#121212] text-gray-300 font-sans antialiased overflow-hidden">

      {/* Sidebar */}
      <aside className={`bg-[#1C1C1C] flex flex-col p-4 border-r border-gray-800/50 shrink-0 transition-all duration-300 ease-in-out ${isSidebarOpen ? 'w-72' : 'w-0 -translate-x-72 p-0 border-none'}`}>
        <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 2L2 7V17L12 22L22 17V7L12 2Z" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    <path d="M2 7L12 12L22 7" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    <path d="M12 22V12" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
                <h1 className="text-xl font-bold text-white">petra</h1>
            </div>
            <SearchIcon className="h-5 w-5 text-gray-500" />
        </div>

        <button className="flex items-center justify-between w-full bg-gray-800 hover:bg-gray-700 text-white font-semibold py-2 px-4 rounded-lg mb-4 text-sm transition-colors">
          <div className="flex items-center gap-2">
            <PlusIcon />
            New task
          </div>
          <kbd className="px-2 py-1 text-xs font-sans font-semibold text-gray-400 bg-gray-900 border border-gray-700 rounded-md">Ctrl K</kbd>
        </button>

        <nav className="flex space-x-2 mb-6">
          <button className="bg-gray-700 text-white px-4 py-1.5 rounded-md text-sm font-medium">All</button>
          <button className="text-gray-400 hover:bg-gray-800 hover:text-white px-4 py-1.5 rounded-md text-sm font-medium transition-colors">Favorites</button>
          <button className="text-gray-400 hover:bg-gray-800 hover:text-white px-4 py-1.5 rounded-md text-sm font-medium transition-colors">Scheduled</button>
        </nav>

        <div className="flex-grow overflow-y-auto -mr-2 pr-2">
            <div className="flex items-start p-2 rounded-lg hover:bg-gray-800/50 cursor-pointer transition-colors">
                <WebpageIcon className="h-5 w-5 text-gray-500 mt-0.5" />
                <div className="ml-3">
                    <p className="text-sm font-medium text-gray-200 truncate">Creating a Frontend-Only Site ...</p>
                    <p className="text-xs text-gray-500 truncate">You don't have enough credits to c...</p>
                </div>
            </div>
             <div className="flex items-start p-2 rounded-lg hover:bg-gray-800/50 cursor-pointer mt-2 transition-colors">
                <WebpageIcon className="h-5 w-5 text-gray-500 mt-0.5" />
                <div className="ml-3">
                    <p className="text-sm font-medium text-gray-200 truncate">How to Host a Leaderboard ...</p>
                    <p className="text-xs text-gray-500 truncate">You don't have enough credits to c...</p>
                </div>
            </div>
        </div>

        <div className="mt-auto pt-4">
            <div onClick={handleShareClick} className="bg-[#282828] p-4 rounded-lg mb-4 relative hover:bg-gray-700/50 cursor-pointer transition-colors">
                <p className="text-white font-semibold text-sm">{shareText}</p>
                <p className="text-gray-400 text-xs mt-1">Get 500 credits each</p>
                <ChevronRightIcon className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 h-5 w-5" />
            </div>
            <div className="flex justify-around items-center text-gray-500">
                <Tooltip text="Home"><HomeIcon className="h-6 w-6 hover:text-white cursor-pointer transition-colors"/></Tooltip>
                <Tooltip text="Archive"><BoxIcon className="h-6 w-6 hover:text-white cursor-pointer transition-colors"/></Tooltip>
                <Tooltip text="Integrations"><ShareIcon className="h-6 w-6 hover:text-white cursor-pointer transition-colors"/></Tooltip>
            </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col">
        <header className="flex items-center justify-between p-4 h-16 border-b border-gray-800/50 shrink-0">
          <div className="flex items-center space-x-4">
            <Tooltip text="Toggle Sidebar (Ctrl+B)">
              <button
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                className="text-gray-400 hover:text-white transition-colors p-1 -ml-1"
                aria-label="Toggle sidebar"
              >
                <MenuIcon className="h-6 w-6" />
              </button>
            </Tooltip>
            <button 
              className="text-gray-400 hover:text-white transition-colors px-3 py-1 rounded-lg border border-gray-700 text-sm hover:bg-gray-700"
              onClick={() => setIsFileBrowserOpen(true)}
              title="Browse Workspace Files"
            >
              📁 Files
            </button>
          </div>
          <div className="flex items-center space-x-4">
            {/* Model Selection */}
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="bg-gray-800 text-white px-3 py-1 rounded-lg border border-gray-700 text-sm hover:bg-gray-700 transition-colors"
            >
              {/* OpenAI Models */}
              <optgroup label="OpenAI">
                <option value="gpt-4o">GPT-4o</option>
                <option value="gpt-4o-mini">GPT-4o Mini</option>
                <option value="gpt-4-turbo">GPT-4 Turbo</option>
                <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
              </optgroup>

              {/* Claude Models */}
              <optgroup label="Claude">
                <option value="claude-3-5-sonnet-20241022">Claude 3.5 Sonnet</option>
                <option value="claude-3-5-haiku-20241022">Claude 3.5 Haiku</option>
                <option value="claude-3-opus-20240229">Claude 3 Opus</option>
              </optgroup>

                {/* OpenRouter Models */}
                <optgroup label="OpenRouter">
                  <option value="openrouter/horizon-beta">Horizon Beta (Free)</option>
                  <option value="qwen/qwen3-coder:free">Qwen3 Coder (Free)</option>
                  <option value="google/gemma-3n-e2b-it:free">Gemma 3n (Free)</option>
                  <option value="mistralai/mistral-small-3.2-24b-instruct:free">Mistral Small (Free)</option>
                  <option value="deepseek/deepseek-r1-0528-qwen3-8b:free">DeepSeek R1 (Free)</option>
                  <option value="anthropic/claude-3.5-sonnet">Claude 3.5 Sonnet (Paid)</option>
                  <option value="openai/gpt-4o">GPT-4o (Paid)</option>
                  <option value="google/gemini-pro">Gemini Pro (Paid)</option>
                </optgroup>

                {/* Gemini Models */}
              <optgroup label="Gemini">
                <option value="gemini-1.5-pro">Gemini 1.5 Pro</option>
                <option value="gemini-1.5-flash">Gemini 1.5 Flash</option>
                <option value="gemini-pro">Gemini Pro</option>
              </optgroup>

              {/* GLM Models */}
              <optgroup label="GLM (ZhipuAI)">
                <option value="glm-4.5">GLM-4.5</option>
                <option value="glm-4.5-air">GLM-4.5 Air</option>
                <option value="glm-4.5-flash">GLM-4.5 Flash</option>
                <option value="glm-4.5-x">GLM-4.5 X</option>
                <option value="glm-4.5-airx">GLM-4.5 AirX</option>
                <option value="glm-4-32b-0414-128k">GLM-4 32B</option>
              </optgroup>
            </select>

            <Tooltip text="Notifications"><BellIcon className="h-6 w-6 text-gray-400 hover:text-white cursor-pointer transition-colors" /></Tooltip>
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${
                systemStatus?.status === 'operational' ? 'bg-green-400' :
                systemStatus?.status === 'error' ? 'bg-red-400' : 'bg-yellow-400'
              }`}></div>
              <span className="text-sm text-gray-400 border border-gray-700 px-3 py-1 rounded-md">
                {systemStatus?.status === 'operational' ? 'Online' :
                 systemStatus?.status === 'error' ? 'Offline' : 'Loading...'}
              </span>
            </div>
            <button className="bg-gradient-to-r from-purple-600 to-pink-500 text-white text-sm font-semibold px-4 py-2 rounded-lg hover:opacity-90 transition-opacity">
              Upgrade
            </button>
            <span className="text-sm font-bold text-white">300</span>
            <Tooltip text="Profile">
              <div className="w-8 h-8 bg-gray-700 rounded-full flex items-center justify-center cursor-pointer">
                <UserCircleIcon className="w-full h-full text-gray-500" />
              </div>
            </Tooltip>
          </div>
        </header>

        <div className="flex-1 flex flex-col px-4 pb-4 overflow-hidden">
          {/* Chat Messages Area */}
          {chatInterface.messages.length > 0 ? (
            <div className="flex-1 overflow-y-auto mb-4 space-y-4">
              {chatInterface.messages.map((message) => (
                <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-3xl px-4 py-2 rounded-lg ${
                    message.type === 'user'
                      ? 'bg-blue-600 text-white'
                      : message.type === 'error'
                      ? 'bg-red-600 text-white'
                      : 'bg-[#1E1E1E] text-gray-200 border border-gray-700'
                  }`}>
                    <div className="whitespace-pre-wrap">{processMessageContent(message.content)}</div>
                    {message.streaming && (
                      <div className="inline-block w-2 h-4 bg-gray-400 animate-pulse ml-1"></div>
                    )}
                  </div>
                </div>
              ))}
              {chatInterface.isTyping && (
                <div className="flex justify-start">
                  <div className="bg-[#1E1E1E] text-gray-200 border border-gray-700 px-4 py-2 rounded-lg">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                    </div>
                  </div>
                </div>
              )}
              <div ref={chatInterface.messagesEndRef} />
            </div>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-center">
              <div className="max-w-3xl w-full">
                <h2 className="text-5xl font-serif text-gray-300">{greeting}, ghost royzer</h2>
                <p className="text-2xl font-serif text-gray-500 mt-2 mb-8">What can I do for you?</p>
              </div>
            </div>
          )}

          {/* Input Area */}
          <div className="max-w-3xl w-full mx-auto">
            <div className="w-full bg-[#1E1E1E] border border-gray-700/80 rounded-xl p-4 shadow-lg">
              <textarea
                ref={mainTextareaRef}
                value={currentMessage}
                onChange={(e) => setCurrentMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                className="w-full bg-transparent text-gray-200 placeholder-gray-500 resize-none focus:outline-none text-lg"
                rows="3"
                placeholder="Assign a task or ask anything"
                disabled={isLoading}
              />
              <div className="flex justify-between items-center mt-2">
                <div className="flex space-x-4 text-gray-400">
                  <PaperclipIcon className="cursor-pointer hover:text-white transition-colors"/>
                  <WandIcon className="cursor-pointer hover:text-white transition-colors"/>
                  <CommentIcon className="cursor-pointer hover:text-white transition-colors"/>
                </div>
                <div className="flex items-center space-x-2">
                  <div className={`w-2 h-2 rounded-full ${chatInterface.getConnectionStatusColor()}`}></div>
                  <span className="text-sm text-gray-400">
                    {chatInterface.connectionStatus === 'connected' ? 'Connected' :
                     chatInterface.connectionStatus === 'connecting' ? 'Connecting...' :
                     'Disconnected'}
                  </span>
                  {currentMessage.trim() && !isLoading && (
                    <button
                      onClick={handleSendMessage}
                      className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded-md text-sm transition-colors"
                    >
                      Send
                    </button>
                  )}
                  {isLoading && (
                    <div className="text-sm text-gray-400">Sending...</div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>

          {chatInterface.messages.length === 0 && (
            <div className="flex flex-wrap justify-center gap-3 mt-6 text-sm">
              <button
                onClick={() => handleFeatureClick('image')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <ImageIcon /> Image
              </button>
              <button
                onClick={() => handleFeatureClick('slides')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <SlidesIcon /> Slides
              </button>
              <button
                onClick={() => handleFeatureClick('webpage')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <WebpageIcon /> Webpage
              </button>
              <button
                onClick={() => handleFeatureClick('spreadsheet')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <SpreadsheetIcon /> Spreadsheet <span className="text-xs bg-gray-600 text-white px-1.5 py-0.5 rounded-sm">New</span>
              </button>
              <button
                onClick={() => handleFeatureClick('visualization')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <VisualizationIcon /> Visualization
              </button>
              <button
                onClick={() => handleFeatureClick('more')}
                className="bg-[#2A2A2A] border border-gray-700 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-full flex items-center gap-2 transition-colors"
                disabled={isLoading}
              >
                <MoreIcon /> More
              </button>
            </div>
          )}

        <footer className="p-4 self-center md:self-end">
            <button className="text-gray-500 hover:text-white text-sm flex items-center gap-1 transition-colors">
                Explore use cases
                <ArrowUpIcon className="h-4 w-4 transform rotate-45"/>
            </button>
        </footer>
      </main>
      
      {/* File Browser Modal */}
      {isFileBrowserOpen && (
        <FileBrowser
          isOpen={isFileBrowserOpen}
          onClose={() => setIsFileBrowserOpen(false)}
          onFileSelect={(file) => {
            console.log('Selected file:', file);
            // Handle file selection here
          }}
        />
      )}
    </div>
  );
}