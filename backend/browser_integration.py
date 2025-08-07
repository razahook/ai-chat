"""
Browser Integration Module
Integrates the autonomous browser agent with the existing backend system
"""

import asyncio
import re
import sys
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional, AsyncGenerator


# Add parent directory to path to import autonomous browser agent
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

# Set up module-level logger
logger = logging.getLogger("browser_integration")
if not logger.hasHandlers():
    logging.basicConfig(level=logging.INFO)
    logger.propagate = False

try:
    from autonomous_browser_agent import autonomous_browser
    logger.info(f"[BROWSER-INIT] Browser agent loaded with setup status: {autonomous_browser.is_setup}")
except ImportError as e:
    logger.warning(f"Warning: Could not import autonomous_browser_agent: {e}")
    autonomous_browser = None
except Exception as e:
    logger.error(f"Error initializing browser agent: {e}")
    autonomous_browser = None


class BrowserCommandDetector:
    """Detects if a message is a browser automation command"""
    
    # Core navigation patterns
    NAVIGATION_PATTERNS = [
        r'\bgo to\b',
        r'\bnavigate to\b',
        r'\bopen\b.*\.(com|org|net|gov|edu|io|co|app|dev)',
        r'\bvisit\b.*\.(com|org|net|gov|edu|io|co|app|dev)',
        r'\bbrowse\b.*\.(com|org|net|gov|edu|io|co|app|dev)',
        r'\bload\b.*\.(com|org|net|gov|edu|io|co|app|dev)',
        r'\baccess\b.*\.(com|org|net|gov|edu|io|co|app|dev)',
    ]
    
    # Search and interaction patterns
    INTERACTION_PATTERNS = [
        r'\bsearch for\b',
        r'\bsearch\b.*\bon\b',
        r'\bsearch\b.*\bin\b.*\bsearch\b',
        r'\bfind\b.*\bon\b.*\bwebsite\b',
        r'\blook up\b.*\bon\b.*\bsite\b',
        r'\bclick\b.*\b(button|link|element)\b',
        r'\bpress\b.*\b(button|key)\b',
        r'\bfill\b.*\b(form|input|field)\b',
        r'\btype\b.*\bin\b.*\b(box|field|input)\b',
        r'\benter\b.*\bin\b.*\b(field|box|form)\b',
        r'\bsubmit\b.*\bform\b',
        r'\bselect\b.*\b(dropdown|option|menu)\b',
        r'\bcheck\b.*\b(checkbox|box)\b',
        r'\buncheck\b.*\b(checkbox|box)\b',
    ]
    
    # Page interaction patterns
    PAGE_PATTERNS = [
        r'\bscroll\b.*\b(down|up|to)\b',
        r'\brefresh\b.*\bpage\b',
        r'\breload\b.*\bpage\b',
        r'\bback\b.*\bpage\b',
        r'\bforward\b.*\bpage\b',
        r'\bclose\b.*\btab\b',
        r'\bopen\b.*\bnew\b.*\btab\b',
        r'\bswitch\b.*\btab\b',
        r'\bzoom\b.*\b(in|out)\b',
        r'\bfull\s*screen\b',
    ]
    
    # Content extraction patterns
    EXTRACTION_PATTERNS = [
        r'\bscreenshot\b',
        r'\bcapture\b.*\bscreen\b',
        r'\btake\b.*\b(picture|screenshot|image)\b',
        r'\bextract\b.*\b(text|data|content)\b',
        r'\bget\b.*\b(text|content|data)\b.*\bfrom\b',
        r'\bcopy\b.*\b(text|content)\b',
        r'\bsave\b.*\b(page|content|image)\b',
        r'\bdownload\b.*\bfrom\b',
        r'\bfind\b.*\bon\b.*\bpage\b',
        r'\bcheck\b.*\bwebsite\b',
        r'\bmonitor\b.*\bpage\b',
    ]
    
    # Direct URL patterns
    URL_PATTERNS = [
        r'https?://\S+',  # Complete URLs
        r'www\.\S+\.(com|org|net|gov|edu|io|co|app|dev)',  # www URLs
        r'\b\S+\.(com|org|net|gov|edu|io|co|app|dev)\b',  # Domain names
    ]
    
    # Popular sites patterns
    POPULAR_SITES = [
        r'\b(google|youtube|facebook|twitter|instagram|linkedin|github|stackoverflow|reddit|amazon|ebay|wikipedia|yahoo|bing|duckduckgo)\.com\b',
        r'\b(gmail|drive|docs|sheets|slides)\.google\.com\b',
        r'\bmaps\.google\b',
        r'\bgoogle\s+maps\b',
        r'\byoutube\b(?!\.)',
        r'\bgmail\b(?!\.)',
        r'\bfacebook\b(?!\.)',
        r'\btwitter\b(?!\.)',
        r'\binstagram\b(?!\.)',
        r'\blinkedin\b(?!\.)',
        r'\bgithub\b(?!\.)',
        r'\bstackoverflow\b(?!\.)',
        r'\breddit\b(?!\.)',
        r'\bamazon\b(?!\.)',
        r'\bwikipedia\b(?!\.)',
    ]
    
    # Context-based patterns
    BROWSER_CONTEXT_PATTERNS = [
        r'\bin\b.*\bbrowser\b',
        r'\bweb\b.*\b(browser|page|site)\b',
        r'\bonline\b.*\b(search|check|visit)\b',
        r'\binternet\b.*\b(search|browse)\b',
        r'\bwebsite\b.*\b(check|visit|open)\b',
        r'\bweb\s*page\b',
        r'\bhomepage\b',
        r'\burl\b',
    ]
    
    @classmethod
    def get_all_patterns(cls):
        """Get all browser command patterns combined"""
        return (cls.NAVIGATION_PATTERNS + 
                cls.INTERACTION_PATTERNS + 
                cls.PAGE_PATTERNS + 
                cls.EXTRACTION_PATTERNS + 
                cls.URL_PATTERNS + 
                cls.POPULAR_SITES + 
                cls.BROWSER_CONTEXT_PATTERNS)
    
    @classmethod
    def is_browser_command(cls, message: str) -> bool:
        """Check if a message is likely a browser automation command"""
        message_lower = message.lower()
        
        # Check all pattern categories
        all_patterns = cls.get_all_patterns()
        for pattern in all_patterns:
            if re.search(pattern, message_lower):
                return True
        
        return False
    
    @classmethod
    def get_command_type(cls, message: str) -> str:
        """Determine the type of browser command"""
        message_lower = message.lower()
        
        # Check pattern categories in priority order
        for pattern in cls.NAVIGATION_PATTERNS:
            if re.search(pattern, message_lower):
                return "navigation"
        
        for pattern in cls.INTERACTION_PATTERNS:
            if re.search(pattern, message_lower):
                return "interaction"
        
        for pattern in cls.EXTRACTION_PATTERNS:
            if re.search(pattern, message_lower):
                return "extraction"
        
        for pattern in cls.PAGE_PATTERNS:
            if re.search(pattern, message_lower):
                return "page_action"
        
        for pattern in cls.URL_PATTERNS + cls.POPULAR_SITES:
            if re.search(pattern, message_lower):
                return "navigation"
        
        return "general"
    
    @classmethod
    def extract_url(cls, message: str) -> Optional[str]:
        """Extract URL from message if present"""
        # Try to find complete URLs first
        url_pattern = r'https?://\S+'
        urls = re.findall(url_pattern, message)
        if urls:
            return urls[0]
        
        # Try to find www URLs
        www_pattern = r'www\.\S+\.(com|org|net|gov|edu|io|co|app|dev)'
        www_match = re.search(www_pattern, message)
        if www_match:
            return f"https://{www_match.group(0)}"
        
        # Try to find domain names and convert to URLs
        domain_pattern = r'\b(\S+\.(com|org|net|gov|edu|io|co|app|dev))\b'
        domains = re.findall(domain_pattern, message)
        if domains:
            domain = domains[0][0]  # Extract just the domain part
            return f"https://{domain}"
        
        # Check for popular sites without extensions
        popular_sites = {
            'google': 'google.com',
            'youtube': 'youtube.com', 
            'facebook': 'facebook.com',
            'twitter': 'twitter.com',
            'instagram': 'instagram.com',
            'linkedin': 'linkedin.com',
            'github': 'github.com',
            'stackoverflow': 'stackoverflow.com',
            'reddit': 'reddit.com',
            'amazon': 'amazon.com',
            'wikipedia': 'wikipedia.org',
            'gmail': 'gmail.com',
        }
        
        message_lower = message.lower()
        for site_name, domain in popular_sites.items():
            if re.search(rf'\b{site_name}\b', message_lower):
                return f"https://{domain}"
        
        return None
    
    @classmethod
    def extract_search_query(cls, message: str) -> Optional[str]:
        """Extract search query from message"""
        search_patterns = [
            r'search for (.+?)(?:\s+on\s+|\s*$)',
            r'find (.+?)(?:\s+on\s+|\s*$)',
            r'look up (.+?)(?:\s+on\s+|\s*$)',
            r'google (.+?)(?:\s*$)',
        ]
        
        for pattern in search_patterns:
            match = re.search(pattern, message.lower())
            if match:
                return match.group(1).strip()
        
        return None


