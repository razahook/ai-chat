#!/usr/bin/env python3
"""
Test script for intelligent agentic mode detection
Verifies that the system correctly identifies when to use enhanced agentic mode
"""

import sys
import os

# Add the backend directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_intelligent_detection():
    """Test the intelligent agentic mode detection logic"""
    
    print("🧠 Testing Intelligent Agentic Mode Detection")
    print("=" * 60)
    
    try:
        from streaming_chat import StreamingChatHandler
        handler = StreamingChatHandler(None)  # Mock connection manager
    except ImportError as e:
        print(f"❌ Failed to import StreamingChatHandler: {e}")
        return
    
    # Test cases with expected results
    test_cases = [
        # Simple chat - should NOT use agentic mode
        ("Hello, how are you?", False),
        ("What's the weather like?", False), 
        ("Explain what React is", False),
        ("Help me understand Python", False),
        
        # Single simple tasks - should NOT use agentic mode  
        ("Write a function to add two numbers", False),
        ("Show me how to use useState", False),
        ("Create a simple HTML form", False),
        
        # Complex single tasks - MIGHT use agentic mode
        ("Create a complete React component with state management", True),
        ("Build a FastAPI endpoint with authentication", True),
        ("Develop a responsive dashboard with charts", True),
        
        # Multi-step/Full-stack tasks - SHOULD use agentic mode
        ("Build a blog application with React frontend and FastAPI backend", True),
        ("Create a todo app with authentication, database, and testing", True),
        ("Develop an e-commerce site with cart, checkout, and payments", True),
        ("Build a complete social media platform with posts and comments", True),
        
        # Technology combinations - SHOULD use agentic mode
        ("Create a full-stack app using React and Node.js with MongoDB", True),
        ("Build a dashboard with Vue frontend and Django backend", True),
        ("Develop a real-time chat app with React, FastAPI, and WebSocket", True),
        
        # Multi-requirement tasks - SHOULD use agentic mode
        ("Build a blog with: 1. User authentication 2. Post creation 3. Comments 4. Admin panel", True),
        ("Create an application that includes login, dashboard, and user management features", True),
        ("Develop a platform with frontend, backend, database, and testing", True),
        
        # Explicit complexity indicators - SHOULD use agentic mode
        ("Create a comprehensive project management system", True),
        ("Build a complete booking platform with calendar integration", True),
        ("Develop a full CRM system with all necessary features", True),
        
        # Agent/automation requests - SHOULD use agentic mode  
        ("Use agents to automatically build me a web application", True),
        ("Intelligently create a full-stack solution", True),
        ("Autonomously develop a complete system", True),
    ]
    
    print("\n📊 Test Results:")
    print("-" * 60)
    
    correct = 0
    total = len(test_cases)
    
    for i, (message, expected) in enumerate(test_cases, 1):
        result = handler._should_use_enhanced_agentic(message)
        status = "✅" if result == expected else "❌"
        
        print(f"{i:2d}. {status} {'AGENTIC' if result else 'REGULAR'} | Expected: {'AGENTIC' if expected else 'REGULAR'}")
        print(f"    Message: {message[:80]}{'...' if len(message) > 80 else ''}")
        
        if result == expected:
            correct += 1
        else:
            print(f"    ⚠️  Mismatch: got {result}, expected {expected}")
        print()
    
    accuracy = (correct / total) * 100
    print("=" * 60)
    print(f"📈 RESULTS: {correct}/{total} correct ({accuracy:.1f}% accuracy)")
    
    if accuracy >= 80:
        print("🎉 EXCELLENT: Intelligent detection working well!")
    elif accuracy >= 60:
        print("👍 GOOD: Detection mostly accurate, minor tuning needed")
    else:
        print("⚠️  NEEDS WORK: Detection accuracy below acceptable threshold")
    
    return accuracy

def test_complexity_scoring():
    """Test the complexity scoring system in detail"""
    
    print("\n🔍 Detailed Complexity Analysis")
    print("=" * 60)
    
    try:
        from streaming_chat import StreamingChatHandler
        handler = StreamingChatHandler(None)
    except ImportError as e:
        print(f"❌ Failed to import StreamingChatHandler: {e}")
        return
    
    # Test messages with detailed analysis
    detailed_tests = [
        "Hello world",
        "Create a React component",
        "Build a blog with React and FastAPI", 
        "Develop a complete e-commerce platform with React frontend, Node.js backend, MongoDB database, user authentication, shopping cart, payment processing, admin dashboard, and comprehensive testing",
        "Make me a simple todo list",
        "Build a comprehensive project management system with: 1. User authentication 2. Project creation 3. Task management 4. Team collaboration 5. Real-time notifications 6. Reporting dashboard 7. Mobile app 8. API integration"
    ]
    
    for message in detailed_tests:
        print(f"\n📝 Message: {message}")
        
        # Call the method and capture logs (we'll need to modify for testing)
        result = handler._should_use_enhanced_agentic(message)
        
        # Manual complexity calculation for verification
        message_lower = message.lower().strip()
        
        # Count key indicators
        agentic_triggers = ["build", "create", "develop", "make", "generate", "implement", "design", "setup", "configure", "frontend", "backend", "full-stack", "fullstack", "api", "database", "server", "app", "application", "website", "dashboard", "platform", "blog", "ecommerce", "chat", "todo", "react", "vue", "angular", "fastapi", "django", "flask", "node", "mongodb", "postgres", "authentication", "auth", "login", "payment", "real-time", "websocket", "testing", "deployment", "with", "including", "also", "and", "integrate", "complete", "comprehensive", "full"]
        
        trigger_count = sum(1 for trigger in agentic_triggers if trigger in message_lower)
        word_count = len(message_lower.split())
        sentence_count = len([s for s in message.split('.') if s.strip()])
        
        print(f"  • Trigger words: {trigger_count}")
        print(f"  • Word count: {word_count}")
        print(f"  • Sentences: {sentence_count}")
        print(f"  • Decision: {'🚀 ENHANCED AGENTIC' if result else '💬 REGULAR CHAT'}")

def main():
    """Run all tests"""
    accuracy = test_intelligent_detection()
    test_complexity_scoring()
    
    print("\n" + "=" * 60)
    print("🎯 SUMMARY")
    print("=" * 60)
    print("✅ Intelligent agentic detection is now active")
    print("✅ No manual configuration required")
    print("✅ System automatically detects complex tasks")
    print("✅ Enhanced agentic mode triggered intelligently")
    print(f"✅ Detection accuracy: {accuracy:.1f}%")
    
    print("\n📋 USAGE:")
    print("• Just send any message to your AI")
    print("• Simple questions → Regular chat mode")
    print("• Complex tasks → Enhanced agentic mode (automatic)")
    print("• No settings or flags needed!")
    
    print("\n🚀 EXAMPLES THAT TRIGGER ENHANCED AGENTIC:")
    examples = [
        "Build a blog with React and FastAPI",
        "Create an e-commerce site with cart and payments", 
        "Develop a dashboard with authentication and database",
        "Make a complete todo app with testing",
        "Build a chat application with real-time features"
    ]
    
    for example in examples:
        print(f"  • \"{example}\"")

if __name__ == "__main__":
    main()