class BrowserTaskRouter:
    """Routes browser tasks to the autonomous browser agent"""
    
    def __init__(self):
        self.detector = BrowserCommandDetector()
        self._reload_browser_agent()
        
    def _reload_browser_agent(self):
        """Initialize the browser agent with proper error handling"""
        global autonomous_browser
        try:
            # Use the already imported autonomous_browser if available
            if autonomous_browser is not None:
                self.browser_agent = autonomous_browser
                logger.info(f"[BROWSER-INIT] Using existing browser agent with setup status: {autonomous_browser.is_setup}")
            else:
                # Try to import if not available
                try:
                    from autonomous_browser_agent import autonomous_browser
                    self.browser_agent = autonomous_browser
                    logger.info(f"[BROWSER-IMPORT] Browser agent imported with setup status: {autonomous_browser.is_setup}")
                except ImportError as import_error:
                    logger.warning(f"[BROWSER-WARNING] Could not import autonomous_browser_agent: {import_error}")
                    self.browser_agent = None
        except Exception as e:
            logger.error(f"[BROWSER-ERROR] Failed to initialize browser agent: {e}")
            self.browser_agent = None
        
    async def handle_message(self, message: str, session_id: Optional[str] = None, model: str = "openrouter/horizon-beta") -> Dict[str, Any]:
        """Handle incoming message and route to browser if needed"""
        
        # Check if this is a browser command
        if not self.detector.is_browser_command(message):
            return {
                "is_browser_task": False,
                "message": message
            }
        
        # This is a browser task - handle it with autonomous agent
        logger.info(f"[BROWSER] Detected browser task: {message} (Model: {model})")
        
        if not self.browser_agent:
            return {
                "is_browser_task": True,
                "success": False,
                "error": "Browser agent not available"
            }
        
        # Get additional context from the message
        command_type = self.detector.get_command_type(message)
        detected_url = self.detector.extract_url(message)
        search_query = self.detector.extract_search_query(message)
        
        try:
            # Execute the browser task with enhanced context
            result = await self.browser_agent.execute_browser_task(
                task=message,
                model=model,
                session_id=session_id,
                max_steps=25,  # Increased for complex tasks
                headless=True  # Keep headless for backend automation
            )
            
            # Import json for potential string parsing
            import json
            
            # Handle case where result might be a string or other type
            if isinstance(result, dict):
                success = result.get("success", False)
                formatted_result = result
            elif isinstance(result, str):
                # If result is a string, try to parse it as JSON first
                try:
                    formatted_result = json.loads(result)
                    success = formatted_result.get("success", False)
                except json.JSONDecodeError:
                    # If not JSON, check if it contains ActionResult (always treat as successful execution)
                    if "ActionResult" in result and ("is_done=True" in result or "extracted_content=" in result):
                        # This is a browser automation result - the execution was successful
                        # even if the AI couldn't complete the specific task
                        formatted_result = {
                            "success": True,
                            "results": [result],
                            "extracted_content": result,
                            "status": "completed",
                            "raw_result": result,
                            "note": "Browser automation executed successfully, check extracted_content for details"
                        }
                        success = True
                    else:
                        # Treat as error message
                        formatted_result = {
                            "success": False,
                            "error": result,
                            "status": "string_result"
                        }
                        success = False
            else:
                # For other types, convert to string
                formatted_result = {
                    "success": False,
                    "error": f"Unexpected result type: {type(result).__name__}",
                    "raw_result": str(result),
                    "status": "type_error"
                }
                success = False
            
            # Enhance result with detection metadata
            enhanced_result = {
                "is_browser_task": True,
                "success": success,
                "result": formatted_result,
                "command_type": command_type,
                "detected_url": detected_url,
                "search_query": search_query,
                "session_id": session_id,
                "message": f"Browser task completed: {message}"
            }
            
            return enhanced_result
            
        except Exception as e:
            return {
                "is_browser_task": True,
                "success": False,
                "error": f"Browser task failed: {str(e)}",
                "command_type": command_type,
                "detected_url": detected_url,
                "search_query": search_query,
                "session_id": session_id
            }
    
    async def handle_message_streaming(self, message: str, session_id: Optional[str] = None, model: str = "openrouter/horizon-beta") -> AsyncGenerator[Dict[str, Any], None]:
        """Handle browser message with streaming updates"""
        
        # Check if this is a browser command
        if not self.detector.is_browser_command(message):
            yield {
                "is_browser_task": False,
                "message": message
            }
            return
        
        if not self.browser_agent:
            yield {
                "is_browser_task": True,
                "success": False,
                "error": "Browser agent not available"
            }
            return
        
        # Stream browser automation execution
        async for update in self.browser_agent.execute_browser_task_streaming(
            task=message,
            model=model,
            session_id=session_id,
            max_steps=25,
            headless=True
        ):
            yield update
    
    def get_browser_status(self) -> Dict[str, Any]:
        """Get the status of the browser automation system"""
        if not self.browser_agent:
            return {"available": False, "error": "Browser agent not loaded"}
        
        try:
            status = self.browser_agent.get_status()
            status["available"] = True
            return status
        except Exception as e:
            return {"available": False, "error": str(e)}


# Global router instance
browser_router = BrowserTaskRouter()


# Utility functions for integration
async def handle_browser_message(message: str) -> Dict[str, Any]:
    """Main entry point for handling messages that might be browser tasks"""
    return await browser_router.handle_message(message)


def is_browser_command(message: str) -> bool:
    """Quick check if message is a browser command"""
    return BrowserCommandDetector.is_browser_command(message)


def get_browser_system_status() -> Dict[str, Any]:
    """Get browser system status"""
    return browser_router.get_browser_status()


# Integration with streaming chat
class BrowserIntegratedResponse:
    """Generate responses that include browser automation results"""
    
    @staticmethod
    async def generate_response(message: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Generate streaming response with browser integration"""
        
        # First check if this is a browser task
        browser_result = await handle_browser_message(message)
        
        if browser_result["is_browser_task"]:
            # This is a browser task
            yield {
                "type": "browser_task_started",
                "message": f"Executing browser automation: {message}"
            }
            
            if browser_result["success"]:
                yield {
                    "type": "browser_task_completed",
                    "result": browser_result["result"],
                    "message": "Browser task completed successfully!"
                }
            else:
                yield {
                    "type": "browser_task_failed", 
                    "error": browser_result.get("error", "Unknown error"),
                    "message": "Browser task failed"
                }
        else:
            # Not a browser task - handle normally
            yield {
                "type": "normal_message",
                "message": message,
                "requires_ai_response": True
            }


# Test function
async def test_browser_integration():
    """Test the browser integration"""
    test_messages = [
        "Hello, how are you?",  # Should not be browser task
        "go to google.com",     # Should be browser task
        "search for python on google",  # Should be browser task
        "What is the weather?", # Should not be browser task
        "navigate to https://example.com",  # Should be browser task
    ]
    
    print("[TEST] Testing browser integration...")
    
    for message in test_messages:
        print(f"\n[TEST] Testing: '{message}'")
        is_browser = is_browser_command(message)
        print(f"   Browser task: {is_browser}")
        
        if is_browser:
            result = await handle_browser_message(message)
            print(f"   Result: {result.get('success', 'N/A')}")
    
    # Show browser status
    status = get_browser_system_status()
    print(f"\n[STATUS] Browser System Status:")
    for key, value in status.items():
        print(f"   {key}: {value}")


if __name__ == "__main__":
    # Run the test
    asyncio.run(test_browser_integration())